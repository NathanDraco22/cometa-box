from typing import Literal

from pydantic import BaseModel, Field, model_validator

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    SaleItem,
    UserInfo,
)

DevolutionStatus = Literal["pending", "completed", "cancelled"]


class BaseDevolution(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    clientId: str
    clientInfo: ClientInfo
    originalInvoiceId: str
    originalInvoiceDocNumber: str
    returnedItems: list[SaleItem] = Field(default_factory=list)
    description: str = ""
    status: DevolutionStatus = "completed"
    totalCost: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)


class CreateDevolution(BaseModel):
    """Datos de entrada para registrar una devolución.

    ``docNumber``, ``clientInfo``, ``originalInvoiceDocNumber`` y los totales
    son calculados por el servidor a partir de la factura origen. La
    devolución puede registrarse como ``pending`` (sin tocar stock) o
    ``completed`` (el orquestador ejecuta el reingreso de inventario).
    """

    branchId: str = ORIGIN_BRANCH_ID
    clientId: str
    originalInvoiceId: str
    returnedItems: list[SaleItem] = Field(default_factory=list)
    description: str = ""
    status: DevolutionStatus = "completed"

    @model_validator(mode="after")
    def _reject_cancelled_on_create(self) -> "CreateDevolution":
        if self.status == "cancelled":
            raise ValueError(
                "Una devolución no puede crearse directamente como cancelada."
            )
        return self


class UpdateDevolution(BaseModel):
    returnedItems: list[SaleItem] | None = None
    description: str | None = None


class DevolutionInDb(BaseDevolution):
    id: str
    docNumber: str
    createdBy: UserInfo
    completedAt: int | None = None
    completedBy: UserInfo | None = None
    cancelledAt: int | None = None
    cancelledBy: UserInfo | None = None
    cancellationReason: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
