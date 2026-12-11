from __future__ import annotations

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.core.policies.common import PolicyDecision


class BranchPolicy:
    """Reglas puras de dominio para sucursales (sin I/O)."""

    @staticmethod
    def is_origin_branch(branch_id: str) -> bool:
        return branch_id == ORIGIN_BRANCH_ID

    @staticmethod
    def can_delete(branch_id: str) -> PolicyDecision:
        if branch_id == ORIGIN_BRANCH_ID:
            return PolicyDecision.deny(
                code="ORIGIN_BRANCH_CANNOT_DELETE",
                reason=(
                    "No se puede eliminar la sucursal por defecto "
                    f"{ORIGIN_BRANCH_ID}."
                ),
            )
        return PolicyDecision.allow()

    @staticmethod
    def can_deactivate(branch_id: str) -> PolicyDecision:
        if branch_id == ORIGIN_BRANCH_ID:
            return PolicyDecision.deny(
                code="ORIGIN_BRANCH_CANNOT_DEACTIVATE",
                reason=(
                    "No se puede desactivar la sucursal por defecto "
                    f"{ORIGIN_BRANCH_ID}."
                ),
            )
        return PolicyDecision.allow()

    @staticmethod
    def validate_branch_match(
        *,
        document_branch_id: str,
        related_branch_id: str,
    ) -> PolicyDecision:
        if document_branch_id != related_branch_id:
            return PolicyDecision.deny(
                code="BRANCH_MISMATCH",
                reason=(
                    "El documento referencia una entidad de otra sucursal "
                    f"({document_branch_id} != {related_branch_id})."
                ),
            )
        return PolicyDecision.allow()


__all__ = ["BranchPolicy"]
