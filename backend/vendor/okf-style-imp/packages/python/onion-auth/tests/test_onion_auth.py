import asyncio
from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI
from fastapi.testclient import TestClient
import jwt
from pydantic import BaseModel

from onion_auth import (
    AuthController,
    CounterManager,
    SysPasswordHasher,
    TokenManager,
    create_auth_router,
)


@dataclass
class FakeCounter:
    name: str
    value: int


class InMemoryCountersRepository:
    def __init__(self) -> None:
        self._counters: dict[str, int] = {}

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> FakeCounter:
        next_val = self._counters.get(counter_name, 0) + 1
        self._counters[counter_name] = next_val
        return FakeCounter(name=counter_name, value=next_val)


class FakeUser(BaseModel):
    id: str
    username: str
    password: str
    name: str
    email: str | None = None
    phone: str | None = None
    role: str = "admin"
    accessLevel: int = 3
    isActive: bool = True
    isDeleted: bool = False


class InMemoryUsersRepository:
    def __init__(self, users: list[FakeUser]) -> None:
        self._users = users

    async def get_user_by_username(self, username: str) -> FakeUser | None:
        return next((u for u in self._users if u.username == username), None)

    async def get_user_by_email(self, email: str) -> FakeUser | None:
        return next((u for u in self._users if u.email == email), None)

    async def get_user_by_phone(self, phone: str) -> FakeUser | None:
        return next((u for u in self._users if u.phone == phone), None)

    async def get_user_by_id(self, user_id: str) -> FakeUser | None:
        return next((u for u in self._users if u.id == user_id), None)


@dataclass
class FakeCoreSetting:
    token: str


class InMemoryCoreSettingsRepository:
    def __init__(self, settings: list[FakeCoreSetting]) -> None:
        self._settings = settings

    async def get_all_core_settings(self) -> list[FakeCoreSetting]:
        return self._settings


def _generate_eddsa_keypair(tmp_path: Path) -> tuple[bytes, Path]:
    private_key = Ed25519PrivateKey.generate()
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    pub_path = tmp_path / "service_public_key.pem"
    pub_path.write_bytes(public_pem)
    return private_pem, pub_path


def test_counter_manager_generates_sequential_user_ids() -> None:
    async def _run() -> None:
        repo = InMemoryCountersRepository()
        manager = CounterManager(repo)

        assert await manager.next_user_id() == "0001"
        assert await manager.next_user_id() == "0002"
        assert await manager.next_user_id() == "0003"
        assert (
            await manager.next_user_id(tenant_id="acme", prefix="USR-")
            == "USR-0001"
        )

    asyncio.run(_run())


def test_password_hasher_roundtrip() -> None:
    hashed = SysPasswordHasher.hash_password("secret123")
    assert hashed != "secret123"
    assert SysPasswordHasher.verify_password("secret123", hashed) is True
    assert SysPasswordHasher.verify_password("wrong", hashed) is False
    assert SysPasswordHasher.verify_password("secret123", "not-a-hash") is False


def test_token_manager_session_refresh_and_expiration() -> None:
    secret = "test_jwt_secret_key_with_32_bytes_min!!"
    token = TokenManager.create_session_token(
        user_id="0001",
        username="jdoe",
        role="admin",
        access_level=1,
        tenant="acme",
        secret=secret,
    )
    payload = TokenManager.decode_token(token, secret=secret)
    assert payload is not None
    assert payload["userId"] == "0001"
    assert payload["type"] == "session"
    assert payload["tenant"] == "acme"
    assert TokenManager.verify_token_expiration(token, secret=secret) is True

    expired = TokenManager.encode_token(
        {"exp": int(time.time()) - 10, "userId": "0001"},
        secret=secret,
    )
    assert TokenManager.verify_token_expiration(expired, secret=secret) is False


