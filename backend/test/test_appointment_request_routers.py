from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from onion_auth import ApiKeyPublic, TokenManager

from api.v1.appointment_requests.appointment_requests_controller import (
    appointment_requests_controller,
)
from appointment_business.core.appointment_requests.pipeline.context import (
    ApproveAppointmentRequestResult,
)
from appointment_business.repos.v1.appointment_requests import AppointmentRequestInDb
from appointment_business.repos.v1.appointments import AppointmentInDb
from appointment_business.repos.v1.clients import ClientInDb
from appointment_business.repos.v1.users import UserInDb, UsersRepository
from core.auth_factory import get_api_keys_controller, get_jwt_secret
from main import app
from middleware.depends import get_current_user, get_users_repository

TENANT = "tenant-test"
TENANT_HEADERS = {"X-Servin": TENANT, "X-Branch": "ORIGIN_BRANCH"}


def _user(
    user_id: str = "0001",
    role: str = "staff",
    access_level: int = 10,
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=access_level,
        createdAt=1_700_000_000_000,
    )


def _request() -> AppointmentRequestInDb:
    return AppointmentRequestInDb(
        id="REQ-1",
        requesterName="Ana Pérez",
        phone="5551234",
        reason="Dolor",
        status="pending",
        createdAt=1_700_000_000_000,
    )


def _appointment() -> AppointmentInDb:
    return AppointmentInDb(
        id="APT-1",
        reason="Dolor",
        clientId="C1",
        clientName="Ana Pérez",
        clientPhone="5551234",
        assignedUserId="0001",
        assignedUserName="User 0001",
        createdByUserId="0001",
        startAt=1_700_000_000_000,
        endAt=1_700_000_360_000,
        createdAt=1_700_000_000_000,
    )


def _client() -> ClientInDb:
    return ClientInDb(
        id="C1",
        fullName="Ana Pérez",
        phone="5551234",
        createdAt=1_700_000_000_000,
    )


class FakeUsersRepository:
    def __init__(self) -> None:
        self.users = {"0001": _user()}

    async def get_user_by_id(
        self, user_id: str, session: Any = None
    ) -> UserInDb | None:
        return self.users.get(user_id)


class FakeApiKeysController:
    def __init__(self) -> None:
        self.keys = {
            "appt_live_valid": ApiKeyPublic(
                id="KEY-1",
                name="Solicitudes",
                scopes=["requests:create"],
                maskedKey="appt_live_abc...1234",
                createdAt=1_700_000_000_000,
                createdBy="0001",
            )
        }

    async def verify_and_get_key(
        self, raw_key: str
    ) -> ApiKeyPublic | None:
        return self.keys.get(raw_key)


class FakeAppointmentRequestsRepository:
    def __init__(self) -> None:
        self.requests: dict[str, AppointmentRequestInDb] = {}

    async def create_appointment_request(
        self, body, session: Any = None
    ) -> AppointmentRequestInDb:
        request = AppointmentRequestInDb(
            id="REQ-1",
            createdAt=1_700_000_000_000,
            **body.model_dump(),
        )
        self.requests[request.id] = request
        return request

    async def get_appointment_request_by_id(
        self, appointment_request_id: str, session: Any = None
    ) -> AppointmentRequestInDb | None:
        return self.requests.get(appointment_request_id)

    async def mark_rejected(
        self,
        appointment_request_id: str,
        *,
        rejection_reason: str,
        resolved_by_user_id: str,
        resolved_at: int | None = None,
        session: Any = None,
    ) -> AppointmentRequestInDb:
        request = self.requests[appointment_request_id].model_copy(
            update={
                "status": "rejected",
                "rejectionReason": rejection_reason,
                "resolvedByUserId": resolved_by_user_id,
            }
        )
        self.requests[appointment_request_id] = request
        return request


class FakeNotifier:
    def __init__(self) -> None:
        self.new_requests: list[AppointmentRequestInDb] = []

    async def notify_new_request(
        self, appointment_request: AppointmentRequestInDb
    ) -> None:
        self.new_requests.append(appointment_request)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("MONGO_URL", raising=False)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> FakeAppointmentRequestsRepository:
    repository = FakeAppointmentRequestsRepository()
    monkeypatch.setattr(
        appointment_requests_controller,
        "appointment_requests_repo",
        repository,
    )
    monkeypatch.setattr(
        appointment_requests_controller, "notifier", FakeNotifier()
    )
    return repository


