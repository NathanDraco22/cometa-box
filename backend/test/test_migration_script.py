import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any, ClassVar

import pytest

SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "migrate_product_accounts.py"
)


def _load_script() -> Any:
    spec = importlib.util.spec_from_file_location(
        "migrate_product_accounts_script", SCRIPT_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeCollection:
    events: ClassVar[list[str]] = []
    unique = True

    def __init__(self, nickname: str) -> None:
        self.nickname = nickname

    @classmethod
    def get_instance(cls, nickname: str | None = None) -> "FakeCollection":
        cls.events.append(f"get_instance:{nickname}")
        return cls(nickname or "")

    async def create_indexes(self) -> None:
        self.events.append("create_indexes")

    async def has_unique_product_branch_index(self) -> bool:
        self.events.append("verify_index")
        return self.unique


class FakeProductsRepository:
    events: ClassVar[list[str]] = []

    @classmethod
    def get_instance(cls) -> "FakeProductsRepository":
        return cls()

    async def migrate_legacy_product_accounts(
        self, *, dry_run: bool = False
    ) -> dict[str, int]:
        self.events.append(f"migrate:{dry_run}")
        return {
            "products": 2,
            "accounts": 3,
            "normalized_fields": 1,
        }


@pytest.mark.asyncio
async def test_migrate_tenant_creates_and_verifies_indexes_before_writing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _load_script()
    FakeCollection.events = []
    FakeProductsRepository.events = []

    monkeypatch.setattr(module, "ProductAccountsCollection", FakeCollection)
    monkeypatch.setattr(module, "ProductsRepository", FakeProductsRepository)

    counts = await module.migrate_tenant("tenant_demo")

    assert counts == {
        "products": 2,
        "accounts": 3,
        "normalized_fields": 1,
    }
    assert FakeCollection.events == [
        "get_instance:tenant_demo",
        "create_indexes",
        "verify_index",
    ]
    assert FakeProductsRepository.events == ["migrate:False"]


@pytest.mark.asyncio
async def test_migrate_tenant_dry_run_skips_index_ddl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _load_script()
    FakeCollection.events = []
    FakeProductsRepository.events = []

    monkeypatch.setattr(module, "ProductAccountsCollection", FakeCollection)
    monkeypatch.setattr(module, "ProductsRepository", FakeProductsRepository)

    await module.migrate_tenant("tenant_demo", dry_run=True)

    assert FakeCollection.events == ["get_instance:tenant_demo"]
    assert FakeProductsRepository.events == ["migrate:True"]


@pytest.mark.asyncio
async def test_migrate_tenant_rejects_invalid_nickname() -> None:
    module = _load_script()

    with pytest.raises(ValueError):
        await module.migrate_tenant("ADMIN")


@pytest.mark.asyncio
async def test_migrate_tenant_aborts_when_unique_index_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _load_script()
    FakeCollection.events = []
    FakeProductsRepository.events = []
    FakeCollection.unique = False

    monkeypatch.setattr(module, "ProductAccountsCollection", FakeCollection)
    monkeypatch.setattr(module, "ProductsRepository", FakeProductsRepository)

    try:
        with pytest.raises(RuntimeError) as error:
            await module.migrate_tenant("tenant_demo")
    finally:
        FakeCollection.unique = True

    assert "unique index" in str(error.value)
    assert FakeCollection.events == [
        "get_instance:tenant_demo",
        "create_indexes",
        "verify_index",
    ]
    assert FakeProductsRepository.events == []


@pytest.mark.asyncio
async def test_list_tenant_databases_skips_reserved_and_tenantless_dbs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _load_script()

    class FakeMongoService:
        async def list_database_names(self) -> list[str]:
            return [
                "admin",
                "config",
                "local",
                "tenant_a",
                "tenant_b",
                "no_products",
            ]

        async def list_collection_names(
            self, database_name: str
        ) -> list[str]:
            if database_name in {"tenant_a", "tenant_b"}:
                return ["Products", "Users"]
            return ["Users"]

    monkeypatch.setattr(module, "MongoService", FakeMongoService)

    assert await module.list_tenant_databases() == ["tenant_a", "tenant_b"]


@pytest.mark.asyncio
async def test_all_tenants_requires_yes_before_writing(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load_script()
    calls: list[tuple[str, bool]] = []

    async def fake_list() -> list[str]:
        return ["tenant_a"]

    async def fake_migrate(
        nickname: str, *, dry_run: bool = False
    ) -> dict[str, int]:
        calls.append((nickname, dry_run))
        return {"products": 1, "accounts": 1, "normalized_fields": 0}

    monkeypatch.setattr(module, "list_tenant_databases", fake_list)
    monkeypatch.setattr(module, "migrate_tenant", fake_migrate)

    args = argparse.Namespace(
        all_tenants=True, tenant=None, yes=False, dry_run=False
    )
    assert await module._run(args) == 2
    assert calls == []
    assert "Re-run with --yes" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_all_tenants_with_yes_migrates_each_database(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load_script()
    calls: list[tuple[str, bool]] = []

    async def fake_list() -> list[str]:
        return ["tenant_a", "tenant_b"]

    async def fake_migrate(
        nickname: str, *, dry_run: bool = False
    ) -> dict[str, int]:
        calls.append((nickname, dry_run))
        return {
            "products": 2,
            "accounts": 3,
            "normalized_fields": 1,
        }

    monkeypatch.setattr(module, "list_tenant_databases", fake_list)
    monkeypatch.setattr(module, "migrate_tenant", fake_migrate)

    args = argparse.Namespace(
        all_tenants=True, tenant=None, yes=True, dry_run=False
    )
    assert await module._run(args) == 0
    assert calls == [("tenant_a", False), ("tenant_b", False)]

    output = capsys.readouterr().out
    assert "tenant_a: products=2 accounts=3 normalized_fields=1" in output
    assert "tenant_b: products=2 accounts=3 normalized_fields=1" in output


def test_main_returns_error_for_invalid_tenant(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load_script()
    monkeypatch.setattr(
        sys, "argv", ["migrate_product_accounts.py", "--tenant", "ADMIN"]
    )

    assert module.main() == 1
    assert "Migration failed" in capsys.readouterr().err
