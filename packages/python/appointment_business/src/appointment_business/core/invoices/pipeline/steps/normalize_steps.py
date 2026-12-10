from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.invoices import InvoiceTotalsPolicy

from ..base import PipelineStep
from ..context import CompleteInvoiceContext


class NormalizeInvoiceItemsStep(PipelineStep[CompleteInvoiceContext]):
    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        settings = context.settings
        if invoice is None or settings is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan la factura o la configuración para normalizar ítems.",
            )

        normalized_items = InvoiceTotalsPolicy.normalize_sale_items(
            invoice.saleItems, settings.taxRate
        )
        breakdown = InvoiceTotalsPolicy.calculate_invoice_totals(
            normalized_items,
            invoice.discountType,
            invoice.discountValue,
        )

        context.normalized_items = normalized_items
        context.breakdown = breakdown


__all__ = ["NormalizeInvoiceItemsStep"]
