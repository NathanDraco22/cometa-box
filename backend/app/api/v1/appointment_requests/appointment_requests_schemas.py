from typing import Literal

from pydantic import BaseModel

from appointment_business.core.appointment_requests.pipeline.context import (
    ApproveAppointmentRequestData,
)
from appointment_business.repos.v1.appointment_requests.models.appointment_request_model import (
    AppointmentRequestInDb,
)
from appointment_business.repos.v1.appointments.models.appointment_model import (
    AppointmentInDb,
)
from appointment_business.repos.v1.clients.models.client_model import ClientInDb


class ApproveAppointmentRequest(BaseModel):
    assignedUserId: str
    startAt: int
    endAt: int
    branchId: str | None = None
    clientId: str | None = None
    title: str | None = None
    serviceType: str | None = None
    modality: Literal["in_person", "remote"] | None = None
    location: str | None = None
    priority: Literal["normal", "urgent"] | None = None
    notes: str | None = None
    internalNotes: str | None = None
    rrule: str | None = None
    recurrenceSeriesId: str | None = None
    recurrenceExceptionDates: list[int] | None = None
    isRecurrenceException: bool | None = None
    originalStartAt: int | None = None

    def to_data(self) -> ApproveAppointmentRequestData:
        return ApproveAppointmentRequestData(
            assigned_user_id=self.assignedUserId,
            start_at=self.startAt,
            end_at=self.endAt,
            branch_id=self.branchId,
            client_id=self.clientId,
            title=self.title,
            service_type=self.serviceType,
            modality=self.modality,
            location=self.location,
            priority=self.priority,
            notes=self.notes,
            internal_notes=self.internalNotes,
            rrule=self.rrule,
            recurrence_series_id=self.recurrenceSeriesId,
            recurrence_exception_dates=self.recurrenceExceptionDates or [],
            is_recurrence_exception=bool(self.isRecurrenceException),
            original_start_at=self.originalStartAt,
        )


class RejectAppointmentRequest(BaseModel):
    rejectionReason: str


class ApproveAppointmentRequestResult(BaseModel):
    appointment: AppointmentInDb
    client: ClientInDb
    request: AppointmentRequestInDb
