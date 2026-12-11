from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from onion_auth import CounterManager

from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.branches import BranchPolicy
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.tools import SearchTools, TimeTools

from .data.branches_datasource import BranchesDataSource
from .models.branch_model import BranchInDb, CreateBranch, UpdateBranch

if TYPE_CHECKING:
    from appointment_business.repos.v1.products import ProductsRepository

logger = logging.getLogger(__name__)


class BranchesRepository:
    _instance: BranchesRepository | None = None

    def __init__(
        self,
        branches_ds: BranchesDataSource,
        counters_repo: CountersRepository | None = None,
        products_repo: ProductsRepository | None = None,
    ):
        self.branches_ds = branches_ds
        self.counters_repo = (
            counters_repo
            if counters_repo is not None
            else CountersRepository.get_instance()
        )
        self.products_repo = products_repo

    @classmethod
    def get_instance(cls) -> BranchesRepository:
        if cls._instance is None:
            cls._instance = cls(BranchesDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(
        branch_id: str,
        name: str,
        id_card: str,
        phone: str,
        address: str,
    ) -> list[str]:
        return SearchTools.generate_prefixes(
            branch_id,
            name,
            id_card,
            phone,
            address,
        )

    async def create_branch(self, create_branch: CreateBranch) -> BranchInDb:
        branch_id = await CounterManager(self.counters_repo).next_number(
            "branches",
            prefix="BR-",
            width=4,
            session=None,
        )
        now = TimeTools.get_now_in_milliseconds()
        data = create_branch.model_dump()
        new_branch = BranchInDb(
            id=branch_id,
            searchPrefixes=self._build_search_prefixes(
                branch_id,
                create_branch.name,
                create_branch.idCard,
                create_branch.phone,
                create_branch.address,
            ),
            createdAt=now,
            updatedAt=None,
            isDeleted=False,
            **data,
        )
        await self.branches_ds.create_branch(new_branch.model_dump())
        try:
            await self.backfill_branch_accounts(branch_id)
        except Exception:
            logger.exception(
                "Product account backfill failed for branch %s; "
                "the branch remains created and the backfill can be retried.",
                branch_id,
            )
        return new_branch

    async def backfill_branch_accounts(self, branch_id: str) -> int:
        """Repair/retry product accounts for a branch.

        The operation is idempotent and non-transactional with ``create_branch``.
        It returns the number of accounts actually inserted.
        """

        branch = await self.get_branch_by_id(branch_id)
        if branch is None:
            raise NotFoundException("BRANCH_NOT_FOUND")

        products_repo = self.products_repo
        if products_repo is None:
            from appointment_business.repos.v1.products import (
                ProductsRepository,
            )

            products_repo = ProductsRepository.get_instance()
        return await products_repo.backfill_branch_accounts(branch_id)

    async def get_all_branches(
        self, is_active: bool | None = None
    ) -> list[BranchInDb]:
        results = await self.branches_ds.get_all_branches(is_active=is_active)
        return [BranchInDb.model_validate(result) for result in results]

    async def get_branch_by_id(self, branch_id: str) -> BranchInDb | None:
        result = await self.branches_ds.get_branch_by_id(branch_id)
        if result is None:
            return None
        return BranchInDb.model_validate(result)

    async def update_branch_by_id(
        self, branch_id: str, branch: UpdateBranch
    ) -> BranchInDb:
        if branch.isActive is False:
            decision = BranchPolicy.can_deactivate(branch_id)
            if not decision.allowed:
                raise BusinessRuleException(
                    decision.code or "ORIGIN_BRANCH_CANNOT_DEACTIVATE",
                    decision.reason,
                )

        existing = await self.get_branch_by_id(branch_id)
        if existing is None:
            raise NotFoundException("BRANCH_NOT_FOUND")

        update_data: dict[str, Any] = branch.model_dump(exclude_unset=True)
        update_data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        merged_name = update_data.get("name", existing.name)
        merged_id_card = update_data.get("idCard", existing.idCard)
        merged_phone = update_data.get("phone", existing.phone)
        merged_address = update_data.get("address", existing.address)
        update_data["searchPrefixes"] = self._build_search_prefixes(
            branch_id,
            merged_name,
            merged_id_card,
            merged_phone,
            merged_address,
        )

        result = await self.branches_ds.update_branch_by_id(
            branch_id, update_data
        )
        if result is None:
            raise NotFoundException("BRANCH_NOT_FOUND")
        return BranchInDb.model_validate(result)

    async def delete_branch_by_id(self, branch_id: str) -> BranchInDb:
        decision = BranchPolicy.can_delete(branch_id)
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "ORIGIN_BRANCH_CANNOT_DELETE",
                decision.reason,
            )

        deleted_at = TimeTools.get_now_in_milliseconds()
        result = await self.branches_ds.delete_branch_by_id(
            branch_id, deleted_at=deleted_at
        )
        if result is None:
            raise NotFoundException("BRANCH_NOT_FOUND")
        return BranchInDb.model_validate(result)
