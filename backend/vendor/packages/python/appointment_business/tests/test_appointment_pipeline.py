from contextlib import asynccontextmanager
from typing import Self

import pytest

from appointment_business.core.appointment_requests import approve_appointment_request
from appointment_business.core.appointment_requests.pipeline.build_pipeline import (
    build_approve_appointment_request_pipeline,
)
from appointment_business.core.appointment_requests.pipeline.context import (
    ApproveAppointmentRequestContext,
    ApproveAppointmentRequestData,
)
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.appointment_requests import AppointmentRequestInDb
from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    CreateAppointment,
)
from appointment_business.repos.v1.clients import ClientInDb
from appointment_business.repos.v1.users import UserInDb

EXPECTED_STEPS = [
    "ValidateRequestStep",
    "ValidateAssigneeStep",
    "ValidateTimeSlotStep",
    "ResolveOrCreateClientStep",
    "PersistAppointmentStep",
    "ApproveRequestStep",
    "BuildResultStep",
]


class FakeSessionTransaction:
    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeSession:
    async def start_transaction(self) -> FakeSessionTransaction:
        return FakeSessionTransaction()


@asynccontextmanager
async def fake_session_factory():
    yield FakeSession()


def _request(status: str = "pending") -> AppointmentRequestInDb:
    return AppointmentRequestInDb(
        id="REQ-1",
        requesterName="Ana Pérez",
        phone="5551234",
        reason="Dolor de espalda",
        status=status,  # type: ignore[arg-type]
        createdAt=1_700_000_000_000,
    )


def _user(
    user_id: str = "U1",
    can_receive: bool = True,
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        role="staff",
        accessLevel=10,
        canReceiveAppointments=can_receive,
        telegramChatId="chat-1",
        createdAt=1_700_000_000_000,
    )


def _client(client_id: str = "C1") -> ClientInDb:
    return ClientInDb(
        id=client_id,
        fullName="Ana Pérez",
        phone="5551234",
        createdAt=1_700_000_000_000,
    )


def _data(rrule: str | None = None) -> ApproveAppointmentRequestData:
    return ApproveAppointmentRequestData(
        assigned_user_id="U1",
        start_at=1_700_000_000_000,
        end_at=1_700_000_360_000,
        rrule=rrule,
    )


class FakeAppointmentRequestsRepository:
    def __init__(
        self,
        events: list[str],
        request: AppointmentRequestInDb,
    ) -> None:
        self.events = events
        self.request = request

    async def get_appointment_request_by_id(
        self, appointment_request_id: str, session=None
    ) -> AppointmentRequestInDb | None:
        self.events.append("load_request")
        return self.request

    async def mark_approved(
        self,
        appointment_request_id: str,
        *,
        resolved_appointment_id: str,
        resolved_client_id: str,
        resolved_by_user_id: str,
        session=None,
    ) -> AppointmentRequestInDb:
        self.events.append("mark_approved")
        self.request = self.request.model_copy(
            update={
                "status": "approved",
                "resolvedAppointmentId": resolved_appointment_id,
                "resolvedClientId": resolved_client_id,
                "resolvedByUserId": resolved_by_user_id,
                "resolvedAt": 1_700_000_500_000,
            }
        )
        return self.request


class FakeUsersRepository:
    def __init__(
        self, events: list[str], user: UserInDb | None = None
    ) -> None:
        self.events = events
        self.user = user if user is not None else _user()

    async def get_user_by_id(
        self, user_id: str, session=None
    ) -> UserInDb | None:
        self.events.append("load_assignee")
        return self.user


class FakeAppointmentsRepository:
    def __init__(
        self,
        events: list[str],
        overlap_error: bool = False,
    ) -> None:
        self.events = events
        self.overlap_error = overlap_error

    async def assert_slot_available(self, **kwargs: object) -> None:
        self.events.append("validate_slot")
        if self.overlap_error:
            raise BusinessRuleException(
                "APPOINTMENT_OVERLAP", "Horario ocupado."
            )

    async def create_appointment(
        self, create_appointment: CreateAppointment, session=None
    ) -> AppointmentInDb:
        self.events.append("persist_appointment")
        return AppointmentInDb(
            id="APT-1",
            createdAt=1_700_000_500_000,
            searchPrefixes=[],
            **create_appointment.model_dump(),
        )


