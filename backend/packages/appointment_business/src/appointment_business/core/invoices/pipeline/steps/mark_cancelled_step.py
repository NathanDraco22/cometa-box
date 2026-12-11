from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.tools import TimeTools

from ..base import PipelineStep
from ..context import CancelInvoiceContext


class MarkInvoiceCancelledStep(PipelineStep[CancelInvoiceContext]):
    def __init__(self, invoices_repo) -> None:
        self.invoices_repo = invoices_repo

    async def execute(self, context: CancelInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la factura para marcarla como cancelada.",
            )

        cancelled_by = context.cancelled_by
        now_ms = TimeTools.get_now_in_milliseconds()
        cancelled_by_info = UserInfo(
            id=cancelled_by.id,
            username=cancelled_by.username,
            fullName=cancelled_by.fullName,
        ).model_dump()

        fields: dict[str, object] = {
            "status": "cancelled",
            "amountPaid": 0,
            "financialStatus": "pending",
            "paidAt": None,
            "cancelledAt": now_ms,
            "cancelledBy": cancelled_by_info,
            "cancellationReason": context.reason,
            "updatedAt": now_ms,
        }
        if context.cancellation_request_id is not None:
            fields["cancellationRequestId"] = context.cancellation_request_id

        updated = await self.invoices_repo.update_invoice_fields(
            invoice.id, fields, session=context.session
        )
        if updated is None:
            raise BusinessRuleException(
                "INVOICE_NOT_FOUND",
                f"No existe la factura {invoice.id}.",
            )

        context.invoice = updated
        context.result = updated


__all__ = ["MarkInvoiceCancelledStep"]
