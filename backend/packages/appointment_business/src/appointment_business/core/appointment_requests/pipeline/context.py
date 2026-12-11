from dataclasses import dataclass, field
from typing import Any, Literal

from appointment_business.repos.v1.appointment_requests import AppointmentRequestInDb
from appointment_business.repos.v1.appointments import AppointmentInDb
from appointment_business.repos.v1.clients import ClientInDb
from appointment_business.repos.v1.users import UserInDb


@dataclass(frozen=True)
class ApproveAppointmentRequestData:
    """Transport-agnostic input for the approval use case."""

    assigned_user_id: str
    start_at: int
    end_at: int
    branch_id: str | None = None
    client_id: str | None = None
    title: str | None = None
    service_type: str | None = None
    modality: Literal["in_person", "remote"] | None = None
    location: str | None = None
    priority: Literal["normal", "urgent"] | None = None
    notes: str | None = None
    internal_notes: str | None = None
    rrule: str | None = None
    recurrence_series_id: str | None = None
    recurrence_exception_dates: list[int] = field(default_factory=list)
    is_recurrence_exception: bool = False
    original_start_at: int | None = None


@dataclass
class ApproveAppointmentRequestResult:
    appointment: AppointmentInDb
    client: ClientInDb
    request: AppointmentRequestInDb


@dataclass
class ApproveAppointmentRequestContext:
    # Inputs
    appointment_request_id: str
    request_data: ApproveAppointmentRequestData
    approved_by: UserInDb
    session: Any = None

    # Intermediate data
    appointment_request: AppointmentRequestInDb | None = None
    assigned_user: UserInDb | None = None
    client: ClientInDb | None = None
    appointment: AppointmentInDb | None = None

    # Result
    result: ApproveAppointmentRequestResult | None = None
