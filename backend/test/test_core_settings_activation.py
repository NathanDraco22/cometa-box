import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from api.v1.core_settings.core_settings_controller import (
    core_settings_controller,
)
from appointment_business.repos.v1.core_settings import CoreSettingInDb
from main import app

TENANT = "acme-shop"
SERVICE_ORIGIN = "Service Manager"


@pytest.fixture
def signing_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Ed25519PrivateKey:
    private_key = Ed25519PrivateKey.generate()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    public_path = tmp_path / "service_public_key.pem"
    public_path.write_bytes(public_pem)
    monkeypatch.setenv("SERVICE_PUBLIC_KEY_PATH", str(public_path))
    return private_key


def _sign(private_key: Ed25519PrivateKey, payload: dict[str, Any]) -> str:
    return jwt.encode(payload, private_key, algorithm="EdDSA")


def _id_token(
    private_key: Ed25519PrivateKey,
    *,
    sub: str = "servin-1",
    origin: str = SERVICE_ORIGIN,
    exp_offset: int | None = 300,
) -> str:
    payload: dict[str, Any] = {"sub": sub, "origin": origin}
    if exp_offset is not None:
        payload["exp"] = int(time.time()) + exp_offset
    return _sign(private_key, payload)


def _content_token(
    private_key: Ed25519PrivateKey,
    *,
    nickname: str = TENANT,
    is_active: bool = True,
    telegram_chat_id: str | None = None,
) -> str:
    payload: dict[str, Any] = {
        "name": "Acme Shop",
        "nickname": nickname,
        "ownerName": "Owner",
        "isMultiBranch": False,
        "isUsingExpirationDate": True,
        "isActive": is_active,
        "price": 100,
    }
    if telegram_chat_id is not None:
        payload["telegramChatId"] = telegram_chat_id
    return _sign(private_key, payload)


class FakeCoreSettingsRepository:
    def __init__(self) -> None:
        self.records: dict[str, CoreSettingInDb] = {}

    async def get_core_setting_by_nickname(
        self, nickname: str
    ) -> CoreSettingInDb | None:
        return self.records.get(nickname)

    async def upsert_core_setting(
        self,
        *,
        nickname: str,
        token: str,
        servin_id: str | None = None,
    ) -> CoreSettingInDb:
        existing = self.records.get(nickname)
        if existing is not None:
            updated = existing.model_copy(
                update={
                    "token": token,
                    "servinId": servin_id,
                    "updatedAt": int(time.time() * 1000),
                }
            )
            self.records[nickname] = updated
            return updated

        created = CoreSettingInDb(
            id="CORE-1",
            nickname=nickname,
            token=token,
            servinId=servin_id,
            provisionedAt=None,
            createdAt=int(time.time() * 1000),
        )
        self.records[nickname] = created
        return created

    async def update_token(
        self, nickname: str, token: str
    ) -> CoreSettingInDb | None:
        existing = self.records.get(nickname)
        if existing is None:
            return None
        updated = existing.model_copy(
            update={
                "token": token,
                "updatedAt": int(time.time() * 1000),
            }
        )
        self.records[nickname] = updated
        return updated

    async def get_all_core_settings(self) -> list[CoreSettingInDb]:
        return list(self.records.values())


class FakeAppSettingsRepository:
    def __init__(self) -> None:
        self.calls: list[str | None] = []

    async def upsert_settings(self, general_chat_id: str | None = None):
        self.calls.append(general_chat_id)


class FakeProvisioning:
    def __init__(
        self,
        repo: FakeCoreSettingsRepository,
        *,
        fail_times: int = 0,
    ) -> None:
        self.repo = repo
        self.fail_times = fail_times
        self.calls: list[tuple[str, str | None, str | None]] = []

    async def __call__(
        self,
        nickname: str,
        owner_name: str | None = None,
        telegram_chat_id: str | None = None,
    ) -> None:
        self.calls.append((nickname, owner_name, telegram_chat_id))
        if self.fail_times > 0:
            self.fail_times -= 1
            raise RuntimeError("provisioning failed")
        record = self.repo.records.get(nickname)
        if record is not None:
            self.repo.records[nickname] = record.model_copy(
                update={"provisionedAt": 1}
            )


@dataclass
class Activation:
    repo: FakeCoreSettingsRepository
    settings: FakeAppSettingsRepository
    provisioning: FakeProvisioning


@pytest.fixture
def activation(monkeypatch: pytest.MonkeyPatch) -> Activation:
    repo = FakeCoreSettingsRepository()
    settings = FakeAppSettingsRepository()
    provisioning = FakeProvisioning(repo)

    monkeypatch.setattr(core_settings_controller, "core_settings_repo", repo)
    monkeypatch.setattr(
        core_settings_controller, "app_settings_repo", settings
    )
    monkeypatch.setattr(
        core_settings_controller, "provisioning", provisioning
    )
    return Activation(repo=repo, settings=settings, provisioning=provisioning)


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _activation_headers(id_token: str) -> dict[str, str]:
    return {"Authorization": id_token, "X-Servin": TENANT}


def test_activation_creates_core_setting_and_provisions(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json={
            "nickname": TENANT,
            "token": _content_token(signing_key),
        },
    )

    assert response.status_code == 200
    assert response.json()["nickname"] == TENANT
    assert activation.repo.records[TENANT].servinId == "servin-1"
    assert activation.provisioning.calls == [(TENANT, "Owner", None)]


