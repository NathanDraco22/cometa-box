import time
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient

from onion_auth import (
    ApiKeyManager,
    ApiKeyPublic,
    ApiKeysController,
    CounterManager,
    create_api_key_dependency,
    create_api_keys_router,
)
from test_onion_auth import InMemoryCountersRepository


class InMemoryApiKeysDataSource:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    async def create_api_key(self, data: dict[str, Any]) -> dict[str, Any]:
        self.items[data["id"]] = dict(data)
        return dict(data)

    async def get_all_api_keys(self) -> list[dict[str, Any]]:
        return [
            dict(v) for v in self.items.values() if not v.get("isDeleted", False)
        ]

    async def get_api_key_by_id(self, key_id: str) -> dict[str, Any] | None:
        item = self.items.get(key_id)
        if item is None or item.get("isDeleted", False):
            return None
        return dict(item)

    async def get_api_key_by_hash(
        self, key_hash: str
    ) -> dict[str, Any] | None:
        for item in self.items.values():
            if item["keyHash"] == key_hash:
                return dict(item)
        return None

    async def update_last_used_at(
        self, key_id: str, timestamp_ms: int
    ) -> None:
        if key_id in self.items:
            self.items[key_id]["lastUsedAt"] = timestamp_ms

    async def toggle_api_key_status(
        self, key_id: str, is_active: bool, updated_at: int
    ) -> dict[str, Any] | None:
        item = self.items.get(key_id)
        if item is None or item.get("isDeleted", False):
            return None
        item["isActive"] = is_active
        item["updatedAt"] = updated_at
        return dict(item)

    async def delete_api_key_by_id(
        self, key_id: str, updated_at: int
    ) -> dict[str, Any] | None:
        item = self.items.get(key_id)
        if item is None or item.get("isDeleted", False):
            return None
        item["isDeleted"] = True
        item["isActive"] = False
        item["updatedAt"] = updated_at
        return dict(item)


def test_api_key_manager_hash_verify_and_mask() -> None:
    raw = ApiKeyManager.generate_token(prefix="srm", env="live")
    assert raw.startswith("srm_live_")

    key_hash = ApiKeyManager.hash_key(raw)
    assert key_hash != raw
    assert len(key_hash) == 64
    assert ApiKeyManager.verify_key(raw, key_hash) is True
    assert ApiKeyManager.verify_key("srm_live_wrong", key_hash) is False

    masked = ApiKeyManager.mask_key(raw)
    assert masked.startswith(raw[:12])
    assert masked.endswith(raw[-4:])
    assert "..." in masked


def test_api_keys_lifecycle_hash_storage_and_scopes() -> None:
    ds = InMemoryApiKeysDataSource()
    counter_manager = CounterManager(InMemoryCountersRepository())
    controller = ApiKeysController(
        ds,
        counter_manager=counter_manager,
        key_prefix="srm",
        id_prefix="KEY-",
    )

    require_bi_read = create_api_key_dependency(
        controller, required_scopes=["bi:read"]
    )
    require_bi_write = create_api_key_dependency(
        controller, required_scopes=["bi:write"]
    )

    app = FastAPI()
    app.include_router(create_api_keys_router(controller, prefix="/api-keys"))

    @app.get("/bi/read")
    async def bi_read(
        req: Request,
        api_key: ApiKeyPublic = Depends(require_bi_read),
    ) -> dict[str, Any]:
        return {
            "keyId": api_key.id,
            "authType": req.state.auth_type,
        }

    @app.post("/bi/write", dependencies=[Depends(require_bi_write)])
    async def bi_write() -> dict[str, bool]:
        return {"written": True}

    client = TestClient(app)

    # 1. Crear dos llaves -> IDs KEY-0001 y KEY-0002; rawKey devuelto una sola vez, sin keyHash
    create_res = client.post(
        "/api-keys",
        json={
            "name": "Power BI",
            "serviceType": "power_bi",
            "scopes": ["bi:read"],
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["id"] == "KEY-0001"
    assert created["rawKey"].startswith("srm_live_")
    assert "keyHash" not in created
    assert "keyHash" in ds.items["KEY-0001"]
    assert "rawKey" not in ds.items["KEY-0001"]

    second_res = client.post(
        "/api-keys",
        json={"name": "Sync", "scopes": ["bi:read", "bi:write"]},
    )
    assert second_res.status_code == 201
    assert second_res.json()["id"] == "KEY-0002"

    # 2. Listado público no expone rawKey ni keyHash
    list_res = client.get("/api-keys")
    assert list_res.status_code == 200
    listed = list_res.json()
    assert listed["count"] == 2
    assert "rawKey" not in listed["data"][0]
    assert "keyHash" not in listed["data"][0]

    # 3. Falta header -> 401
    assert client.get("/bi/read").status_code == 401

    # 4. Acceso válido con X-API-KEY y con Authorization: Api-Key
    raw_key_1 = created["rawKey"]
    ok_res = client.get("/bi/read", headers={"X-API-KEY": raw_key_1})
    assert ok_res.status_code == 200
    assert ok_res.json() == {"keyId": "KEY-0001", "authType": "api_key"}
    assert ds.items["KEY-0001"]["lastUsedAt"] is not None

    ok_auth_res = client.get(
        "/bi/read", headers={"Authorization": f"Api-Key {raw_key_1}"}
    )
    assert ok_auth_res.status_code == 200

    # 5. Scope faltante -> 403; llave con scope -> 200
    assert (
        client.post("/bi/write", headers={"X-API-KEY": raw_key_1}).status_code
        == 403
    )
    raw_key_2 = second_res.json()["rawKey"]
    assert (
        client.post("/bi/write", headers={"X-API-KEY": raw_key_2}).status_code
        == 200
    )

    # 6. Toggle inactiva -> 401
    toggle_res = client.patch(
        "/api-keys/KEY-0001/toggle", json={"isActive": False}
    )
    assert toggle_res.status_code == 200
    assert toggle_res.json()["isActive"] is False
    assert (
        client.get("/bi/read", headers={"X-API-KEY": raw_key_1}).status_code
        == 401
    )

    # 7. Expiración -> 401
    expired_res = client.post(
        "/api-keys",
        json={
            "name": "Expired",
            "scopes": ["bi:read"],
            "expiresAt": int(time.time() * 1000) - 5000,
        },
    )
    assert (
        client.get(
            "/bi/read", headers={"X-API-KEY": expired_res.json()["rawKey"]}
        ).status_code
        == 401
    )

    # 8. Delete (soft delete) -> 401 y desaparece del listado
    del_res = client.delete("/api-keys/KEY-0002")
    assert del_res.status_code == 200
    assert (
        client.get("/bi/read", headers={"X-API-KEY": raw_key_2}).status_code
        == 401
    )
