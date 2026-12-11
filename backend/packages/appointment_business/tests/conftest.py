"""Shared test defaults.

Repository tests focus on domain behavior, not HTTP branch headers. They use a
permissive ``BranchResolver`` by default; resolver-specific tests instantiate
the real class directly with a fake ``BranchesRepository``.
"""

import pytest

from appointment_business.core.branches import BranchResolver
from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.tenant import appointmentCtx


class _PermissiveBranchResolver:
    async def resolve(self, requested_branch_id: str | None = None) -> str:
        return (
            requested_branch_id
            or appointmentCtx.get().branchId
            or ORIGIN_BRANCH_ID
        )

    async def validate_branch_exists(self, branch_id: str) -> str:
        return branch_id

    async def assert_document_branch(
        self,
        document_branch_id: str | None,
        *,
        context_branch_id: str | None = None,
    ) -> str:
        return (
            document_branch_id
            or context_branch_id
            or appointmentCtx.get().branchId
            or ORIGIN_BRANCH_ID
        )


@pytest.fixture(autouse=True)
def _permissive_branch_resolver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resolver = _PermissiveBranchResolver()
    monkeypatch.setattr(
        BranchResolver,
        "get_instance",
        classmethod(lambda cls: resolver),
    )
