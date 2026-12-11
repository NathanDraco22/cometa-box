from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from appointment_business.repos.v1.common.models import SaleItem


def _round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


@dataclass(frozen=True)
class InvoiceTotalsBreakdown:
    items: list[SaleItem]
    sub_total: int
    item_discounts: int
    invoice_discount: int
    total_iva: int
    total_cost: int
    total: int


@dataclass(frozen=True)
class InvoiceTotalsPolicy:
    """Cálculos puros de importes de factura (todo en centavos)."""

    @staticmethod
    def normalize_sale_items(
        items: list[SaleItem], tax_rate: float
    ) -> list[SaleItem]:
        normalized: list[SaleItem] = []

        for item in items:
            sub_total = max(0, item.quantity * item.price)
            total_discount = 0

            if item.discountType == "percentage":
                percentage = max(0, min(100, item.discountValue))
                total_discount = _round_half_up(sub_total * percentage / 100)
            elif item.discountType == "amount":
                total_discount = min(sub_total, max(0, item.discountValue))

            discounted = max(0, sub_total - total_discount)
            iva = (
                _round_half_up(discounted * tax_rate / 100)
                if item.product.hasIva
                else 0
            )
            total = discounted + iva

            normalized.append(
                item.model_copy(
                    update={
                        "subTotal": sub_total,
                        "totalDiscount": total_discount,
                        "iva": iva,
                        "total": total,
                    }
                )
            )

        return normalized

    @staticmethod
    def calculate_invoice_totals(
        items: list[SaleItem],
        discount_type: str | None,
        discount_value: int,
    ) -> InvoiceTotalsBreakdown:
        items_total = sum(item.total for item in items)

        invoice_discount = 0
        if discount_type == "percentage":
            percentage = max(0, min(100, discount_value))
            invoice_discount = _round_half_up(items_total * percentage / 100)
        elif discount_type == "amount":
            invoice_discount = min(items_total, max(0, discount_value))

        return InvoiceTotalsBreakdown(
            items=items,
            sub_total=sum(item.subTotal for item in items),
            item_discounts=sum(item.totalDiscount for item in items),
            invoice_discount=invoice_discount,
            total_iva=sum(item.iva for item in items),
            total_cost=sum(item.cost * item.quantity for item in items),
            total=max(0, items_total - invoice_discount),
        )