def test_activation_accepts_bearer_prefix(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers={
            "Authorization": f"Bearer {_id_token(signing_key)}",
            "X-Servin": TENANT,
        },
        json={
            "nickname": TENANT,
            "token": _content_token(signing_key),
        },
    )

    assert response.status_code == 200


def test_repeated_activation_is_upsert_and_does_not_reprovision(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    body = {"nickname": TENANT, "token": _content_token(signing_key)}

    first = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json=body,
    )
    second = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json=body,
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert len(activation.repo.records) == 1
    assert len(activation.provisioning.calls) == 1


def test_activation_accepts_inactive_license(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json={
            "nickname": TENANT,
            "token": _content_token(signing_key, is_active=False),
        },
    )

    assert response.status_code == 200
    assert response.json()["isActive"] is False
    assert TENANT in activation.repo.records


@pytest.mark.parametrize(
    "build_id_token",
    [
        lambda key: _id_token(
            Ed25519PrivateKey.generate()
        ),  # signed by another key
        lambda key: _id_token(key, origin="Another Manager"),
        lambda key: _id_token(key, exp_offset=None),
        lambda key: _id_token(key, sub=""),
    ],
)
def test_activation_rejects_invalid_id_token(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
    build_id_token,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(build_id_token(signing_key)),
        json={
            "nickname": TENANT,
            "token": _content_token(signing_key),
        },
    )

    assert response.status_code == 401
    assert response.json()["code"] == "ACTIVATION_ID_TOKEN_INVALID"


def test_activation_rejects_content_token_for_other_tenant(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json={
            "nickname": TENANT,
            "token": _content_token(signing_key, nickname="other-tenant"),
        },
    )

    assert response.status_code == 400
    assert response.json()["code"] == "ACTIVATION_TENANT_MISMATCH"


def test_activation_requires_body_nickname_to_match_header(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json={
            "nickname": "other-tenant",
            "token": _content_token(signing_key),
        },
    )

    assert response.status_code == 400
    assert response.json()["code"] == "ACTIVATION_TENANT_MISMATCH"


def test_activation_requires_tenant_header(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.post(
        "/api/v1/core-settings",
        headers={"Authorization": _id_token(signing_key)},
        json={
            "nickname": TENANT,
            "token": _content_token(signing_key),
        },
    )

    assert response.status_code == 400
    assert response.json()["code"] == "TENANT_REQUIRED"


def test_provisioning_failure_returns_500_and_retry_succeeds(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    activation.provisioning.fail_times = 1
    body = {"nickname": TENANT, "token": _content_token(signing_key)}

    failed = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json=body,
    )

    assert failed.status_code == 500
    assert failed.json()["code"] == "CORE_SETTING_PROVISION_FAILED"
    assert activation.repo.records[TENANT].provisionedAt is None

    retried = client.post(
        "/api/v1/core-settings",
        headers=_activation_headers(_id_token(signing_key)),
        json=body,
    )

    assert retried.status_code == 200
    assert len(activation.provisioning.calls) == 2
    assert activation.repo.records[TENANT].provisionedAt == 1


def test_patch_requires_existing_core_setting(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    response = client.patch(
        f"/api/v1/core-settings/{TENANT}",
        headers=_activation_headers(_id_token(signing_key)),
        json={"token": _content_token(signing_key)},
    )

    assert response.status_code == 404
    assert response.json()["code"] == "CORE_SETTING_NOT_FOUND"


def test_patch_updates_token_and_retries_pending_provisioning(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    activation.repo.records[TENANT] = CoreSettingInDb(
        id="CORE-1",
        nickname=TENANT,
        token="old-token",
        provisionedAt=None,
        createdAt=1,
    )
    new_token = _content_token(signing_key)

    response = client.patch(
        f"/api/v1/core-settings/{TENANT}",
        headers=_activation_headers(_id_token(signing_key)),
        json={"token": new_token},
    )

    assert response.status_code == 200
    assert activation.repo.records[TENANT].token == new_token
    assert activation.provisioning.calls == [(TENANT, "Owner", None)]
    assert activation.repo.records[TENANT].provisionedAt == 1


def test_patch_updates_token_and_syncs_telegram(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    activation: Activation,
) -> None:
    activation.repo.records[TENANT] = CoreSettingInDb(
        id="CORE-1",
        nickname=TENANT,
        token="old-token",
        provisionedAt=1,
        createdAt=1,
    )
    new_token = _content_token(signing_key, telegram_chat_id="chat-42")

    response = client.patch(
        f"/api/v1/core-settings/{TENANT}",
        headers=_activation_headers(_id_token(signing_key)),
        json={"token": new_token},
    )

    assert response.status_code == 200
    assert activation.provisioning.calls == []
    assert activation.settings.calls == ["chat-42"]


def test_servin_status_reads_core_settings(
    client: TestClient,
    signing_key: Ed25519PrivateKey,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.auth_factory import get_auth_controller

    repo = FakeCoreSettingsRepository()
    repo.records[TENANT] = CoreSettingInDb(
        id="CORE-1",
        nickname=TENANT,
        token=_content_token(signing_key, is_active=False),
        servinId="servin-1",
        provisionedAt=1,
        createdAt=1,
    )
    controller = get_auth_controller()
    monkeypatch.setattr(controller, "core_settings_repo", repo)

    response = client.get(
        "/api/v1/auths/servin-status", headers={"X-Servin": TENANT}
    )

    assert response.status_code == 200
    assert response.json() == {
        "nickname": TENANT,
        "isActive": False,
        "isMultiBranch": False,
        "isUsingExpirationDate": True,
    }
