import asyncio
from typing import Any

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from onion_auth import (
    ApiKeysController,
    AuthController,
    CreateApiKey,
    LoginAttempt,
    SysPasswordHasher,
    TokenManager,
)
from starlette.requests import Request

from appointment_business.core.tenant import current_tenant
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import require_branch, require_tenant


def _request_with_headers(headers: dict[str, str]) -> Request:
    raw_headers = [
        (key.lower().encode(), value.encode()) for key, value in headers.items()
    ]
    return Request({"type": "http", "headers": raw_headers})


@pytest.mark.asyncio
async def test_require_tenant_sets_and_resets_context() -> None:
    dependency = require_tenant(
        _request_with_headers(
            {"X-Servin": "acme-shop", "x-branch-id": "branch-9"}
        )
    )

    await dependency.__anext__()
    assert current_tenant() == "acme-shop"

    with pytest.raises(StopAsyncIteration):
        await dependency.__anext__()
    assert current_tenant() is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-Servin": ""},
        {"X-Servin": "Bad Tenant"},
        {"X-Servin": "admin"},
        {"X-Servin": "a"},
    ],
)
async def test_require_tenant_rejects_missing_or_invalid(
    headers: dict[str, str],
) -> None:
    dependency = require_tenant(_request_with_headers(headers))

    with pytest.raises(Exception) as exc_info:
        await dependency.__anext__()

    assert getattr(exc_info.value, "status_code", None) == 400


def test_tenant_endpoint_returns_current_tenant() -> None:
    test_app = FastAPI()

    @test_app.get("/tenant", dependencies=[Depends(require_tenant)])
    async def tenant() -> dict[str, str]:
        return {"tenant": current_tenant() or ""}

    with TestClient(test_app) as client:
        response = client.get("/tenant", headers={"X-Servin": "acme-shop"})

    assert response.status_code == 200
    assert response.json() == {"tenant": "acme-shop"}


class FakeUsersRepository:
    def __init__(self, user: UserInDb) -> None:
        self.user = user

    async def get_user_by_username(self, username: str) -> UserInDb | None:
        if username == self.user.username:
            return self.user
        return None

    async def get_user_by_id(self, user_id: str) -> UserInDb | None:
        return self.user if user_id == self.user.id else None


def test_login_emits_tenant_claim() -> None:
    user = UserInDb(
        id="0001",
        username="owner",
        fullName="Owner",
        password=SysPasswordHasher.hash_password("secret"),
        role="admin",
        accessLevel=100,
        createdAt=1,
    )
    controller = AuthController(
        users_repo=FakeUsersRepository(user),  # type: ignore[arg-type]
        tenant_resolver=lambda: "acme-shop",
        jwt_secret="test-secret-key-with-enough-length-32",
    )

    response = asyncio.run(
        controller.login(LoginAttempt(username="owner", password="secret"))
    )
    payload = TokenManager.decode_token(response.token, secret="test-secret-key-with-enough-length-32")

    assert payload is not None
    assert payload["tenant"] == "acme-shop"
    assert payload["userId"] == "0001"


class FakeApiKeysDataSource:
    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    async def create_api_key(self, data: dict[str, Any]) -> dict[str, Any]:
        self.records.append(data)
        return data


class FakeCounterManager:
    def __init__(self) -> None:
        self.tenants: list[str | None] = []

    async def next_number(
        self,
        counter_name: str,
        *,
        prefix: str = "",
        width: int = 4,
        tenant_id: str | None = None,
        session: Any = None,
    ) -> str:
        self.tenants.append(tenant_id)
        return f"{prefix}0001"


def test_api_keys_use_current_tenant() -> None:
    data_source = FakeApiKeysDataSource()
    counter = FakeCounterManager()
    controller = ApiKeysController(
        data_source=data_source,
        counter_manager=counter,  # type: ignore[arg-type]
        tenant_resolver=lambda: "acme-shop",
    )

    response = asyncio.run(
        controller.create_api_key(CreateApiKey(name="Externa"))
    )

    assert counter.tenants == ["acme-shop"]
    assert data_source.records[0]["id"] == "KEY-0001"
    assert response.rawKey