class FakeClientsRepository:
    def __init__(
        self,
        events: list[str],
        phone_client: ClientInDb | None = None,
    ) -> None:
        self.events = events
        self.phone_client = phone_client

    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        self.events.append("load_client_by_id")
        return self.phone_client

    async def get_client_by_phone(self, phone: str, session=None):
        self.events.append("load_client_by_phone")
        return self.phone_client

    async def create_client(self, create_client, session=None):
        self.events.append("create_client")
        return _client("C-NEW")


class RecordingNotifier:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    async def notify_request_approved(self, *args: object, **kwargs: object) -> None:
        self.events.append("notify")


def _build_pipeline(
    events: list[str],
    request: AppointmentRequestInDb | None = None,
    user: UserInDb | None = None,
    phone_client: ClientInDb | None = None,
    overlap_error: bool = False,
):
    return build_approve_appointment_request_pipeline(
        appointment_requests_repo=FakeAppointmentRequestsRepository(
            events, request or _request()
        ),
        users_repo=FakeUsersRepository(events, user),
        appointments_repo=FakeAppointmentsRepository(events, overlap_error),
        clients_repo=FakeClientsRepository(events, phone_client),
    )


def _context(data: ApproveAppointmentRequestData | None = None):
    return ApproveAppointmentRequestContext(
        appointment_request_id="REQ-1",
        request_data=data or _data(),
        approved_by=_user("U-ADMIN"),
    )


@pytest.mark.asyncio
async def test_pipeline_runs_steps_in_order_and_builds_result() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, phone_client=_client())

    result = await pipeline.run(_context())

    assert result.executed_steps == EXPECTED_STEPS
    assert result.skipped_steps == []
    assert events == [
        "load_request",
        "load_assignee",
        "validate_slot",
        "load_client_by_phone",
        "persist_appointment",
        "mark_approved",
    ]
    assert result.context.result is not None
    assert result.context.result.appointment.id == "APT-1"
    assert result.context.result.request.status == "approved"
    assert result.context.result.request.resolvedAppointmentId == "APT-1"


@pytest.mark.asyncio
async def test_pipeline_aborts_when_request_is_not_pending() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, request=_request(status="approved"))

    with pytest.raises(BusinessRuleException) as error:
        await pipeline.run(_context())

    assert error.value.code == "REQUEST_NOT_PENDING"
    assert "load_assignee" not in events
    assert "persist_appointment" not in events


@pytest.mark.asyncio
async def test_pipeline_aborts_when_assignee_cannot_receive_appointments() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, user=_user(can_receive=False))

    with pytest.raises(BusinessRuleException) as error:
        await pipeline.run(_context())

    assert error.value.code == "ASSIGNED_USER_CANNOT_RECEIVE_APPOINTMENTS"
    assert "validate_slot" not in events


@pytest.mark.asyncio
async def test_pipeline_aborts_on_overlap() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, overlap_error=True)

    with pytest.raises(BusinessRuleException) as error:
        await pipeline.run(_context())

    assert error.value.code == "APPOINTMENT_OVERLAP"
    assert "persist_appointment" not in events
    assert "mark_approved" not in events


@pytest.mark.asyncio
async def test_pipeline_creates_client_when_phone_does_not_exist() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, phone_client=None)

    result = await pipeline.run(_context())

    assert "create_client" in events
    assert result.context.result is not None
    assert result.context.result.client.id == "C-NEW"


@pytest.mark.asyncio
async def test_pipeline_reuses_client_when_phone_exists() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, phone_client=_client("C-EXISTING"))

    result = await pipeline.run(_context())

    assert "create_client" not in events
    assert result.context.result is not None
    assert result.context.result.client.id == "C-EXISTING"


@pytest.mark.asyncio
async def test_orchestrator_notifies_after_pipeline_runs() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, phone_client=_client())
    notifier = RecordingNotifier(events)

    result = await approve_appointment_request(
        "REQ-1",
        _data(),
        _user("U-ADMIN"),
        notifier=notifier,
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )

    assert result.request.status == "approved"
    assert events[-1] == "notify"
    assert events.index("mark_approved") < events.index("notify")


@pytest.mark.asyncio
async def test_orchestrator_does_not_notify_when_pipeline_aborts() -> None:
    events: list[str] = []
    pipeline = _build_pipeline(events, request=_request(status="rejected"))
    notifier = RecordingNotifier(events)

    with pytest.raises(BusinessRuleException):
        await approve_appointment_request(
            "REQ-1",
            _data(),
            _user("U-ADMIN"),
            notifier=notifier,
            pipeline=pipeline,
            session_factory=fake_session_factory,
        )

    assert "notify" not in events
