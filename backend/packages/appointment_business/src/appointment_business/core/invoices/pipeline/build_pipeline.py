from appointment_business.core.invoices.pipeline.base import Pipeline
from appointment_business.core.invoices.pipeline.context import (
    CancelInvoiceContext,
    CompleteInvoiceContext,
)
from appointment_business.core.invoices.pipeline.steps import (
    BuildCancelInvoiceResultStep,
    BuildCompleteInvoiceResultStep,
    CancelInvoiceReceiptsStep,
    CreateMixedReceiptsStep,
    DeductStockStep,
    FinalizeInvoiceStep,
    LinkAppointmentStep,
    LoadBillingSettingsStep,
    LoadInvoiceForCancelStep,
    LoadInvoiceStep,
    MarkInvoiceCancelledStep,
    NormalizeInvoiceItemsStep,
    RegisterInvoiceRefundCashMovementStep,
    ResolveInvoiceBankAccountsStep,
    RestoreStockStep,
    UnlinkAppointmentStep,
    ValidateInvoicePaymentStep,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.appointments import AppointmentsRepository
from appointment_business.repos.v1.bank_accounts import BankAccountsRepository
from appointment_business.repos.v1.cash_movements import (
    CashMovementsRepository,
)
from appointment_business.repos.v1.invoices import InvoicesRepository
from appointment_business.repos.v1.product_movements import (
    ProductMovementsRepository,
)
from appointment_business.repos.v1.products import ProductsRepository
from appointment_business.repos.v1.receipts import ReceiptsRepository


def build_complete_invoice_pipeline(
    invoices_repo: InvoicesRepository | None = None,
    app_settings_repo: AppSettingsRepository | None = None,
    products_repo: ProductsRepository | None = None,
    receipts_repo: ReceiptsRepository | None = None,
    appointments_repo: AppointmentsRepository | None = None,
    product_movements_repo: ProductMovementsRepository | None = None,
    bank_accounts_repo: BankAccountsRepository | None = None,
) -> Pipeline[CompleteInvoiceContext]:
    invoices_repo = invoices_repo or InvoicesRepository.get_instance()
    app_settings_repo = (
        app_settings_repo or AppSettingsRepository.get_instance()
    )
    products_repo = products_repo or ProductsRepository.get_instance()
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    appointments_repo = (
        appointments_repo or AppointmentsRepository.get_instance()
    )
    product_movements_repo = (
        product_movements_repo or ProductMovementsRepository.get_instance()
    )
    bank_accounts_repo = (
        bank_accounts_repo or BankAccountsRepository.get_instance()
    )

    return Pipeline(
        [
            LoadInvoiceStep(invoices_repo),
            LoadBillingSettingsStep(app_settings_repo),
            ResolveInvoiceBankAccountsStep(bank_accounts_repo),
            NormalizeInvoiceItemsStep(),
            ValidateInvoicePaymentStep(),
            DeductStockStep(products_repo, product_movements_repo),
            FinalizeInvoiceStep(invoices_repo),
            CreateMixedReceiptsStep(receipts_repo),
            LinkAppointmentStep(appointments_repo),
            BuildCompleteInvoiceResultStep(invoices_repo),
        ]
    )


def build_cancel_invoice_pipeline(
    invoices_repo: InvoicesRepository | None = None,
    products_repo: ProductsRepository | None = None,
    receipts_repo: ReceiptsRepository | None = None,
    appointments_repo: AppointmentsRepository | None = None,
    product_movements_repo: ProductMovementsRepository | None = None,
    cash_movements_repo: CashMovementsRepository | None = None,
) -> Pipeline[CancelInvoiceContext]:
    invoices_repo = invoices_repo or InvoicesRepository.get_instance()
    products_repo = products_repo or ProductsRepository.get_instance()
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    appointments_repo = (
        appointments_repo or AppointmentsRepository.get_instance()
    )
    product_movements_repo = (
        product_movements_repo or ProductMovementsRepository.get_instance()
    )
    cash_movements_repo = (
        cash_movements_repo or CashMovementsRepository.get_instance()
    )

    return Pipeline(
        [
            LoadInvoiceForCancelStep(invoices_repo),
            CancelInvoiceReceiptsStep(receipts_repo),
            RestoreStockStep(products_repo, product_movements_repo),
            RegisterInvoiceRefundCashMovementStep(cash_movements_repo),
            MarkInvoiceCancelledStep(invoices_repo),
            UnlinkAppointmentStep(appointments_repo),
            BuildCancelInvoiceResultStep(invoices_repo),
        ]
    )


__all__ = [
    "build_cancel_invoice_pipeline",
    "build_complete_invoice_pipeline",
]
