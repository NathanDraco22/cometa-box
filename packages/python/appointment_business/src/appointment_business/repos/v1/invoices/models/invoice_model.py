from typing import Literal

from pydantic import BaseModel, Field, model_validator

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.common.models import (
    BankAccountSnapshot,
    ClientInfo,
    DiscountType,
    MixedPaymentPart,
    PaymentDetail,
    PaymentType,
    SaleItem,
    UserInfo,
)

InvoiceStatus = Literal["draft", "completed", "cancelled"]
FinancialStatus = Literal["pending", "paid", "partiallyPaid"]


class BaseInvoice(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    clientId: str
    appointmentId: str | None = None
    saleItems: list[SaleItem] = Field(default_factory=list)
    description: str = ""
    status: InvoiceStatus = "draft"
    financialStatus: FinancialStatus = "pending"
    paymentType: PaymentType = "cash"
    bankReference: str = ""
    bankAccountId: str | None = None
    paymentDetail: PaymentDetail | None = None
    mixedPayments: list[MixedPaymentPart] = Field(default_factory=list)
    discountType: DiscountType | None = None
    discountValue: int = Field(default=0, ge=0)
    itemDiscounts: int = Field(default=0, ge=0)
    invoiceDiscount: int = Field(default=0, ge=0)
    subTotal: int = Field(default=0, ge=0)
    totalIva: int = Field(default=0, ge=0)
    totalCost: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)
    amountPaid: int = Field(default=0, ge=0)
    paidAt: int | None = None
    completedAt: int | None = None
    cancelledAt: int | None = None
    cancellationReason: str | None = None
    cancellationRequestId: str | None = None

    @property
    def totalDiscount(self) -> int:
        return self.itemDiscounts + self.invoiceDiscount

    @property
    def totalRemaining(self) -> int:
        return max(0, self.total - self.amountPaid)


class CreateInvoice(BaseInvoice):
    """Datos de entrada para crear una factura.

    ``docNumber``, ``clientInfo``, los usuarios y los totales son calculados
    por el servidor. La factura siempre se persiste primero como borrador; el
    orquestador decide si debe completarse de inmediato.
    """

    @model_validator(mode="after")
    def _reject_cancelled_on_create(self) -> "CreateInvoice":
        if self.status == "cancelled":
            raise ValueError(
                "Una factura no puede crearse directamente como cancelada."
            )
        return self


class UpdateInvoice(BaseModel):
    clientId: str | None = None
    appointmentId: str | None = None
    saleItems: list[SaleItem] | None = None
    description: str | None = None
    paymentType: PaymentType | None = None
    bankReference: str | None = None
    bankAccountId: str | None = None
    paymentDetail: PaymentDetail | None = None
    mixedPayments: list[MixedPaymentPart] | None = None
    discountType: DiscountType | None = None
    discountValue: int | None = Field(default=None, ge=0)


class InvoiceInDb(BaseInvoice):
    id: str
    docNumber: str
    clientInfo: ClientInfo
    bankAccountSnapshot: BankAccountSnapshot | None = None
    createdBy: UserInfo
    completedBy: UserInfo | None = None
    cancelledBy: UserInfo | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
