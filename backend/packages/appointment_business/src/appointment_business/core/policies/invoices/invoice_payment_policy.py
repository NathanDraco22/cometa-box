from __future__ import annotations

import math
from typing import TYPE_CHECKING

from appointment_business.core.policies.common import PolicyDecision

if TYPE_CHECKING:
    from appointment_business.repos.v1.app_settings.models.app_setting_model import (
        AppSettingInDb,
        CurrencyCode,
    )
    from appointment_business.repos.v1.common.models import PaymentDetail


# Código nuevo del contrato de errores: el cliente Dart debe mapearlo en
# ``defaultErrorMessages`` como INVOICE_PAYMENT_INVALID.
class InvoicePaymentPolicy:
    """Valida la referencia bancaria y el detalle de pago en efectivo."""

    @staticmethod
    def validate(
        payment_type: str,
        bank_reference: str,
        payment_detail: PaymentDetail | None,
        settings: AppSettingInDb,
        total: int,
    ) -> PolicyDecision:
        if not settings.enableBillingModule:
            return PolicyDecision.deny(
                code="BILLING_MODULE_DISABLED",
                reason="El módulo de facturación está deshabilitado.",
            )

        if payment_type == "mixed" and not settings.useMixedPayments:
            return PolicyDecision.deny(
                code="MIXED_PAYMENT_INVALID",
                reason="Los pagos combinados están deshabilitados.",
            )

        if payment_type in {"card", "transfer"} and not bank_reference.strip():
            return PolicyDecision.deny(
                code="INVOICE_PAYMENT_INVALID",
                reason=(
                    "La referencia bancaria es obligatoria para pagos con "
                    "tarjeta o transferencia."
                ),
            )

        if payment_detail is None:
            return PolicyDecision.allow()

        if payment_type != "cash":
            return PolicyDecision.deny(
                code="INVOICE_PAYMENT_INVALID",
                reason=(
                    "El detalle de pago en efectivo solo aplica al tipo de "
                    "pago cash."
                ),
            )

        if total <= 0:
            return PolicyDecision.deny(
                code="INVOICE_PAYMENT_INVALID",
                reason=(
                    "No se espera detalle de pago para una factura sin "
                    "cobro efectivo."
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
                    code="INVOICE_PAYMENT_INVALID",
                    reason=(
                        "El pago en moneda secundaria no está habilitado o "
                        "no tiene tasa de cambio válida."
                    ),
                )
            converted = math.floor(
                payment_detail.tenderedAmount
                * payment_detail.exchangeRate
                + 0.5
            )
        else:
            return PolicyDecision.deny(
                code="INVOICE_PAYMENT_INVALID",
                reason=(
                    "La moneda del pago no corresponde a la moneda primaria "
                    "ni secundaria configurada."
                ),
            )

        expected_change = converted - total
        if (
            converted < total
            or payment_detail.changeAmount != expected_change
        ):
            return PolicyDecision.deny(
                code="INVOICE_PAYMENT_INVALID",
                reason=(
                    "El monto recibido no cubre el total o el vuelto no "
                    "coincide con la diferencia."
                ),
            )

        return PolicyDecision.allow()
