from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient
from onion_auth import ApiKeyPublic, TokenManager

from appointment_business.repos.v1.users import UserInDb, UsersRepository
from core.auth_factory import get_api_keys_controller, get_jwt_secret
from middleware.depends import (
    get_current_user,
    get_users_repository,
    require_admin_user,
    require_public_request_access,
    require_tenant,
)

TENANT = "tenant-test"
TENANT_HEADERS = {"X-Servin": TENANT}


class FakeUsersRepository:
    def __init__(self, users: dict[str, UserInDb] | None = None) -> None:
        self.users = users or {}

    async def get_user_by_id(self, user_id: str) -> UserInDb | None:
        return self.users.get(user_id)


class FakeApiKeysController:
    def __init__(self) -> None:
        self.keys: dict[str, ApiKeyPublic] = {}

    async def verify_and_get_key(
        self, raw_key: str
    ) -> ApiKeyPublic | None:
        return self.keys.get(raw_key)


def _user(
    user_id: str = "0001",
    role: str = "staff",
    access_level: int = 10,
    is_active: bool = True,
    is_deleted: bool = False,
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed-password",
        role=role,  # type: ignore[arg-type]
        accessLevel=access_level,
        isActive=is_active,
        createdAt=1_700_000_000_000,
        isDeleted=is_deleted,
    )


def _session_token(
    user_id: str = "0001", tenant: str | None = TENANT
) -> str:
    return TokenManager.create_session_token(
        user_id=user_id,
        username=f"user-{user_id}",
        role="staff",
        access_level=10,
        tenant=tenant,
        secret=get_jwt_secret(),
    )


@pytest.fixture
def auth_client() -> Iterator[
    tuple[TestClient, FakeUsersRepository, FakeApiKeysController]
]:
    test_app = FastAPI()
    repo = FakeUsersRepository({"0001": _user()})
    keys = FakeApiKeysController()

    test_app.dependency_overrides[get_users_repository] = lambda: repo
    test_app.dependency_overrides[get_api_keys_controller] = lambda: keys

    @test_app.get("/me", dependencies=[Depends(require_tenant)])
    async def me(
        request: Request,
        user: UserInDb = Depends(get_current_user),  # noqa: B008
    ) -> dict[str, Any]:
        return {
            "id": user.id,
            "auth_type": request.state.auth_type,
            "state_user_id": request.state.user_id,
        }

    @test_app.get("/admin", dependencies=[Depends(require_tenant)])
    async def admin(
        user: UserInDb = Depends(require_admin_user),  # noqa: B008
    ) -> dict[str, str]:
        return {"id": user.id}

    @test_app.get("/public", dependencies=[Depends(require_tenant)])
    async def public(
        request: Request,
        _principal: object = Depends(
            require_public_request_access
        ),
    ) -> dict[str, Any]:
        return {
            "auth_type": request.state.auth_type,
            "state_user_id": request.state.user_id,
        }

    with TestClient(test_app) as client:
        yield client, repo, keys


