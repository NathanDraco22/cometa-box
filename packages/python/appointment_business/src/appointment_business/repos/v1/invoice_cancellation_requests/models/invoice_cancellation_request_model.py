from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    PaymentType,
    UserInfo,
)
from appointment_business.repos.v1.invoices.models.invoice_model import (
    InvoiceStatus,
)

CancellationRequestStatus = Literal[
    "pending", "approved", "rejected", "cancelled"
]


class BaseInvoiceCancellationRequest(BaseModel):
    docNumber: str = ""
    branchId: str = ORIGIN_BRANCH_ID
    invoiceId: str
    invoiceDocNumber: str
    invoiceTotal: int
    invoicePaymentType: PaymentType
    invoiceStatus: InvoiceStatus
    clientId: str
    clientInfo: ClientInfo
    reason: str = Field(min_length=3)
    requestedBy: UserInfo


class CreateInvoiceCancellationRequest(BaseModel):
    invoiceId: str
    reason: str = Field(min_length=3)
    requestedBy: UserInfo | None = None


class ApproveCancellationRequestBody(BaseModel):
    reviewNotes: str = ""


class RejectCancellationRequestBody(BaseModel):
    reviewNotes: str = Field(min_length=3)


class InvoiceCancellationRequestInDb(BaseInvoiceCancellationRequest):
    id: str
    status: CancellationRequestStatus = "pending"
    reviewedBy: UserInfo | None = None
    reviewedAt: int | None = None
    reviewNotes: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
