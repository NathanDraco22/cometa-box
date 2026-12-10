from __future__ import annotations

import math
from typing import TYPE_CHECKING

from appointment_business.core.policies.common import PolicyDecision

if TYPE_CHECKING:
    from appointment_business.repos.v1.app_settings.models.app_setting_model import (
        AppSettingInDb,
        CurrencyCode,
    )
    from appointment_business.repos.v1.receipts.models.receipt_model import (
        BaseReceipt,
    )


def _round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


class ReceiptPaymentPolicy:
    """Valida el pago de un recibo antes de aplicarlo a sus facturas."""

    @staticmethod
    def validate(
        receipt: BaseReceipt,
        settings: AppSettingInDb,
    ) -> PolicyDecision:
        if not settings.enableBillingModule:
            return PolicyDecision.deny(
                code="BILLING_MODULE_DISABLED",
                reason="El módulo de facturación está deshabilitado.",
            )

        if (
            receipt.total <= 0
            or len(receipt.appliedInvoices) != 1
            or receipt.appliedInvoices[0].amountApplied != receipt.total
        ):
            return PolicyDecision.deny(
                code="RECEIPT_PAYMENT_INVALID",
                reason=(
                    "El total del recibo debe ser mayor que cero, aplicar a "
                    "exactamente una factura y coincidir con el monto aplicado."
                ),
            )

        if (
            receipt.paymentMethod in {"card", "transfer"}
            and not receipt.bankReference.strip()
        ):
            return PolicyDecision.deny(
                code="RECEIPT_PAYMENT_INVALID",
                reason=(
                    "La referencia bancaria es obligatoria para pagos con "
                    "tarjeta o transferencia."
                ),
            )

        payment_detail = receipt.paymentDetail
        if payment_detail is None:
            return PolicyDecision.allow()

        if receipt.paymentMethod != "cash":
            return PolicyDecision.deny(
                code="RECEIPT_PAYMENT_INVALID",
                reason=(
                    "El detalle de pago en efectivo solo aplica al método de "
                    "pago cash."
                ),
            )

        primary_currency: CurrencyCode = settings.currency
        secondary_currency: CurrencyCode = settings.secondaryCurrency

        if payment_detail.paidCurrency == primary_currency:
            converted = payment_detail.tenderedAmount
        elif payment_detail.paidCurrency == secondary_currency:
            if (
                not settings.allowSecondaryCurrencyPayment
                or settings.exchangeRate <= 0
            ):
                return PolicyDecision.deny(
                    code="RECEIPT_PAYMENT_INVALID",
                    reason=(
                        "El pago en moneda secundaria no está habilitado o "
                        "no tiene tasa de cambio válida."
                    ),
                )
            converted = _round_half_up(
                payment_detail.tenderedAmount
                * payment_detail.exchangeRate
            )
        else:
            return PolicyDecision.deny(
                code="RECEIPT_PAYMENT_INVALID",
                reason=(
                    "La moneda del pago no corresponde a la moneda primaria "
                    "ni secundaria configurada."
                ),
            )

        expected_change = converted - receipt.total
        if (
            converted < receipt.total
            or payment_detail.changeAmount != expected_change
        ):
            return PolicyDecision.deny(
                code="RECEIPT_PAYMENT_INVALID",
                reason=(
                    "El monto recibido no cubre el total o el vuelto no "
                    "coincide con la diferencia."
                ),
            )

        return PolicyDecision.allow()


__all__ = ["ReceiptPaymentPolicy"]
