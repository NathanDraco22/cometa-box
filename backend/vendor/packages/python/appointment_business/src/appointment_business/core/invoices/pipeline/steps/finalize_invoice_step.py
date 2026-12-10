from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.invoices import InvoicePolicy
from appointment_business.repos.v1.common.models import MixedPaymentPart, UserInfo
from appointment_business.tools import TimeTools

from ..base import PipelineStep
from ..context import CompleteInvoiceContext


def normalized_mixed_payments(
    context: CompleteInvoiceContext,
) -> list[MixedPaymentPart]:
    """Aplica los montos efectivos del pago combinado a sus tramos."""

    invoice = context.invoice
    decision = context.payment_decision
    if invoice is None or decision is None:
        return []

    normalized: list[MixedPaymentPart] = []
    for index, part in enumerate(invoice.mixedPayments):
        applied = (
            decision.applied_amounts[index]
            if index < len(decision.applied_amounts)
            else part.amount
        )
        if applied <= 0:
            continue
        normalized.append(part.model_copy(update={"amount": applied}))

    return normalized


class FinalizeInvoiceStep(PipelineStep[CompleteInvoiceContext]):
    def __init__(self, invoices_repo) -> None:
        self.invoices_repo = invoices_repo

    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        breakdown = context.breakdown
        decision = context.payment_decision
        if invoice is None or breakdown is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan datos para finalizar la factura.",
            )

        total = breakdown.total
        if invoice.paymentType == "credit":
            amount_paid = 0
        elif invoice.paymentType == "mixed":
            amount_paid = (
                sum(decision.applied_amounts) if decision is not None else 0
            )
        else:
            amount_paid = total

        financial_status = InvoicePolicy.compute_financial_status(
            total, amount_paid
        )
        now_ms = TimeTools.get_now_in_milliseconds()
        paid_at = now_ms if financial_status == "paid" else None

        completed_by = context.completed_by
        completed_by_info = UserInfo(
            id=completed_by.id,
            username=completed_by.username,
            fullName=completed_by.fullName,
        ).model_dump()

        mixed_payments = [
            part.model_dump() for part in normalized_mixed_payments(context)
        ]

        bank_account_snapshot = (
            invoice.bankAccountSnapshot.model_dump()
            if invoice.bankAccountSnapshot is not None
            else None
        )

        fields = {
            "status": "completed",
            "financialStatus": financial_status,
            "amountPaid": amount_paid,
            "paidAt": paid_at,
            "completedAt": now_ms,
            "completedBy": completed_by_info,
            "bankAccountId": invoice.bankAccountId,
            "bankAccountSnapshot": bank_account_snapshot,
            "saleItems": [
                item.model_dump() for item in context.normalized_items
            ],
            "subTotal": breakdown.sub_total,
            "itemDiscounts": breakdown.item_discounts,
            "invoiceDiscount": breakdown.invoice_discount,
            "totalIva": breakdown.total_iva,
            "totalCost": breakdown.total_cost,
            "total": total,
            "mixedPayments": mixed_payments,
            "updatedAt": now_ms,
        }

        updated = await self.invoices_repo.update_invoice_fields(
            invoice.id, fields, session=context.session
        )
        if updated is None:
            raise BusinessRuleException(
                "INVOICE_NOT_FOUND",
                f"No existe la factura {invoice.id}.",
            )

        context.invoice = updated


__all__ = ["FinalizeInvoiceStep", "normalized_mixed_payments"]
