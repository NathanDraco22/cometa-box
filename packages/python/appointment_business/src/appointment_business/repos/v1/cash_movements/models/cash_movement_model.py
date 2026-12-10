from typing import Literal

from pydantic import BaseModel, Field, field_validator

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.common.models import UserInfo

CashMovementType = Literal["in", "out"]


def _normalize_reason(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError("El motivo del movimiento no puede estar vacío.")
    return normalized


class BaseCashMovement(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    docNumber: str = ""
    type: CashMovementType
    amount: int = Field(gt=0)
    reason: str = Field(min_length=1)
    createdBy: UserInfo

    @field_validator("reason", mode="after")
    @classmethod
    def _strip_reason(cls, value: str) -> str:
        return _normalize_reason(value)


class CreateCashMovement(BaseModel):
    """Datos de entrada para registrar un movimiento de caja.

    ``docNumber`` y ``createdBy`` los inyecta el repositorio a partir del
    usuario autenticado; cualquier valor enviado por el cliente se ignora.
    """

    branchId: str = ORIGIN_BRANCH_ID
    type: CashMovementType
    amount: int = Field(gt=0)
    reason: str = Field(min_length=1)

    @field_validator("reason", mode="after")
    @classmethod
    def _strip_reason(cls, value: str) -> str:
        return _normalize_reason(value)


class UpdateCashMovement(BaseModel):
    """Actualización de un movimiento.

    Solo se permite el motivo: ``type`` y ``amount`` son inmutables por regla
    de auditoría.
    """

    reason: str | None = Field(default=None, min_length=1)

    @field_validator("reason", mode="after")
    @classmethod
    def _strip_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_reason(value)


class CashMovementInDb(BaseCashMovement):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
    deletedAt: int | None = None


__all__ = [
    "BaseCashMovement",
    "CashMovementInDb",
    "CashMovementType",
    "CreateCashMovement",
    "UpdateCashMovement",
]
