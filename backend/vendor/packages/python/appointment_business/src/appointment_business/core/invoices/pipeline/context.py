from dataclasses import dataclass, field
from typing import Any

from appointment_business.core.policies.invoices import (
    InvoiceTotalsBreakdown,
    MixedPaymentDecision,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.cash_movements import CashMovementInDb
from appointment_business.repos.v1.common.models import SaleItem
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.receipts import ReceiptInDb
from appointment_business.repos.v1.users import UserInDb


@dataclass
class CompleteInvoiceContext:
    # Inputs
    invoice_id: str
    completed_by: UserInDb
    session: Any = None

    # Intermediate data
    invoice: InvoiceInDb | None = None
    settings: AppSettingInDb | None = None
    normalized_items: list[SaleItem] = field(default_factory=list)
    breakdown: InvoiceTotalsBreakdown | None = None
    payment_decision: MixedPaymentDecision | None = None
    mixed_receipts: list[ReceiptInDb] = field(default_factory=list)

    # Result
    result: InvoiceInDb | None = None


@dataclass
class CancelInvoiceContext:
    # Inputs
    invoice_id: str
    cancelled_by: UserInDb
    reason: str | None = None
    cancellation_request_id: str | None = None
    movement_document_id: str | None = None
    session: Any = None

    # Intermediate data
    invoice: InvoiceInDb | None = None
    settings: AppSettingInDb | None = None
    cancelled_receipts: list[ReceiptInDb] = field(default_factory=list)
    refund_cash_amount: int = 0
    refund_cash_movement: CashMovementInDb | None = None

    # Result
    result: InvoiceInDb | None = None


__all__ = ["CancelInvoiceContext", "CompleteInvoiceContext"]
