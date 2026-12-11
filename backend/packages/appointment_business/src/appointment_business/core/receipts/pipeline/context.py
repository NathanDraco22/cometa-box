from dataclasses import dataclass, field
from typing import Any

from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.cash_movements import CashMovementInDb
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.receipts import (
    CreateReceipt,
    ReceiptInDb,
)
from appointment_business.repos.v1.users import UserInDb


@dataclass
class CreateReceiptContext:
    # Inputs
    create: CreateReceipt
    created_by: UserInDb
    session: Any = None

    # Intermediate data
    settings: AppSettingInDb | None = None
    invoices: list[InvoiceInDb] = field(default_factory=list)

    # Result
    receipt: ReceiptInDb | None = None
    result: ReceiptInDb | None = None


@dataclass
class CancelReceiptContext:
    # Inputs
    receipt_id: str
    cancelled_by: UserInDb
    reason: str = ""
    session: Any = None

    # Intermediate data
    receipt: ReceiptInDb | None = None
    refund_cash_movement: CashMovementInDb | None = None

    # Result
    result: ReceiptInDb | None = None


__all__ = ["CancelReceiptContext", "CreateReceiptContext"]
