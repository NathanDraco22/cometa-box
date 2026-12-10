from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.invoices import InvoicePolicy

from ..base import PipelineStep
from ..context import CancelInvoiceContext, CompleteInvoiceContext


class LoadInvoiceStep(PipelineStep[CompleteInvoiceContext]):
    def __init__(self, invoices_repo) -> None:
        self.invoices_repo = invoices_repo

    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = await self.invoices_repo.get_invoice_by_id(
            context.invoice_id, session=context.session
        )
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")

        decision = InvoicePolicy(
            status=invoice.status,
            financial_status=invoice.financialStatus,
            total=invoice.total,
            amount_paid=invoice.amountPaid,
            sale_items_count=len(invoice.saleItems),
        ).can_complete()
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "INVOICE_NOT_DRAFT", decision.reason
            )

        context.invoice = invoice


class LoadInvoiceForCancelStep(PipelineStep[CancelInvoiceContext]):
    def __init__(self, invoices_repo) -> None:
        self.invoices_repo = invoices_repo

    async def execute(self, context: CancelInvoiceContext) -> None:
        invoice = await self.invoices_repo.get_invoice_by_id(
            context.invoice_id, session=context.session
        )
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")

        decision = InvoicePolicy(
            status=invoice.status,
            financial_status=invoice.financialStatus,
            total=invoice.total,
            amount_paid=invoice.amountPaid,
            sale_items_count=len(invoice.saleItems),
        ).can_cancel()
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "INVOICE_ALREADY_CANCELLED",
                decision.reason,
            )

        context.invoice = invoice


class LoadBillingSettingsStep(PipelineStep[CompleteInvoiceContext]):
    def __init__(self, app_settings_repo) -> None:
        self.app_settings_repo = app_settings_repo

    async def execute(self, context: CompleteInvoiceContext) -> None:
        settings = await self.app_settings_repo.get_or_create_settings()
        if not settings.enableBillingModule:
            raise BusinessRuleException(
                "BILLING_MODULE_DISABLED",
                "El módulo de facturación está deshabilitado.",
            )

        context.settings = settings


__all__ = [
    "LoadBillingSettingsStep",
    "LoadInvoiceForCancelStep",
    "LoadInvoiceStep",
]