def test_main_app_requires_tenant_header() -> None:
    from main import app

    with TestClient(app) as client:
        response = client.get("/api/v1/users")

    assert response.status_code == 400
    assert response.json()["code"] == "TENANT_REQUIRED"


def test_main_app_rejects_invalid_tenant_slug() -> None:
    from main import app

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/users", headers={"X-Servin": "Bad Tenant!"}
        )

    assert response.status_code == 400
    assert response.json()["code"] == "TENANT_INVALID"


def test_main_app_rejects_token_from_another_tenant() -> None:
    from main import app

    token = TokenManager.create_session_token(
        user_id="0001",
        username="owner",
        role="admin",
        tenant="other-tenant",
    )

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/users",
            headers={
                "X-Servin": "acme-shop",
                "X-Branch": "ORIGIN_BRANCH",
                "Authorization": f"Bearer {token}",
            },
        )

    assert response.status_code == 401
    assert response.json()["code"] == "TENANT_MISMATCH"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-Branch": ""},
        {"X-Branch": "   "},
        {"X-Branch-Id": ""},
    ],
)
async def test_require_branch_rejects_missing_or_empty(
    headers: dict[str, str],
) -> None:
    with pytest.raises(Exception) as exc_info:
        await require_branch(_request_with_headers(headers))

    assert getattr(exc_info.value, "status_code", None) == 400
    assert "BRANCH_REQUIRED" in str(getattr(exc_info.value, "detail", ""))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        {"X-Branch": "a"},
        {"X-Branch": "Bad Branch!"},
        {"X-Branch": "-invalid"},
        {"X-Branch-Id": "x" * 64},
    ],
)
async def test_require_branch_rejects_invalid_format(
    headers: dict[str, str],
) -> None:
    with pytest.raises(Exception) as exc_info:
        await require_branch(_request_with_headers(headers))

    assert getattr(exc_info.value, "status_code", None) == 400
    assert "BRANCH_INVALID" in str(getattr(exc_info.value, "detail", ""))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        ({"X-Branch": "ORIGIN_BRANCH"}, "ORIGIN_BRANCH"),
        ({"X-Branch-Id": "BR-0001"}, "BR-0001"),
    ],
)
async def test_require_branch_accepts_primary_and_alias_headers(
    headers: dict[str, str], expected: str
) -> None:
    assert await require_branch(_request_with_headers(headers)) == expected


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/users"),
        ("GET", "/api/v1/api-keys"),
        ("GET", "/api/v1/branches/ORIGIN_BRANCH"),
        ("GET", "/api/v1/product-movements"),
    ],
)
def test_main_app_requires_branch_header_on_protected_routes(
    method: str, path: str
) -> None:
    from main import app

    with TestClient(app) as client:
        response = client.request(
            method, path, headers={"X-Servin": "acme-shop"}
        )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_REQUIRED"


def test_main_app_rejects_invalid_branch_header() -> None:
    from main import app

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/users",
            headers={"X-Servin": "acme-shop", "X-Branch": "Bad Branch!"},
        )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_INVALID"


def test_main_app_accepts_branch_alias_header() -> None:
    from main import app

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/users",
            headers={"X-Servin": "acme-shop", "X-Branch-Id": "ORIGIN_BRANCH"},
        )

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/branches"),
        ("POST", "/api/v1/auths/login"),
        ("POST", "/api/v1/core-settings"),
    ],
)
def test_main_app_exempts_bootstrap_and_auth_routes_from_branch_header(
    method: str, path: str
) -> None:
    from main import app

    with TestClient(app) as client:
        response = client.request(
            method, path, headers={"X-Servin": "acme-shop"}
        )

    assert response.json().get("code") not in {
        "BRANCH_REQUIRED",
        "BRANCH_INVALID",
    }
