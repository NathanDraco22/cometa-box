from contextlib import asynccontextmanager
from typing import Any, Self

import pytest

from appointment_business.core.appointment_requests import approve_appointment_request
from appointment_business.core.appointment_requests.pipeline.build_pipeline import (
    build_approve_appointment_request_pipeline,
)
from appointment_business.core.appointment_requests.pipeline.context import (
    ApproveAppointmentRequestData,
)
from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.repos.v1.appointment_requests import (
    AppointmentRequestInDb,
    CreateAppointmentRequest,
    UpdateAppointmentRequest,
)
from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    CreateAppointment,
    UpdateAppointment,
)
from appointment_business.repos.v1.clients import ClientInDb
from appointment_business.repos.v1.users import (
    CreateUser,
    UpdateUser,
    UserInDb,
    UsersRepository,
)
from appointment_business.services.mongo_collections.v1 import (
    AppointmentRequestsCollection,
    AppointmentsCollection,
)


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


class FakeCursor:
    def __init__(self, docs: list[dict[str, Any]] | None = None) -> None:
        self.docs = docs or []

    def skip(self, _offset: int) -> Self:
        return self

    def limit(self, _limit: int) -> Self:
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        return list(self.docs)

    async def close(self) -> None:
        return None


class FakeMotorCollection:
    def __init__(self) -> None:
        self.last_find_query: dict[str, Any] | None = None
        self.last_aggregate_pipeline: list[dict[str, Any]] | None = None
        self.created_indexes: list[tuple[Any, str | None]] = []

    def find(
        self, query: dict[str, Any], session: Any = None
    ) -> FakeCursor:
        self.last_find_query = query
        return FakeCursor([])

    async def aggregate(
        self, pipeline: list[dict[str, Any]], session: Any = None
    ) -> FakeCursor:
        self.last_aggregate_pipeline = pipeline
        return FakeCursor([])

    async def create_index(self, keys: Any, **kwargs: Any) -> str:
        name = kwargs.get("name")
        self.created_indexes.append((keys, name))
        return name or "idx"


