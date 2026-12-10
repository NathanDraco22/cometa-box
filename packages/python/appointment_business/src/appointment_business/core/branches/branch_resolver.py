from __future__ import annotations

from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.branches import BranchPolicy
from appointment_business.core.tenant import appointmentCtx
from appointment_business.repos.v1.branches import BranchesRepository


class BranchResolver:
    """Resolve and validate the branch of a write operation.

    The HTTP layer always provides ``X-Branch`` through ``appointmentCtx``. A
    body/query may also carry ``branchId``; when it does, it must match the
    header and the branch must exist. Internal jobs and tests can call the
    resolver with an explicit branch even when the context is empty.
    """

    _instance: BranchResolver | None = None

    def __init__(self, branches_repo: BranchesRepository | None = None) -> None:
        self.branches_repo = (
            branches_repo
            if branches_repo is not None
            else BranchesRepository.get_instance()
        )

    @classmethod
    def get_instance(cls) -> BranchResolver:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def _normalize(branch_id: str | None) -> str | None:
        if branch_id is None:
            return None
        normalized = branch_id.strip()
        return normalized or None

    async def resolve(self, requested_branch_id: str | None) -> str:
        context_branch_id = self._normalize(appointmentCtx.get().branchId)
        requested = self._normalize(requested_branch_id)

        if requested is None and context_branch_id is None:
            raise BusinessRuleException(
                "BRANCH_REQUIRED",
                "La operación requiere una sucursal.",
            )

        if requested is not None and context_branch_id is not None:
            decision = BranchPolicy.validate_branch_match(
                document_branch_id=requested,
                related_branch_id=context_branch_id,
            )
            if not decision.allowed:
                raise BusinessRuleException(
                    decision.code or "BRANCH_MISMATCH",
                    decision.reason,
                )

        resolved = requested or context_branch_id
        if resolved is None:
            raise BusinessRuleException(
                "BRANCH_REQUIRED",
                "La operación requiere una sucursal.",
            )
        await self.validate_branch_exists(resolved)
        return resolved

    async def validate_branch_exists(self, branch_id: str) -> str:
        normalized = self._normalize(branch_id)
        if normalized is None:
            raise BusinessRuleException(
                "BRANCH_REQUIRED",
                "La operación requiere una sucursal.",
            )

        branch = await self.branches_repo.get_branch_by_id(normalized)
        if branch is None:
            raise NotFoundException(
                "BRANCH_NOT_FOUND",
                f"No existe la sucursal {normalized}.",
            )
        return normalized

    async def assert_document_branch(
        self,
        document_branch_id: str | None,
        *,
        context_branch_id: str | None = None,
    ) -> str:
        """Ensure an existing document belongs to the active branch.

        Updates and deletes are branch-scoped for every user, including
        admins. Legacy documents without ``branchId`` are treated as
        ``ORIGIN_BRANCH``.
        """

        context = (
            self._normalize(context_branch_id)
            if context_branch_id is not None
            else self._normalize(appointmentCtx.get().branchId)
        )
        if context is None:
            raise BusinessRuleException(
                "BRANCH_REQUIRED",
                "La operación requiere una sucursal.",
            )

        effective_document_branch = (
            self._normalize(document_branch_id) or ORIGIN_BRANCH_ID
        )
        decision = BranchPolicy.validate_branch_match(
            document_branch_id=effective_document_branch,
            related_branch_id=context,
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "BRANCH_MISMATCH",
                decision.reason,
            )

        await self.validate_branch_exists(context)
        return effective_document_branch


__all__ = ["BranchResolver"]
