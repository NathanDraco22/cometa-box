from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)


class BaseAppointment(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    title: str | None = None
    reason: str
    serviceType: str | None = None
    modality: Literal["in_person", "remote"] = "in_person"
    location: str | None = None
    priority: Literal["normal", "urgent"] = "normal"
    clientId: str
    clientName: str
    clientPhone: str
    assignedUserId: str
    assignedUserName: str
    createdByUserId: str
    startAt: int
    endAt: int
    status: Literal[
        "scheduled", "confirmed", "completed", "cancelled", "no_show"
    ] = "scheduled"
    confirmedAt: int | None = None
    cancelledReason: str | None = None
    notes: str | None = None
    internalNotes: str | None = None
    sourceRequestId: str | None = None
    invoiceId: str | None = None
    rrule: str | None = None
    recurrenceSeriesId: str | None = None
    recurrenceExceptionDates: list[int] = Field(default_factory=list)
    isRecurrenceException: bool = False
    originalStartAt: int | None = None


class CreateAppointment(BaseAppointment):
    pass


class UpdateAppointment(BaseModel):
    branchId: str | None = None
    title: str | None = None
    reason: str | None = None
    serviceType: str | None = None
    modality: Literal["in_person", "remote"] | None = None
    location: str | None = None
    priority: Literal["normal", "urgent"] | None = None
    clientId: str | None = None
    clientName: str | None = None
    clientPhone: str | None = None
    assignedUserId: str | None = None
    assignedUserName: str | None = None
    createdByUserId: str | None = None
    startAt: int | None = None
    endAt: int | None = None
    status: Literal[
        "scheduled", "confirmed", "completed", "cancelled", "no_show"
    ] | None = None
    confirmedAt: int | None = None
    cancelledReason: str | None = None
    notes: str | None = None
    internalNotes: str | None = None
    sourceRequestId: str | None = None
    invoiceId: str | None = None
    rrule: str | None = None
    recurrenceSeriesId: str | None = None
    recurrenceExceptionDates: list[int] | None = None
    isRecurrenceException: bool | None = None
    originalStartAt: int | None = None


class AppointmentInDb(BaseAppointment):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