def _public_dependencies() -> None:
    app.dependency_overrides[get_users_repository] = FakeUsersRepository
    app.dependency_overrides[get_api_keys_controller] = FakeApiKeysController


def _session_token(user_id: str = "0001") -> str:
    return TokenManager.create_session_token(
        user_id=user_id,
        username=f"user-{user_id}",
        role="staff",
        access_level=10,
        tenant=TENANT,
        secret=get_jwt_secret(),
    )


def test_create_appointment_request_accepts_api_key(
    client: TestClient,
    fake_repository: FakeAppointmentRequestsRepository,
) -> None:
    _public_dependencies()

    response = client.post(
        "/api/v1/appointment-requests",
        json={
            "requesterName": "Ana Pérez",
            "phone": "5551234",
            "reason": "Dolor",
        },
        headers={**TENANT_HEADERS, "X-API-KEY": "appt_live_valid"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == "REQ-1"
    assert response.json()["status"] == "pending"
    assert "REQ-1" in fake_repository.requests


def test_create_appointment_request_accepts_jwt(
    client: TestClient,
    fake_repository: FakeAppointmentRequestsRepository,
) -> None:
    _public_dependencies()

    response = client.post(
        "/api/v1/appointment-requests",
        json={
            "requesterName": "Ana Pérez",
            "phone": "5551234",
            "reason": "Dolor",
        },
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {_session_token()}",
        },
    )

    assert response.status_code == 200
    assert response.json()["id"] == "REQ-1"


def test_approve_requires_admin(
    client: TestClient,
    fake_repository: FakeAppointmentRequestsRepository,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        role="staff", access_level=10
    )

    response = client.post(
        "/api/v1/appointment-requests/REQ-1/approve",
        json={
            "assignedUserId": "0001",
            "startAt": 1_700_000_000_000,
            "endAt": 1_700_000_360_000,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403


def test_reject_requires_admin(
    client: TestClient,
    fake_repository: FakeAppointmentRequestsRepository,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        role="staff", access_level=10
    )

    response = client.post(
        "/api/v1/appointment-requests/REQ-1/reject",
        json={"rejectionReason": "No hay disponibilidad"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403


def test_admin_can_approve(
    client: TestClient,
    fake_repository: FakeAppointmentRequestsRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        role="admin", access_level=100
    )

    async def fake_use_case(
        appointment_request_id: str,
        data: object,
        approved_by: UserInDb,
        *,
        notifier: object = None,
    ) -> ApproveAppointmentRequestResult:
        return ApproveAppointmentRequestResult(
            appointment=_appointment(),
            client=_client(),
            request=_request().model_copy(update={"status": "approved"}),
        )

    monkeypatch.setattr(
        appointment_requests_controller, "approve_use_case", fake_use_case
    )

    response = client.post(
        "/api/v1/appointment-requests/REQ-1/approve",
        json={
            "assignedUserId": "0001",
            "startAt": 1_700_000_000_000,
            "endAt": 1_700_000_360_000,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["appointment"]["id"] == "APT-1"
    assert body["client"]["id"] == "C1"
    assert body["request"]["status"] == "approved"


def test_admin_can_reject(
    client: TestClient,
    fake_repository: FakeAppointmentRequestsRepository,
) -> None:
    fake_repository.requests["REQ-1"] = _request()
    app.dependency_overrides[get_current_user] = lambda: _user(
        role="admin", access_level=100
    )

    response = client.post(
        "/api/v1/appointment-requests/REQ-1/reject",
        json={"rejectionReason": "No hay disponibilidad"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["rejectionReason"] == "No hay disponibilidad"


def test_users_router_requires_admin(client: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        role="staff", access_level=10
    )

    response = client.get("/api/v1/users", headers=TENANT_HEADERS)

    assert response.status_code == 403


def test_users_repository_provider_is_still_used() -> None:
    assert get_users_repository() is UsersRepository.get_instance()
