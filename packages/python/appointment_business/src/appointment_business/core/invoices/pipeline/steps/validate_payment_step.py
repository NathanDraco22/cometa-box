from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.bank_accounts import BankAccountPolicy
from appointment_business.core.policies.invoices import (
    InvoicePaymentPolicy,
    MixedPaymentPolicy,
)

from ..base import PipelineStep
from ..context import CompleteInvoiceContext


class ValidateInvoicePaymentStep(PipelineStep[CompleteInvoiceContext]):
    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        settings = context.settings
        breakdown = context.breakdown
        if invoice is None or settings is None or breakdown is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan datos para validar el pago de la factura.",
            )

        decision = MixedPaymentPolicy.evaluate(
            invoice.paymentType,
            breakdown.total,
            invoice.mixedPayments,
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "MIXED_PAYMENT_INVALID", decision.reason
            )
        context.payment_decision = decision

        bank_account_decision = (
            BankAccountPolicy.validate_mixed_payment_bank_accounts(
                use_bank_accounts=settings.useBankAccounts,
                parts=invoice.mixedPayments,
            )
            if invoice.paymentType == "mixed"
            else BankAccountPolicy.validate_payment_bank_account(
                use_bank_accounts=settings.useBankAccounts,
                payment_type=invoice.paymentType,
                bank_account_id=invoice.bankAccountId,
            )
        )
        if not bank_account_decision.allowed:
            raise BusinessRuleException(
                bank_account_decision.code or "BANK_ACCOUNT_REQUIRED",
                bank_account_decision.reason,
            )

        payment_decision = InvoicePaymentPolicy.validate(
            invoice.paymentType,
            invoice.bankReference,
            invoice.paymentDetail,
            settings,
            breakdown.total,
        )
        if not payment_decision.allowed:
            raise BusinessRuleException(
                payment_decision.code or "INVOICE_PAYMENT_INVALID",
                payment_decision.reason,
            )


__all__ = ["ValidateInvoicePaymentStep"]