def test_auth_endpoints_with_counter_manager_ids(tmp_path: Path) -> None:
    secret = "test_jwt_secret_key_with_32_bytes_min!!"
    private_pem, pub_path = _generate_eddsa_keypair(tmp_path)
    servin_token = jwt.encode(
        {
            "name": "Acme Clinic",
            "nickname": "acme",
            "ownerName": "Jane Doe",
            "isMultiBranch": True,
            "isActive": True,
            "isUsingExpirationDate": False,
            "price": 100,
        },
        private_pem,
        algorithm="EdDSA",
    )

    hashed_pw = SysPasswordHasher.hash_password("pass1234")
    users = [
        FakeUser(
            id="0001",
            username="alice",
            email="alice@example.com",
            phone="5550001",
            password=hashed_pw,
            name="Alice",
        ),
        FakeUser(
            id="0002",
            username="bob",
            password=hashed_pw,
            name="Bob",
            isActive=False,
        ),
        FakeUser(
            id="0003",
            username="charlie",
            password=hashed_pw,
            name="Charlie",
            isDeleted=True,
        ),
    ]
    current_tenant = {"value": "acme"}

    controller = AuthController(
        users_repo=InMemoryUsersRepository(users),
        core_settings_repo=InMemoryCoreSettingsRepository(
            [FakeCoreSetting(token=servin_token)]
        ),
        counter_manager=CounterManager(InMemoryCountersRepository()),
        tenant_resolver=lambda: current_tenant["value"],
        jwt_secret=secret,
        service_public_key_path=pub_path,
    )

    app = FastAPI()
    app.include_router(create_auth_router(controller))
    client = TestClient(app)

    # Login por id secuencial -> userId "0001"
    id_res = client.post(
        "/login",
        json={"id": "0001", "password": "pass1234"},
    )
    assert id_res.status_code == 200
    assert id_res.json()["user"]["id"] == "0001"

    # Login por email -> userId "0001", sin password en respuesta
    res = client.post(
        "/login",
        json={"email": "alice@example.com", "password": "pass1234"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["id"] == "0001"
    assert "password" not in data["user"]
    decoded_session = TokenManager.decode_token(data["token"], secret=secret)
    assert decoded_session is not None
    assert decoded_session["userId"] == "0001"

    # Refresh token válido
    ref_res = client.post(
        "/refresh-token",
        json={"refreshToken": data["refreshToken"]},
    )
    assert ref_res.status_code == 200
    assert ref_res.json()["token"]

    # Refresh token rechazado si el tenant cambia
    current_tenant["value"] = "other_tenant"
    bad_tenant_res = client.post(
        "/refresh-token",
        json={"refreshToken": data["refreshToken"]},
    )
    assert bad_tenant_res.status_code == 401
    current_tenant["value"] = "acme"

    # Check user rechazado si el token pertenece a otro tenant
    foreign_token = TokenManager.create_session_token(
        user_id="0001",
        username="alice",
        role="admin",
        tenant="other_tenant",
        secret=secret,
    )
    bad_check = client.post("/check-user", json={"token": foreign_token})
    assert bad_check.status_code == 401

    # Check user active / unactive / deleted
    assert (
        client.post("/check-user", json={"token": data["token"]}).json()["status"]
        == "active"
    )
    bob_token = TokenManager.create_session_token(
        user_id="0002", username="bob", role="admin", secret=secret
    )
    assert (
        client.post("/check-user", json={"token": bob_token}).json()["status"]
        == "unactive"
    )
    charlie_token = TokenManager.create_session_token(
        user_id="0003", username="charlie", role="admin", secret=secret
    )
    assert (
        client.post("/check-user", json={"token": charlie_token}).json()["status"]
        == "deleted"
    )

    # Servin status con EdDSA
    servin_res = client.get("/servin-status")
    assert servin_res.status_code == 200
    assert servin_res.json() == {
        "nickname": "acme",
        "isActive": True,
        "isMultiBranch": True,
        "isUsingExpirationDate": False,
    }
