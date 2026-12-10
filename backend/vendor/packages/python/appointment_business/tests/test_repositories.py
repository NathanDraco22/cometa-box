from typing import Any

import pytest
from onion_auth import SysPasswordHasher

from appointment_business.repos.v1.clients.clients_repository import ClientsRepository
from appointment_business.repos.v1.clients.models.client_model import (
    CreateClient,
    UpdateClient,
)
from appointment_business.repos.v1.users.models.user_model import CreateUser, UpdateUser
from appointment_business.repos.v1.users.users_repository import UsersRepository


class FakeClientsDataSource:
    def __init__(self) -> None:
        self.stored: dict[str, Any] | None = None

    async def create_client(self, client: dict[str, Any]) -> dict[str, Any]:
        self.stored = client
        return client

    async def get_client_by_id(self, client_id: str) -> dict[str, Any] | None:
        return self.stored

    async def update_client_by_id(
        self, client_id: str, client: dict[str, Any]
    ) -> dict[str, Any] | None:
        if self.stored is None:
            return None
        self.stored = {**self.stored, **client}
        return self.stored


class FakeUsersDataSource:
    def __init__(self) -> None:
        self.stored: dict[str, Any] | None = None

    async def create_user(self, user: dict[str, Any]) -> dict[str, Any]:
        self.stored = user
        return user

    async def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        return self.stored

    async def update_user_by_id(
        self, user_id: str, user: dict[str, Any]
    ) -> dict[str, Any] | None:
        if self.stored is None:
            return None
        self.stored = {**self.stored, **user}
        return self.stored


class FakeCounterManager:
    async def next_user_id(self) -> str:
        return "0001"


@pytest.mark.asyncio
async def test_create_client_sets_id_audit_and_search_prefixes() -> None:
    data_source = FakeClientsDataSource()
    repository = ClientsRepository(data_source)

    client = await repository.create_client(
        CreateClient(fullName="Ana Pérez", phone="5551234")
    )

    assert client.id
    assert client.createdAt > 0
    assert client.updatedAt is None
    assert client.isDeleted is False
    assert "ana" in client.searchPrefixes
    assert "pérez" in client.searchPrefixes
    assert data_source.stored is not None
    assert data_source.stored["id"] == client.id
    assert data_source.stored["isDeleted"] is False


@pytest.mark.asyncio
async def test_update_client_injects_updated_at_and_refreshes_prefixes() -> None:
    repository = ClientsRepository(FakeClientsDataSource())
    client = await repository.create_client(
        CreateClient(fullName="Ana Pérez", phone="5551234")
    )

    updated = await repository.update_client_by_id(
        client.id, UpdateClient(fullName="Bea Gómez")
    )

    assert updated is not None
    assert updated.updatedAt is not None
    assert updated.createdAt == client.createdAt
    assert "bea" in updated.searchPrefixes
    assert "ana" not in updated.searchPrefixes


@pytest.mark.asyncio
async def test_create_user_uses_counter_id_and_hashes_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data_source = FakeUsersDataSource()
    repository = UsersRepository(data_source)
    monkeypatch.setattr(
        repository, "_counter_manager", lambda: FakeCounterManager()
    )

    user = await repository.create_user(
        CreateUser(
            username="admin",
            fullName="Admin User",
            password="plain-password",
            role="admin",
            accessLevel=100,
        )
    )

    assert user.id == "0001"
    assert "password" not in user.model_dump()
    assert data_source.stored is not None
    stored_password = data_source.stored["password"]
    assert stored_password != "plain-password"
    assert SysPasswordHasher.verify_password(
        "plain-password", stored_password
    )
    assert user.password == stored_password
    assert data_source.stored["createdAt"] == user.createdAt
    assert data_source.stored["isDeleted"] is False


@pytest.mark.asyncio
async def test_update_user_hashes_new_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data_source = FakeUsersDataSource()
    repository = UsersRepository(data_source)
    monkeypatch.setattr(
        repository, "_counter_manager", lambda: FakeCounterManager()
    )

    user = await repository.create_user(
        CreateUser(
            username="staff",
            fullName="Staff User",
            password="first-password",
        )
    )

    updated = await repository.update_user_by_id(
        user.id, UpdateUser(password="second-password")
    )

    assert updated is not None
    assert data_source.stored is not None
    stored_password = data_source.stored["password"]
    assert stored_password != "second-password"
    assert SysPasswordHasher.verify_password(
        "second-password", stored_password
    )
    assert not SysPasswordHasher.verify_password(
        "first-password", stored_password
    )