def test_models_default_and_legacy_branch_fields() -> None:
    create_apt = CreateAppointment(
        reason="Consulta",
        clientId="C1",
        clientName="Ana",
        clientPhone="5551234",
        assignedUserId="U1",
        assignedUserName="Staff",
        createdByUserId="U1",
        startAt=1_700_000_000_000,
        endAt=1_700_000_360_000,
    )
    assert create_apt.branchId == ORIGIN_BRANCH_ID
    assert UpdateAppointment().branchId is None
    assert UpdateAppointment(branchId="BR-0001").branchId == "BR-0001"

    legacy_apt = AppointmentInDb.model_validate(
        {
            "id": "APT-1",
            "reason": "Consulta",
            "clientId": "C1",
            "clientName": "Ana",
            "clientPhone": "5551234",
            "assignedUserId": "U1",
            "assignedUserName": "Staff",
            "createdByUserId": "U1",
            "startAt": 1_700_000_000_000,
            "endAt": 1_700_000_360_000,
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_apt.branchId == ORIGIN_BRANCH_ID

    create_req = CreateAppointmentRequest(
        requesterName="Ana",
        phone="5551234",
        reason="Consulta",
    )
    assert create_req.branchId == ORIGIN_BRANCH_ID
    assert UpdateAppointmentRequest().branchId is None
    assert UpdateAppointmentRequest(branchId="BR-0002").branchId == "BR-0002"

    legacy_req = AppointmentRequestInDb.model_validate(
        {
            "id": "REQ-1",
            "requesterName": "Ana",
            "phone": "5551234",
            "reason": "Consulta",
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_req.branchId == ORIGIN_BRANCH_ID

    create_user = CreateUser(
        username="staff1",
        fullName="Staff One",
        password="secret",
    )
    assert create_user.defaultBranchId == ORIGIN_BRANCH_ID
    assert UpdateUser().defaultBranchId is None
    assert UpdateUser(defaultBranchId="BR-0003").defaultBranchId == "BR-0003"

    legacy_user = UserInDb.model_validate(
        {
            "id": "0001",
            "username": "staff1",
            "fullName": "Staff One",
            "password": "hashed",
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_user.defaultBranchId == ORIGIN_BRANCH_ID


@pytest.mark.asyncio
async def test_users_repository_filters_by_default_branch_id() -> None:
    class FakeUsersDataSource:
        def __init__(self) -> None:
            self.docs = [
                {
                    "id": "0001",
                    "username": "legacy",
                    "fullName": "Legacy User",
                    "password": "h",
                    "createdAt": 1,
                },
                {
                    "id": "0002",
                    "username": "branch2",
                    "fullName": "Branch Two User",
                    "password": "h",
                    "defaultBranchId": "BR-0002",
                    "createdAt": 2,
                },
            ]

        async def get_all_users(self) -> list[dict[str, Any]]:
            return list(self.docs)

        async def search_users(self, query: str) -> list[dict[str, Any]]:
            return list(self.docs)

    repo = UsersRepository(FakeUsersDataSource())  # type: ignore[arg-type]

    origin_users = await repo.get_users(default_branch_id=ORIGIN_BRANCH_ID)
    assert [u.id for u in origin_users] == ["0001"]

    br2_users = await repo.get_users(default_branch_id="BR-0002")
    assert [u.id for u in br2_users] == ["0002"]


@pytest.mark.asyncio
async def test_approve_request_propagates_branch_id() -> None:
    created_payloads: list[CreateAppointment] = []

    class FakeReqRepo:
        def __init__(self, branch_id: str) -> None:
            self.request = AppointmentRequestInDb(
                id="REQ-1",
                branchId=branch_id,
                requesterName="Ana",
                phone="5551234",
                reason="Dolor",
                status="pending",
                createdAt=1_700_000_000_000,
            )

        async def get_appointment_request_by_id(
            self, appointment_request_id: str, session: Any = None
        ) -> AppointmentRequestInDb:
            return self.request

        async def mark_approved(
            self,
            appointment_request_id: str,
            *,
            resolved_appointment_id: str,
            resolved_client_id: str,
            resolved_by_user_id: str,
            session: Any = None,
        ) -> AppointmentRequestInDb:
            return self.request.model_copy(
                update={
                    "status": "approved",
                    "resolvedAppointmentId": resolved_appointment_id,
                    "resolvedClientId": resolved_client_id,
                    "resolvedByUserId": resolved_by_user_id,
                }
            )

    class FakeUsersRepo:
        async def get_user_by_id(
            self, user_id: str, session: Any = None
        ) -> UserInDb:
            return UserInDb(
                id=user_id,
                username="u1",
                fullName="User 1",
                password="h",
                canReceiveAppointments=True,
                createdAt=1_700_000_000_000,
            )

    class FakeClientsRepo:
        async def get_client_by_id(
            self, client_id: str, session: Any = None
        ) -> ClientInDb | None:
            return ClientInDb(
                id=client_id,
                fullName="Ana",
                phone="5551234",
                createdAt=1_700_000_000_000,
            )

        async def get_client_by_phone(
            self, phone: str, session: Any = None
        ) -> ClientInDb | None:
            return ClientInDb(
                id="C1",
                fullName="Ana",
                phone=phone,
                createdAt=1_700_000_000_000,
            )

    class FakeAppointmentsRepo:
        async def assert_slot_available(self, **_kwargs: Any) -> None:
            return None

        async def create_appointment(
            self, create_appointment: CreateAppointment, session: Any = None
        ) -> AppointmentInDb:
            created_payloads.append(create_appointment)
            return AppointmentInDb(
                id="APT-1",
                createdAt=1_700_000_000_000,
                **create_appointment.model_dump(),
            )

    admin = UserInDb(
        id="ADMIN-1",
        username="admin",
        fullName="Admin",
        password="h",
        role="admin",
        accessLevel=100,
        createdAt=1_700_000_000_000,
    )

    pipeline = build_approve_appointment_request_pipeline(
        appointment_requests_repo=FakeReqRepo("BR-0005"),
        users_repo=FakeUsersRepo(),
        clients_repo=FakeClientsRepo(),
        appointments_repo=FakeAppointmentsRepo(),
    )
    result = await approve_appointment_request(
        "REQ-1",
        ApproveAppointmentRequestData(
            assigned_user_id="U1",
            start_at=1_700_000_000_000,
            end_at=1_700_000_360_000,
        ),
        admin,
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )
    assert result.appointment.branchId == "BR-0005"
    assert created_payloads[-1].branchId == "BR-0005"

    pipeline_override = build_approve_appointment_request_pipeline(
        appointment_requests_repo=FakeReqRepo("BR-0005"),
        users_repo=FakeUsersRepo(),
        clients_repo=FakeClientsRepo(),
        appointments_repo=FakeAppointmentsRepo(),
    )
    result_override = await approve_appointment_request(
        "REQ-1",
        ApproveAppointmentRequestData(
            assigned_user_id="U1",
            start_at=1_700_000_000_000,
            end_at=1_700_000_360_000,
            branch_id="BR-0009",
        ),
        admin,
        pipeline=pipeline_override,
        session_factory=fake_session_factory,
    )
    assert result_override.appointment.branchId == "BR-0009"


@pytest.mark.asyncio
async def test_collections_legacy_origin_branch_filter_and_indexes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_apts = FakeMotorCollection()
    apts_col = AppointmentsCollection()
    monkeypatch.setattr(
        AppointmentsCollection, "_collection", property(lambda _self: fake_apts)
    )

    await apts_col.create_indexes()
    apt_index_names = [name for _, name in fake_apts.created_indexes]
    assert "ix_appointments_branch_start" in apt_index_names
    assert "ix_appointments_branch_assignee_start" in apt_index_names

    await apts_col.fetch_appointments_in_range(
        100, 200, branch_id=ORIGIN_BRANCH_ID
    )
    assert fake_apts.last_find_query is not None
    assert "$and" in fake_apts.last_find_query
    assert {
        "$or": [
            {"branchId": ORIGIN_BRANCH_ID},
            {"branchId": {"$exists": False}},
        ]
    } in fake_apts.last_find_query["$and"]

    await apts_col.fetch_appointments_in_range(100, 200, branch_id="BR-0001")
    assert fake_apts.last_find_query is not None
    assert fake_apts.last_find_query["branchId"] == "BR-0001"
    assert "$or" in fake_apts.last_find_query

    fake_reqs = FakeMotorCollection()
    reqs_col = AppointmentRequestsCollection()
    monkeypatch.setattr(
        AppointmentRequestsCollection,
        "_collection",
        property(lambda _self: fake_reqs),
    )

    await reqs_col.create_indexes()
    req_index_names = [name for _, name in fake_reqs.created_indexes]
    assert "ix_appointment_requests_branch_status_created" in req_index_names

    await reqs_col.fetch_appointment_requests(branch_id=ORIGIN_BRANCH_ID)
    assert fake_reqs.last_find_query is not None
    assert fake_reqs.last_find_query["$or"] == [
        {"branchId": ORIGIN_BRANCH_ID},
        {"branchId": {"$exists": False}},
    ]

    await reqs_col.fetch_appointment_requests(branch_id="BR-0002")
    assert fake_reqs.last_find_query is not None
    assert fake_reqs.last_find_query["branchId"] == "BR-0002"
