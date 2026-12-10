from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.receipts import ReceiptPaymentPolicy
from appointment_business.core.receipts.pipeline.base import PipelineStep
from appointment_business.core.receipts.pipeline.context import (
    CreateReceiptContext,
)


class ResolveBranchStep(PipelineStep[CreateReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CreateReceiptContext) -> None:
        context.create = await self.receipts_repo.resolve_branch(
            context.create
        )


class ValidateBillingEnabledStep(PipelineStep[CreateReceiptContext]):
    def __init__(self, app_settings_repo) -> None:
        self.app_settings_repo = app_settings_repo

    async def execute(self, context: CreateReceiptContext) -> None:
        settings = await self.app_settings_repo.get_or_create_settings()
        if not settings.enableBillingModule:
            raise BusinessRuleException(
                "BILLING_MODULE_DISABLED",
                "El módulo de facturación está deshabilitado.",
            )

        context.settings = settings


class ValidateReceiptPaymentStep(PipelineStep[CreateReceiptContext]):
    async def execute(self, context: CreateReceiptContext) -> None:
        settings = context.settings
        if settings is None:
            raise BusinessRuleException(
                "RECEIPT_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan las preferencias para validar el recibo.",
            )

        decision = ReceiptPaymentPolicy.validate(context.create, settings)
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "RECEIPT_PAYMENT_INVALID",
                decision.reason,
            )


class LoadAndValidateInvoicesStep(PipelineStep[CreateReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CreateReceiptContext) -> None:
        context.invoices = (
            await self.receipts_repo.load_and_validate_invoices(
                context.create, session=context.session
            )
        )


class ApplyPaymentsToInvoicesStep(PipelineStep[CreateReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CreateReceiptContext) -> None:
        await self.receipts_repo.apply_payments_to_invoices(
            context.create,
            context.invoices,
            session=context.session,
        )


class PersistReceiptStep(PipelineStep[CreateReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CreateReceiptContext) -> None:
        create = context.create
        bank_account_snapshot = None
        if context.settings is not None:
            create, bank_account_snapshot = (
                await self.receipts_repo.resolve_direct_bank_account(
                    create, context.settings, session=context.session
                )
            )
            context.create = create

        context.receipt = await self.receipts_repo.persist_receipt(
            create,
            context.created_by,
            session=context.session,
            bank_account_snapshot=bank_account_snapshot,
        )


class BuildCreateReceiptResultStep(PipelineStep[CreateReceiptContext]):
    async def execute(self, context: CreateReceiptContext) -> None:
        if context.receipt is None:
            raise BusinessRuleException(
                "RECEIPT_PIPELINE_RESULT_MISSING",
                "El recibo registrado no está disponible.",
            )

        context.result = context.receipt


__all__ = [
    "ApplyPaymentsToInvoicesStep",
    "BuildCreateReceiptResultStep",
    "LoadAndValidateInvoicesStep",
    "PersistReceiptStep",
    "ResolveBranchStep",
    "ValidateBillingEnabledStep",
    "ValidateReceiptPaymentStep",
]
