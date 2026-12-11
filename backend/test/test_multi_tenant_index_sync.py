from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from starlette.requests import Request

from app.middleware.depends.multi_tenant import require_tenant


def _build_request(
    tenant: str = "acme", path: str = "/api/v1/clients"
) -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": path,
        "headers": [(b"x-servin", tenant.encode("latin-1"))],
    }
    return Request(scope)


@pytest.mark.asyncio
async def test_require_tenant_skips_index_sync_when_no_mongo_client():
    request = _build_request("acme")
    with (
        patch(
            "app.middleware.depends.multi_tenant.is_mongo_initialized",
            return_value=True,
        ),
        patch(
            "app.middleware.depends.multi_tenant.MongoService",
            return_value=SimpleNamespace(client=None),
        ),
        patch(
            "app.middleware.depends.multi_tenant.ensure_tenant_indexes",
            new_callable=AsyncMock,
        ) as mock_ensure,
    ):
        async for _ in require_tenant(request):
            pass

    mock_ensure.assert_not_awaited()


@pytest.mark.asyncio
async def test_require_tenant_triggers_index_sync_when_mongo_client_active():
    request = _build_request("acme")
    with (
        patch(
            "app.middleware.depends.multi_tenant.is_mongo_initialized",
            return_value=True,
        ),
        patch(
            "app.middleware.depends.multi_tenant.MongoService",
            return_value=SimpleNamespace(client=object()),
        ),
        patch(
            "app.middleware.depends.multi_tenant.ensure_tenant_indexes",
            new_callable=AsyncMock,
        ) as mock_ensure,
    ):
        async for _ in require_tenant(request):
            pass

    mock_ensure.assert_awaited_once_with("acme")


@pytest.mark.asyncio
async def test_require_tenant_skips_index_sync_for_core_settings_route():
    request = _build_request("acme", path="/api/v1/core-settings")
    with (
        patch(
            "app.middleware.depends.multi_tenant.is_mongo_initialized",
            return_value=True,
        ),
        patch(
            "app.middleware.depends.multi_tenant.MongoService",
            return_value=SimpleNamespace(client=object()),
        ),
        patch(
            "app.middleware.depends.multi_tenant.ensure_tenant_indexes",
            new_callable=AsyncMock,
        ) as mock_ensure,
    ):
        async for _ in require_tenant(request):
            pass

    mock_ensure.assert_not_awaited()
