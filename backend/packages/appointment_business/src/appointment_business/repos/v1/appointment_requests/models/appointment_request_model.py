from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)


class BaseAppointmentRequest(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    requesterName: str
    phone: str
    reason: str
    preferredStartAt: int | None = None
    preferredUserId: str | None = None
    status: Literal["pending", "approved", "rejected", "cancelled"] = "pending"
    resolvedAppointmentId: str | None = None
    resolvedClientId: str | None = None
    resolvedByUserId: str | None = None
    resolvedAt: int | None = None
    rejectionReason: str | None = None


class CreateAppointmentRequest(BaseAppointmentRequest):
    pass


class UpdateAppointmentRequest(BaseModel):
    branchId: str | None = None
    requesterName: str | None = None
    phone: str | None = None
    reason: str | None = None
    preferredStartAt: int | None = None
    preferredUserId: str | None = None
    status: Literal["pending", "approved", "rejected", "cancelled"] | None = None
    resolvedAppointmentId: str | None = None
    resolvedClientId: str | None = None
    resolvedByUserId: str | None = None
    resolvedAt: int | None = None
    rejectionReason: str | None = None


class AppointmentRequestInDb(BaseAppointmentRequest):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
