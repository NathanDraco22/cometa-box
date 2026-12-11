from pydantic import BaseModel, Field

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.common.models import (
    BankAccountSnapshot,
    ClientInfo,
    PaymentDetail,
    PaymentMethod,
    UserInfo,
)


class AppliedInvoice(BaseModel):
    invoiceId: str
    docNumber: str
    amountApplied: int = Field(gt=0)


class BaseReceipt(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    clientId: str
    appliedInvoices: list[AppliedInvoice] = Field(default_factory=list)
    paymentMethod: PaymentMethod
    bankReference: str = ""
    bankAccountId: str | None = None
    paymentDetail: PaymentDetail | None = None
    total: int = Field(ge=0)
    isMixedPayment: bool = False
    cancellationRequestId: str | None = None


class CreateReceipt(BaseReceipt):
    """Datos de entrada para registrar un recibo.

    ``clientInfo`` es opcional: el repositorio lo resuelve desde ``clientId``
    cuando el cliente público solo envía la referencia. ``ReceiptInDb`` siempre
    conserva el snapshot completo.
    """

    clientInfo: ClientInfo | None = None


class ReceiptInDb(BaseReceipt):
    id: str
    docNumber: str
    clientInfo: ClientInfo
    bankAccountSnapshot: BankAccountSnapshot | None = None
    createdBy: UserInfo
    cancelledAt: int | None = None
    cancelledBy: UserInfo | None = None
    cancellationReason: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
    deletedAt: int | None = None
