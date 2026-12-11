from typing import Any

from onion_auth import CounterManager

from appointment_business.core.branches import BranchResolver
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.cash_movements import (
    CashMovementPolicy,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.repos.v1.users.models.user_model import UserInDb
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.cash_movements_datasource import CashMovementsDataSource
from .models.cash_movement_model import (
    CashMovementInDb,
    CreateCashMovement,
    UpdateCashMovement,
)
from .models.cash_movement_totals_model import CashMovementTotals


class CashMovementsRepository:
    _instance: "CashMovementsRepository|None" = None

    def __init__(
        self,
        cash_movements_ds: CashMovementsDataSource,
        counters_repo: CountersRepository | None = None,
        app_settings_repo: AppSettingsRepository | None = None,
        branch_resolver: BranchResolver | None = None,
    ):
        self.cash_movements_ds = cash_movements_ds
        self.counters_repo = (
            counters_repo
            if counters_repo is not None
            else CountersRepository.get_instance()
        )
        self.app_settings_repo = (
            app_settings_repo
            if app_settings_repo is not None
            else AppSettingsRepository.get_instance()
        )
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    async def _validate_branch_query(self, branch_id: str | None) -> None:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)

    @classmethod
    def get_instance(cls) -> "CashMovementsRepository":
        if cls._instance is None:
            cls._instance = cls(CashMovementsDataSource())
        return cls._instance

    @staticmethod
    def _user_info(user: UserInDb) -> UserInfo:
        return UserInfo(
            id=user.id,
            username=user.username,
            fullName=user.fullName,
        )

    @staticmethod
    def _build_search_prefixes(
        doc_number: str,
        reason: str,
        created_by_full_name: str,
    ) -> list[str]:
        return SearchTools.generate_prefixes(
            doc_number,
            reason,
            created_by_full_name,
        )

    @staticmethod
    def _raise_decision(decision_code: str | None, reason: str | None) -> None:
        raise BusinessRuleException(
            decision_code or "CASH_MOVEMENT_FORBIDDEN",
            reason,
        )

    async def create_cash_movement(
        self,
        create: CreateCashMovement,
        created_by: UserInDb,
        session: Any = None,
    ) -> CashMovementInDb:
        requested_branch = (
            create.branchId if "branchId" in create.model_fields_set else None
        )
        branch_id = await self.branch_resolver.resolve(requested_branch)

        settings = await self.app_settings_repo.get_or_create_settings()
        decision = CashMovementPolicy.validate_creation(
            billing_enabled=settings.enableBillingModule,
            amount=create.amount,
            reason=create.reason,
        )
        if not decision.allowed:
            self._raise_decision(decision.code, decision.reason)

        doc_number = await CounterManager(self.counters_repo).next_number(
            "cash_movement", prefix="MOV-", width=6, session=session
        )
        user_info = self._user_info(created_by)

        data = create.model_dump()
        data["branchId"] = branch_id
        new_movement = CashMovementInDb(
            id=UuidTool.generate_uuid(),
            docNumber=doc_number,
            createdBy=user_info,
            searchPrefixes=self._build_search_prefixes(
                doc_number,
                create.reason,
                created_by.fullName,
            ),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            isDeleted=False,
            **data,
        )

        await self.cash_movements_ds.create_cash_movement(
            new_movement.model_dump(), session=session
        )
        return new_movement

    async def get_cash_movements(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[CashMovementInDb]:
        await self._validate_branch_query(branch_id)
        results = await self.cash_movements_ds.get_cash_movements(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
        return [CashMovementInDb.model_validate(result) for result in results]

    async def get_totals(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> CashMovementTotals:
        await self._validate_branch_query(branch_id)
        result = await self.cash_movements_ds.get_totals(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
        )
        if isinstance(result, CashMovementTotals):
            return result
        return CashMovementTotals.model_validate(result)

    async def get_cash_movement_by_id(
        self, movement_id: str, session: Any = None
    ) -> CashMovementInDb | None:
        result = await self.cash_movements_ds.get_cash_movement_by_id(
            movement_id, session=session
        )
        if result is None:
            return None
        return CashMovementInDb.model_validate(result)

    async def get_cash_movement_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> CashMovementInDb | None:
        result = await self.cash_movements_ds.get_cash_movement_by_doc_number(
            doc_number, session=session
        )
        if result is None:
            return None
        return CashMovementInDb.model_validate(result)

    async def update_cash_movement(
        self,
        movement_id: str,
        update: UpdateCashMovement,
        auth_user: UserInDb,
    ) -> CashMovementInDb | None:
        movement = await self.get_cash_movement_by_id(movement_id)
        if movement is None:
            return None

        await self.branch_resolver.assert_document_branch(movement.branchId)

        decision = CashMovementPolicy.can_modify_or_delete(
            auth_user_id=auth_user.id,
            auth_user_role=auth_user.role,
            created_by_id=movement.createdBy.id,
        )
        if not decision.allowed:
            self._raise_decision(decision.code, decision.reason)

        data: dict[str, Any] = {
            "updatedAt": TimeTools.get_now_in_milliseconds(),
        }

        if update.reason is not None:
            reason = update.reason.strip()
            data["reason"] = reason
            data["searchPrefixes"] = self._build_search_prefixes(
                movement.docNumber,
                reason,
                movement.createdBy.fullName,
            )

        result = await self.cash_movements_ds.update_cash_movement_by_id(
            movement_id, data, session=None
        )
        if result is None:
            return None

        return CashMovementInDb.model_validate(result)

    async def delete_cash_movement(
        self,
        movement_id: str,
        auth_user: UserInDb,
    ) -> CashMovementInDb | None:
        movement = await self.get_cash_movement_by_id(movement_id)
        if movement is None:
            return None

        await self.branch_resolver.assert_document_branch(movement.branchId)

        decision = CashMovementPolicy.can_modify_or_delete(
            auth_user_id=auth_user.id,
            auth_user_role=auth_user.role,
            created_by_id=movement.createdBy.id,
        )
        if not decision.allowed:
            self._raise_decision(decision.code, decision.reason)

        result = await self.cash_movements_ds.soft_delete_cash_movement_by_id(
            movement_id,
            TimeTools.get_now_in_milliseconds(),
            session=None,
        )
        if result is None:
            return None

        return CashMovementInDb.model_validate(result)
