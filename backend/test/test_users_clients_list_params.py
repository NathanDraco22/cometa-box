from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.clients.clients_controller import clients_controller
from api.v1.users.users_controller import users_controller
from appointment_business.repos.v1.clients import ClientInDb, ClientsRepository
from appointment_business.repos.v1.users import UserInDb, UsersRepository
from main import app
from middleware.depends import get_current_user

TENANT_HEADERS = {"X-Servin": "tenant-test", "X-Branch": "ORIGIN_BRANCH"}


def _user(user_id: str, full_name: str, role: str = "staff") -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=full_name,
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=100 if role == "admin" else 10,
        createdAt=1_700_000_000_000,
    )


def _client(client_id: str, full_name: str) -> ClientInDb:
    return ClientInDb(
        id=client_id,
        fullName=full_name,
        phone=f"555-{client_id}",
        createdAt=1_700_000_000_000,
    )


class RecordingUsersRepository:
    def __init__(self, users: list[UserInDb]) -> None:
        self.users = users
        self.calls: list[dict[str, Any]] = []

    async def get_users(
        self,
        search: str | None = None,
        default_branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[UserInDb]:
        self.calls.append(
            {"search": search, "limit": limit, "offset": offset}
        )
        return self.users


class RecordingClientsRepository:
    def __init__(self, clients: list[ClientInDb]) -> None:
        self.clients = clients
        self.calls: list[dict[str, Any]] = []

    async def get_clients(
        self,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[ClientInDb]:
        self.calls.append(
            {"search": search, "limit": limit, "offset": offset}
        )
        return self.clients


class FakeUsersDataSource:
    def __init__(self, users: list[dict[str, Any]]) -> None:
        self.users = users
        self.search_queries: list[str] = []
        self.get_all_calls = 0

    async def get_all_users(self) -> list[dict[str, Any]]:
        self.get_all_calls += 1
        return list(self.users)

    async def search_users(self, query: str) -> list[dict[str, Any]]:
        self.search_queries.append(query)
        needle = query.lower()
        return [
            user
            for user in self.users
            if needle in user["fullName"].lower()
        ]


class FakeClientsDataSource:
    def __init__(self, clients: list[dict[str, Any]]) -> None:
        self.clients = clients
        self.search_queries: list[str] = []
        self.get_all_calls = 0

    async def get_all_clients(self) -> list[dict[str, Any]]:
        self.get_all_calls += 1
        return list(self.clients)

    async def search_clients(self, query: str) -> list[dict[str, Any]]:
        self.search_queries.append(query)
        needle = query.lower()
        return [
            client
            for client in self.clients
            if needle in client["fullName"].lower()
        ]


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


def test_get_users_passes_search_limit_and_offset(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = RecordingUsersRepository(
        [_user("0001", "Ana Pérez"), _user("0002", "Ana Gómez")]
    )
    monkeypatch.setattr(users_controller, "users_repo", repository)
    app.dependency_overrides[get_current_user] = lambda: _user(
        "9999", "Admin", role="admin"
    )

    response = client.get(
        "/api/v1/users",
        params={"search": "ana", "limit": 2, "offset": 3},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert repository.calls == [
        {"search": "ana", "limit": 2, "offset": 3}
    ]
    body = response.json()
    assert body["count"] == 2
    assert len(body["data"]) == 2
    assert "items" not in body


def test_get_clients_passes_search_limit_and_offset(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = RecordingClientsRepository(
        [_client("0001", "Ana Pérez"), _client("0002", "Ana Gómez")]
    )
    monkeypatch.setattr(clients_controller, "clients_repo", repository)
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Staff"
    )

    response = client.get(
        "/api/v1/clients",
        params={"search": "ana", "limit": 1, "offset": 2},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert repository.calls == [
        {"search": "ana", "limit": 1, "offset": 2}
    ]
    body = response.json()
    assert body["count"] == 2
    assert len(body["data"]) == 2


@pytest.mark.asyncio
async def test_users_repository_paginates_search_results() -> None:
    data_source = FakeUsersDataSource(
        [
            _user("0001", "Ana Pérez").model_dump() | {"password": "hashed"},
            _user("0002", "Bea Gómez").model_dump() | {"password": "hashed"},
            _user("0003", "Ana Ruiz").model_dump() | {"password": "hashed"},
        ]
    )
    repository = UsersRepository(data_source)  # type: ignore[arg-type]

    users = await repository.get_users(
        search="ana", limit=1, offset=1
    )

    assert data_source.search_queries == ["ana"]
    assert [user.id for user in users] == ["0003"]

    all_users = await repository.get_users(limit=2)
    assert data_source.get_all_calls == 1
    assert [user.id for user in all_users] == ["0001", "0002"]


@pytest.mark.asyncio
async def test_clients_repository_paginates_search_results() -> None:
    data_source = FakeClientsDataSource(
        [
            _client("0001", "Ana Pérez").model_dump(),
            _client("0002", "Bea Gómez").model_dump(),
            _client("0003", "Ana Ruiz").model_dump(),
        ]
    )
    repository = ClientsRepository(data_source)  # type: ignore[arg-type]

    clients = await repository.get_clients(
        search="ana", limit=1, offset=1
    )

    assert data_source.search_queries == ["ana"]
    assert [client.id for client in clients] == ["0003"]

    all_clients = await repository.get_clients(limit=2)
    assert data_source.get_all_calls == 1
    assert [client.id for client in all_clients] == ["0001", "0002"]
