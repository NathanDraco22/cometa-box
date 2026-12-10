from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    PaymentMethod,
    UserInfo,
)

CancellationRequestStatus = Literal[
    "pending", "approved", "rejected", "cancelled"
]


class BaseReceiptCancellationRequest(BaseModel):
    docNumber: str = ""
    branchId: str = ORIGIN_BRANCH_ID
    receiptId: str
    receiptDocNumber: str
    receiptTotal: int
    receiptPaymentMethod: PaymentMethod
    clientId: str
    clientInfo: ClientInfo
    reason: str = Field(min_length=3)
    requestedBy: UserInfo


class CreateReceiptCancellationRequest(BaseModel):
    receiptId: str
    reason: str = Field(min_length=3)
    requestedBy: UserInfo | None = None


class ApproveCancellationRequestBody(BaseModel):
    reviewNotes: str = ""


ApproveReceiptCancellationRequestBody = ApproveCancellationRequestBody


class RejectCancellationRequestBody(BaseModel):
    reviewNotes: str = Field(min_length=3)


RejectReceiptCancellationRequestBody = RejectCancellationRequestBody


class PendingCountResponse(BaseModel):
    count: int = Field(ge=0)


class ReceiptCancellationRequestInDb(BaseReceiptCancellationRequest):
    id: str
    status: CancellationRequestStatus = "pending"
    reviewedBy: UserInfo | None = None
    reviewedAt: int | None = None
    reviewNotes: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
