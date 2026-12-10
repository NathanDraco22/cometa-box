from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from appointment_business.repos.v1.common.models import MixedPaymentPart

_MIXED_METHODS = {"cash", "card", "transfer"}


@dataclass(frozen=True)
class MixedPaymentDecision:
    allowed: bool
    code: str | None = None
    reason: str | None = None
    change_amount: int = 0
    applied_amounts: list[int] = field(default_factory=list)


@dataclass(frozen=True)
class MixedPaymentPolicy:
    """Valida y reparte los tramos de un pago combinado."""

    @staticmethod
    def evaluate(
        payment_type: str,
        total: int,
        parts: list[MixedPaymentPart],
    ) -> MixedPaymentDecision:
        if payment_type != "mixed":
            if parts:
                return MixedPaymentDecision(
                    allowed=False,
                    code="MIXED_PAYMENT_INVALID",
                    reason=(
                        "Solo un pago de tipo mixed puede tener tramos "
                        "combinados."
                    ),
                )
            return MixedPaymentDecision(allowed=True)

        if len(parts) < 2:
            return MixedPaymentDecision(
                allowed=False,
                code="MIXED_PAYMENT_INVALID",
                reason="El pago combinado requiere al menos dos tramos.",
            )

        methods: list[str] = []
        for part in parts:
            if part.method not in _MIXED_METHODS:
                return MixedPaymentDecision(
                    allowed=False,
                    code="MIXED_PAYMENT_INVALID",
                    reason=f"Método de pago no permitido: {part.method}.",
                )
            if part.amount <= 0:
                return MixedPaymentDecision(
                    allowed=False,
                    code="MIXED_PAYMENT_INVALID",
                    reason="Cada tramo debe tener un monto mayor que cero.",
                )
            methods.append(part.method)

        if len(methods) != len(set(methods)):
            return MixedPaymentDecision(
                allowed=False,
                code="MIXED_PAYMENT_INVALID",
                reason="Cada método de pago puede aparecer una sola vez.",
            )

        total_paid = sum(part.amount for part in parts)
        if total_paid < total:
            return MixedPaymentDecision(
                allowed=False,
                code="MIXED_PAYMENT_INVALID",
                reason=(
                    "La suma de los tramos no cubre el total de la factura "
                    f"({total_paid} < {total})."
                ),
            )

        excess = total_paid - total
        applied_amounts = [part.amount for part in parts]

        if excess > 0:
            cash_index = next(
                (
                    index
                    for index, part in enumerate(parts)
                    if part.method == "cash"
                ),
                None,
            )
            if (
                cash_index is None
                or parts[cash_index].amount <= excess
            ):
                return MixedPaymentDecision(
                    allowed=False,
                    code="MIXED_PAYMENT_INVALID",
                    reason=(
                        "El excedente solo puede devolverse en efectivo y "
                        "debe ser menor que el tramo cash."
                    ),
                )
            applied_amounts[cash_index] -= excess

        return MixedPaymentDecision(
            allowed=True,
            change_amount=excess,
            applied_amounts=applied_amounts,
        )
