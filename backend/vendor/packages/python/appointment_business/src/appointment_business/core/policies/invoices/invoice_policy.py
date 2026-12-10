from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from appointment_business.core.policies.common import PolicyDecision

if TYPE_CHECKING:
    from appointment_business.repos.v1.common.models import SaleItem


@dataclass(frozen=True)
class InvoicePolicy:
    """Decisiones puras sobre el ciclo de vida de una factura."""

    status: str
    financial_status: str
    total: int
    amount_paid: int
    sale_items_count: int

    def can_edit(self) -> PolicyDecision:
        if self.status != "draft":
            return PolicyDecision.deny(
                code="INVOICE_NOT_DRAFT",
                reason=(
                    "Solo las facturas en borrador pueden editarse "
                    f"(estado actual: {self.status})."
                ),
            )
        return PolicyDecision.allow()

    def can_complete(self) -> PolicyDecision:
        if self.status != "draft":
            return PolicyDecision.deny(
                code="INVOICE_NOT_DRAFT",
                reason=(
                    "Solo las facturas en borrador pueden completarse "
                    f"(estado actual: {self.status})."
                ),
            )
        if self.sale_items_count <= 0:
            return PolicyDecision.deny(
                code="INVOICE_EMPTY_ITEMS",
                reason="La factura debe tener al menos un ítem para completarse.",
            )
        return PolicyDecision.allow()

    def can_cancel(self) -> PolicyDecision:
        if self.status == "cancelled":
            return PolicyDecision.deny(
                code="INVOICE_ALREADY_CANCELLED",
                reason="La factura ya está cancelada.",
            )
        return PolicyDecision.allow()

    def can_receive_payment(self, amount: int) -> PolicyDecision:
        if self.status != "completed":
            return PolicyDecision.deny(
                code="INVOICE_NOT_COMPLETED",
                reason=(
                    "Solo las facturas completadas pueden recibir pagos "
                    f"(estado actual: {self.status})."
                ),
            )
        if self.financial_status == "paid":
            return PolicyDecision.deny(
                code="INVOICE_ALREADY_PAID",
                reason="La factura ya está pagada en su totalidad.",
            )

        remaining = max(0, self.total - self.amount_paid)
        if amount <= 0 or amount > remaining:
            return PolicyDecision.deny(
                code="PAYMENT_EXCEEDS_REMAINING",
                reason=(
                    "El monto debe ser mayor que cero y no superar el saldo "
                    f"pendiente ({remaining})."
                ),
            )
        return PolicyDecision.allow()

    @staticmethod
    def compute_financial_status(total: int, amount_paid: int) -> str:
        if total == 0:
            return "paid"
        if amount_paid <= 0:
            return "pending"
        if amount_paid < total:
            return "partiallyPaid"
        return "paid"

    @staticmethod
    def should_affect_stock(item: SaleItem) -> bool:
        return item.product.productType == "item"
