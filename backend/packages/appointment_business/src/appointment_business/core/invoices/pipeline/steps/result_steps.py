from appointment_business.core.exceptions import BusinessRuleException

from ..base import PipelineStep
from ..context import CancelInvoiceContext, CompleteInvoiceContext


class BuildCompleteInvoiceResultStep(
    PipelineStep[CompleteInvoiceContext]
):
    def __init__(self, invoices_repo=None) -> None:
        self.invoices_repo = invoices_repo

    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None and self.invoices_repo is not None:
            invoice = await self.invoices_repo.get_invoice_by_id(
                context.invoice_id, session=context.session
            )

        if invoice is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_RESULT_MISSING",
                "La factura completada no está disponible.",
            )

        context.invoice = invoice
        context.result = invoice


class BuildCancelInvoiceResultStep(PipelineStep[CancelInvoiceContext]):
    def __init__(self, invoices_repo=None) -> None:
        self.invoices_repo = invoices_repo

    async def execute(self, context: CancelInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None and self.invoices_repo is not None:
            invoice = await self.invoices_repo.get_invoice_by_id(
                context.invoice_id, session=context.session
            )

        if invoice is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_RESULT_MISSING",
                "La factura cancelada no está disponible.",
            )

        context.invoice = invoice
        context.result = invoice


__all__ = [
    "BuildCancelInvoiceResultStep",
    "BuildCompleteInvoiceResultStep",
]
