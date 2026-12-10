from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from appointment_business.core.policies.common import PolicyDecision

if TYPE_CHECKING:
    from appointment_business.repos.v1.common.models import SaleItem
    from appointment_business.repos.v1.invoices import InvoiceInDb


@dataclass(frozen=True)
class DevolutionPolicy:
    """Decisiones puras sobre el ciclo de vida de una devolución."""

    @staticmethod
    def validate_devolution_items(
        invoice: InvoiceInDb,
        returned_items: list[SaleItem],
        previously_returned_by_product: dict[str, int],
    ) -> PolicyDecision:
        if invoice.status != "completed":
            return PolicyDecision.deny(
                code="DEVOLUTION_INVOICE_NOT_COMPLETED",
                reason=(
                    "Solo se pueden devolver ítems de una factura completada "
                    f"(estado actual: {invoice.status})."
                ),
            )

        if not returned_items:
            return PolicyDecision.deny(
                code="DEVOLUTION_EMPTY_ITEMS",
                reason="La devolución debe incluir al menos un ítem.",
            )

        sold_by_product: dict[str, int] = {}
        for item in invoice.saleItems:
            product_id = item.product.id
            sold_by_product[product_id] = (
                sold_by_product.get(product_id, 0) + item.quantity
            )

        requested_by_product: dict[str, int] = {}
        for item in returned_items:
            product_id = item.product.id
            sold = sold_by_product.get(product_id)
            if sold is None:
                return PolicyDecision.deny(
                    code="DEVOLUTION_QTY_EXCEEDS_SOLD",
                    reason=(
                        f"El producto {product_id} no existe en la factura "
                        "origen."
                    ),
                )

            if item.quantity <= 0:
                return PolicyDecision.deny(
                    code="DEVOLUTION_EMPTY_ITEMS",
                    reason="Las cantidades devueltas deben ser mayores que cero.",
                )

            requested = requested_by_product.get(product_id, 0) + item.quantity
            already_returned = previously_returned_by_product.get(product_id, 0)
            available = sold - already_returned
            if requested > available:
                return PolicyDecision.deny(
                    code="DEVOLUTION_QTY_EXCEEDS_SOLD",
                    reason=(
                        f"La cantidad a devolver de {product_id} supera la "
                        f"disponible ({available})."
                    ),
                )

            requested_by_product[product_id] = requested

        return PolicyDecision.allow()

    @staticmethod
    def can_complete(status: str) -> PolicyDecision:
        if status != "pending":
            return PolicyDecision.deny(
                code="DEVOLUTION_NOT_PENDING",
                reason=(
                    "Solo las devoluciones pendientes pueden completarse "
                    f"(estado actual: {status})."
                ),
            )
        return PolicyDecision.allow()

    @staticmethod
    def can_cancel(status: str) -> PolicyDecision:
        if status == "cancelled":
            return PolicyDecision.deny(
                code="DEVOLUTION_ALREADY_CANCELLED",
                reason="La devolución ya está cancelada.",
            )
        return PolicyDecision.allow()

    @staticmethod
    def should_restore_stock(item: SaleItem) -> bool:
        return item.product.productType == "item"
