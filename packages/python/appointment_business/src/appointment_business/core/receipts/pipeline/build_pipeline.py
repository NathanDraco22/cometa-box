from appointment_business.core.receipts.pipeline.base import Pipeline
from appointment_business.core.receipts.pipeline.context import (
    CancelReceiptContext,
    CreateReceiptContext,
)
from appointment_business.core.receipts.pipeline.steps import (
    ApplyPaymentsToInvoicesStep,
    BuildCancelReceiptResultStep,
    BuildCreateReceiptResultStep,
    LoadAndValidateInvoicesStep,
    LoadReceiptForCancelStep,
    MarkReceiptCancelledStep,
    PersistReceiptStep,
    RegisterReceiptRefundCashMovementStep,
    ResolveBranchStep,
    RevertInvoicesPaymentStep,
    ValidateBillingEnabledStep,
    ValidateReceiptPaymentStep,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.cash_movements import (
    CashMovementsRepository,
)
from appointment_business.repos.v1.receipts import ReceiptsRepository


def build_create_receipt_pipeline(
    receipts_repo: ReceiptsRepository | None = None,
    app_settings_repo: AppSettingsRepository | None = None,
) -> Pipeline[CreateReceiptContext]:
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    app_settings_repo = (
        app_settings_repo or AppSettingsRepository.get_instance()
    )

    return Pipeline(
        [
            ResolveBranchStep(receipts_repo),
            ValidateBillingEnabledStep(app_settings_repo),
            ValidateReceiptPaymentStep(),
            LoadAndValidateInvoicesStep(receipts_repo),
            ApplyPaymentsToInvoicesStep(receipts_repo),
            PersistReceiptStep(receipts_repo),
            BuildCreateReceiptResultStep(),
        ]
    )


def build_cancel_receipt_pipeline(
    receipts_repo: ReceiptsRepository | None = None,
    cash_movements_repo: CashMovementsRepository | None = None,
) -> Pipeline[CancelReceiptContext]:
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    cash_movements_repo = (
        cash_movements_repo or CashMovementsRepository.get_instance()
    )

    return Pipeline(
        [
            LoadReceiptForCancelStep(receipts_repo),
            RevertInvoicesPaymentStep(receipts_repo),
            RegisterReceiptRefundCashMovementStep(cash_movements_repo),
            MarkReceiptCancelledStep(receipts_repo),
            BuildCancelReceiptResultStep(),
        ]
    )


__all__ = [
    "build_cancel_receipt_pipeline",
    "build_create_receipt_pipeline",
]
