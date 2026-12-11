from datetime import UTC, datetime
from typing import Any

import pytest

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    AppointmentsRepository,
    CreateAppointment,
    UpdateAppointment,
)


def _ms(year: int, month: int, day: int, hour: int, minute: int = 0) -> int:
    return int(
        datetime(
            year, month, day, hour, minute, tzinfo=UTC
        ).timestamp()
        * 1000
    )


def _appointment(**overrides: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "id": "APT-EXISTING",
        "title": "Cita",
        "reason": "Dolor",
        "serviceType": None,
        "modality": "in_person",
        "location": None,
        "priority": "normal",
        "clientId": "C1",
        "clientName": "Ana Pérez",
        "clientPhone": "5551234",
        "assignedUserId": "U1",
        "assignedUserName": "Staff One",
        "createdByUserId": "U1",
        "startAt": _ms(2024, 1, 1, 10),
        "endAt": _ms(2024, 1, 1, 11),
        "status": "scheduled",
        "confirmedAt": None,
        "cancelledReason": None,
        "notes": None,
        "internalNotes": None,
        "sourceRequestId": None,
        "rrule": None,
        "recurrenceSeriesId": None,
        "recurrenceExceptionDates": [],
        "isRecurrenceException": False,
        "originalStartAt": None,
        "searchPrefixes": [],
        "createdAt": _ms(2024, 1, 1, 9),
        "updatedAt": None,
        "isDeleted": False,
    }
    values.update(overrides)
    return AppointmentInDb(**values).model_dump()


def _create(
    start_at: int,
    end_at: int,
    *,
    assigned_user_id: str = "U1",
    rrule: str | None = None,
) -> CreateAppointment:
    return CreateAppointment(
        reason="Dolor",
        clientId="C1",
        clientName="Ana Pérez",
        clientPhone="5551234",
        assignedUserId=assigned_user_id,
        assignedUserName="Staff One",
        createdByUserId="U1",
        startAt=start_at,
        endAt=end_at,
        rrule=rrule,
    )


class FakeAppointmentsDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents = list(documents or [])

    async def get_appointments_for_overlap(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        return list(self.documents)

    async def get_appointments_in_range(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str | None = None,
        status: str | None = None,
        search: str | None = None,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        return list(self.documents)

    async def get_all_appointments(self) -> list[dict[str, Any]]:
        return list(self.documents)

    async def get_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        for document in self.documents:
            if document["id"] == appointment_id:
                return document
        return None

    async def create_appointment(
        self, appointment: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.documents.append(appointment)
        return appointment

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        for index, document in enumerate(self.documents):
            if document["id"] == appointment_id:
                self.documents[index] = {**document, **appointment}
                return self.documents[index]
        return None

    async def delete_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        for index, document in enumerate(self.documents):
            if document["id"] == appointment_id:
                self.documents[index] = {**document, "isDeleted": True}
                return self.documents[index]
        return None

    async def search_appointments(
        self, query: str
    ) -> list[dict[str, Any]]:
        return list(self.documents)


@pytest.mark.asyncio
async def test_create_appointment_rejects_invalid_time_range() -> None:
    repository = AppointmentsRepository(FakeAppointmentsDataSource())

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_appointment(
            _create(_ms(2024, 1, 1, 11), _ms(2024, 1, 1, 10))
        )

    assert error.value.code == "INVALID_TIME_RANGE"


@pytest.mark.asyncio
async def test_create_appointment_rejects_invalid_rrule() -> None:
    repository = AppointmentsRepository(FakeAppointmentsDataSource())

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_appointment(
            _create(
                _ms(2024, 1, 1, 10),
                _ms(2024, 1, 1, 11),
                rrule="FREQ=BOGUS",
            )
        )

    assert error.value.code == "INVALID_RRULE"


@pytest.mark.asyncio
async def test_create_appointment_rejects_overlap_for_same_assignee() -> None:
    data_source = FakeAppointmentsDataSource([_appointment()])
    repository = AppointmentsRepository(data_source)

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_appointment(
            _create(_ms(2024, 1, 1, 10, 30), _ms(2024, 1, 1, 11, 30))
        )

    assert error.value.code == "APPOINTMENT_OVERLAP"
    assert len(data_source.documents) == 1


@pytest.mark.asyncio
async def test_create_appointment_allows_adjacent_range() -> None:
    data_source = FakeAppointmentsDataSource([_appointment()])
    repository = AppointmentsRepository(data_source)

    appointment = await repository.create_appointment(
        _create(_ms(2024, 1, 1, 11), _ms(2024, 1, 1, 12))
    )

    assert appointment.id
    assert len(data_source.documents) == 2


@pytest.mark.asyncio
async def test_create_appointment_ignores_cancelled_or_other_assignee() -> None:
    data_source = FakeAppointmentsDataSource(
        [
            _appointment(status="cancelled"),
            _appointment(id="APT-OTHER", assignedUserId="U2"),
        ]
    )
    repository = AppointmentsRepository(data_source)

    appointment = await repository.create_appointment(
        _create(_ms(2024, 1, 1, 10, 30), _ms(2024, 1, 1, 11, 30))
    )

    assert appointment.status == "scheduled"
    assert len(data_source.documents) == 3


@pytest.mark.asyncio
async def test_create_appointment_detects_overlap_with_recurring_series() -> None:
    series = _appointment(
        id="SERIES-1",
        rrule="FREQ=WEEKLY;COUNT=4",
        recurrenceSeriesId="SERIES-1",
    )
    repository = AppointmentsRepository(
        FakeAppointmentsDataSource([series])
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_appointment(
            _create(_ms(2024, 1, 8, 10, 30), _ms(2024, 1, 8, 11, 30))
        )

    assert error.value.code == "APPOINTMENT_OVERLAP"


@pytest.mark.asyncio
async def test_create_appointment_allows_slot_after_recurring_occurrence() -> None:
    series = _appointment(
        id="SERIES-1",
        rrule="FREQ=WEEKLY;COUNT=4",
        recurrenceSeriesId="SERIES-1",
    )
    repository = AppointmentsRepository(
        FakeAppointmentsDataSource([series])
    )

    appointment = await repository.create_appointment(
        _create(_ms(2024, 1, 8, 11), _ms(2024, 1, 8, 12))
    )

    assert appointment.id


@pytest.mark.asyncio
async def test_get_appointments_in_range_expands_recurrence() -> None:
    series = _appointment(
        id="SERIES-1",
        rrule="FREQ=DAILY;COUNT=5",
        recurrenceSeriesId="SERIES-1",
        recurrenceExceptionDates=[_ms(2024, 1, 2, 10)],
    )
    repository = AppointmentsRepository(
        FakeAppointmentsDataSource([series])
    )

    appointments = await repository.get_appointments_in_range(
        _ms(2024, 1, 1, 9),
        _ms(2024, 1, 4, 12),
        assigned_user_id="U1",
        expand_recurrence=True,
    )

    assert [item.startAt for item in appointments] == [
        _ms(2024, 1, 1, 10),
        _ms(2024, 1, 3, 10),
        _ms(2024, 1, 4, 10),
    ]
    for item in appointments:
        assert item.originalStartAt == _ms(2024, 1, 1, 10)
        assert item.recurrenceSeriesId == "SERIES-1"
        assert item.endAt - item.startAt == 60 * 60 * 1000


@pytest.mark.asyncio
async def test_update_appointment_validates_status_transitions() -> None:
    data_source = FakeAppointmentsDataSource([_appointment()])
    repository = AppointmentsRepository(data_source)

    confirmed = await repository.update_appointment_by_id(
        "APT-EXISTING", UpdateAppointment(status="confirmed")
    )
    assert confirmed is not None
    assert confirmed.status == "confirmed"
    assert confirmed.confirmedAt is not None

    completed = await repository.update_appointment_by_id(
        "APT-EXISTING", UpdateAppointment(status="completed")
    )
    assert completed is not None
    assert completed.status == "completed"

    with pytest.raises(BusinessRuleException) as error:
        await repository.update_appointment_by_id(
            "APT-EXISTING", UpdateAppointment(status="confirmed")
        )

    assert error.value.code == "TERMINAL_STATUS"


@pytest.mark.asyncio
async def test_update_appointment_rejects_invalid_transition() -> None:
    repository = AppointmentsRepository(
        FakeAppointmentsDataSource([_appointment()])
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.update_appointment_by_id(
            "APT-EXISTING", UpdateAppointment(status="completed")
        )

    assert error.value.code == "INVALID_STATUS_TRANSITION"


@pytest.mark.asyncio
async def test_update_appointment_stores_cancelled_reason() -> None:
    repository = AppointmentsRepository(
        FakeAppointmentsDataSource([_appointment()])
    )

    cancelled = await repository.update_appointment_by_id(
        "APT-EXISTING",
        UpdateAppointment(status="cancelled", cancelledReason="Paciente canceló"),
    )

    assert cancelled is not None
    assert cancelled.status == "cancelled"
    assert cancelled.cancelledReason == "Paciente canceló"