def test_require_tenant_rejects_missing_and_invalid_headers(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    assert client.get("/me").status_code == 400
    assert (
        client.get(
            "/me",
            headers={
                "X-Servin": "Bad Tenant!",
                "Authorization": f"Bearer {_session_token()}",
            },
        ).status_code
        == 400
    )


def test_get_current_user_requires_bearer_token(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    assert client.get("/me", headers=TENANT_HEADERS).status_code == 401
    assert (
        client.get(
            "/me",
            headers={**TENANT_HEADERS, "Authorization": "Basic abc"},
        ).status_code
        == 401
    )


def test_get_current_user_rejects_invalid_and_refresh_tokens(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    invalid = client.get(
        "/me",
        headers={**TENANT_HEADERS, "Authorization": "Bearer not-a-token"},
    )
    refresh_token = TokenManager.create_refresh_token(
        user_id="0001",
        username="user-0001",
        role="staff",
        tenant=TENANT,
        secret=get_jwt_secret(),
    )
    refresh = client.get(
        "/me",
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {refresh_token}",
        },
    )

    assert invalid.status_code == 401
    assert refresh.status_code == 401


def test_get_current_user_rejects_tenant_mismatch(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    response = client.get(
        "/me",
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {_session_token(tenant='other-tenant')}",
        },
    )

    assert response.status_code == 401


def test_get_current_user_rejects_token_without_tenant(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    response = client.get(
        "/me",
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {_session_token(tenant=None)}",
        },
    )

    assert response.status_code == 401


def test_get_current_user_sets_request_state(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    response = client.get(
        "/me",
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {_session_token()}",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": "0001",
        "auth_type": "jwt",
        "state_user_id": "0001",
    }


@pytest.mark.parametrize(
    "is_active,is_deleted",
    [(False, False), (True, True)],
)
def test_get_current_user_rejects_inactive_or_deleted(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
    is_active: bool,
    is_deleted: bool,
) -> None:
    client, repo, _ = auth_client
    repo.users["0001"] = _user(
        is_active=is_active, is_deleted=is_deleted
    )

    response = client.get(
        "/me",
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {_session_token()}",
        },
    )

    assert response.status_code == 401


def test_require_admin_user_allows_admin_and_high_access_level(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, repo, _ = auth_client

    repo.users["0001"] = _user(role="admin", access_level=10)
    assert (
        client.get(
            "/admin",
            headers={
                **TENANT_HEADERS,
                "Authorization": f"Bearer {_session_token()}",
            },
        ).status_code
        == 200
    )

    repo.users["0001"] = _user(role="staff", access_level=100)
    assert (
        client.get(
            "/admin",
            headers={
                **TENANT_HEADERS,
                "Authorization": f"Bearer {_session_token()}",
            },
        ).status_code
        == 200
    )

    repo.users["0001"] = _user(role="staff", access_level=99)
    assert (
        client.get(
            "/admin",
            headers={
                **TENANT_HEADERS,
                "Authorization": f"Bearer {_session_token()}",
            },
        ).status_code
        == 403
    )


def _api_key(scopes: list[str]) -> ApiKeyPublic:
    return ApiKeyPublic(
        id="KEY-0001",
        name="Solicitudes externas",
        scopes=scopes,
        maskedKey="appt_live_abc...1234",
        createdAt=1_700_000_000_000,
        createdBy="0001",
    )


def test_public_access_accepts_api_key_with_required_scope(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, keys = auth_client
    keys.keys["appt_live_valid"] = _api_key(["requests:create"])

    header = client.get(
        "/public",
        headers={**TENANT_HEADERS, "X-API-KEY": "appt_live_valid"},
    )
    authorization = client.get(
        "/public",
        headers={
            **TENANT_HEADERS,
            "Authorization": "Api-Key appt_live_valid",
        },
    )

    assert header.status_code == 200
    assert header.json() == {
        "auth_type": "api_key",
        "state_user_id": "0001",
    }
    assert authorization.status_code == 200


def test_public_access_rejects_invalid_key_or_missing_scope(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, keys = auth_client
    keys.keys["appt_live_valid"] = _api_key(["requests:create"])
    keys.keys["appt_live_limited"] = _api_key(["bi:read"])

    invalid = client.get(
        "/public",
        headers={**TENANT_HEADERS, "X-API-KEY": "appt_live_unknown"},
    )
    missing_scope = client.get(
        "/public",
        headers={**TENANT_HEADERS, "X-API-KEY": "appt_live_limited"},
    )

    assert invalid.status_code == 401
    assert missing_scope.status_code == 403


def test_public_access_falls_back_to_jwt(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    response = client.get(
        "/public",
        headers={
            **TENANT_HEADERS,
            "Authorization": f"Bearer {_session_token()}",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "auth_type": "jwt",
        "state_user_id": "0001",
    }


def test_public_access_without_any_credentials_is_unauthorized(
    auth_client: tuple[TestClient, FakeUsersRepository, FakeApiKeysController],
) -> None:
    client, _, _ = auth_client

    assert client.get("/public", headers=TENANT_HEADERS).status_code == 401



def test_users_repository_provider_is_overridable() -> None:
    # Guarda de contrato: el provider existe y es el usado por las dependencies.
    assert get_users_repository() is UsersRepository.get_instance()
