from __future__ import annotations

from appointment_business.core.policies.common import PolicyDecision


class CashMovementPolicy:
    """Reglas puras de los movimientos de caja (entradas y salidas)."""

    @staticmethod
    def validate_creation(
        *,
        billing_enabled: bool,
        amount: int,
        reason: str,
    ) -> PolicyDecision:
        if not billing_enabled:
            return PolicyDecision.deny(
                code="BILLING_MODULE_DISABLED",
                reason="El módulo de facturación está deshabilitado.",
            )

        if amount <= 0:
            return PolicyDecision.deny(
                code="CASH_MOVEMENT_INVALID_AMOUNT",
                reason="El monto del movimiento debe ser mayor que cero.",
            )

        if not reason.strip():
            return PolicyDecision.deny(
                code="CASH_MOVEMENT_EMPTY_REASON",
                reason="El motivo del movimiento es obligatorio.",
            )

        return PolicyDecision.allow()

    @staticmethod
    def can_modify_or_delete(
        *,
        auth_user_id: str | None,
        auth_user_role: str | None,
        created_by_id: str,
    ) -> PolicyDecision:
        if auth_user_id is None:
            return PolicyDecision.deny(
                code="CASH_MOVEMENT_AUTH_REQUIRED",
                reason="Se requiere un usuario autenticado.",
            )

        if auth_user_id == created_by_id or auth_user_role == "admin":
            return PolicyDecision.allow()

        return PolicyDecision.deny(
            code="CASH_MOVEMENT_FORBIDDEN",
            reason=(
                "Solo el creador del movimiento o un administrador puede "
                "modificarlo o eliminarlo."
            ),
        )


__all__ = ["CashMovementPolicy"]
