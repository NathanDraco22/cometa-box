import asyncio

import pytest

from appointment_business.core.tenant import TenantIndexSync
from appointment_business.repos.v1.core_settings import CoreSettingInDb


class _FakeCoreSettingsRepo:
    def __init__(self, doc: CoreSettingInDb | None) -> None:
        self.doc = doc
        self.get_calls = 0
        self.mark_calls: list[tuple[str, int]] = []

    async def get_core_setting_by_nickname(
        self, nickname: str
    ) -> CoreSettingInDb | None:
        self.get_calls += 1
        return self.doc

    async def mark_index_version(
        self, nickname: str, index_version: int
    ) -> CoreSettingInDb | None:
        self.mark_calls.append((nickname, index_version))
        if self.doc is not None:
            self.doc = self.doc.model_copy(
                update={"indexVersion": index_version}
            )
        return self.doc


def _make_core_setting(
    nickname: str = "acme", *, index_version: int = 0
) -> CoreSettingInDb:
    return CoreSettingInDb(
        id="cs-1",
        nickname=nickname,
        token="jwt-token",
        indexVersion=index_version,
        createdAt=1700000000000,
    )


@pytest.mark.asyncio
async def test_ensure_rebuilds_indexes_when_version_differs_and_caches():
    repo = _FakeCoreSettingsRepo(_make_core_setting("acme", index_version=0))
    rebuilt: list[str] = []

    async def fake_create(nickname: str) -> None:
        rebuilt.append(nickname)

    sync = TenantIndexSync(
        target_version=1,
        core_settings_repo=repo,
        create_indexes_fn=fake_create,
    )

    assert await sync.ensure("acme") is True
    assert rebuilt == ["acme"]
    assert repo.mark_calls == [("acme", 1)]
    assert repo.doc is not None
    assert repo.doc.indexVersion == 1

    # Second call hits in-memory cache: no DB lookup, no rebuild.
    assert await sync.ensure("acme") is False
    assert repo.get_calls == 1
    assert rebuilt == ["acme"]


@pytest.mark.asyncio
async def test_ensure_skips_rebuild_when_version_already_matches():
    repo = _FakeCoreSettingsRepo(_make_core_setting("acme", index_version=2))
    rebuilt: list[str] = []

    async def fake_create(nickname: str) -> None:
        rebuilt.append(nickname)

    sync = TenantIndexSync(
        target_version=2,
        core_settings_repo=repo,
        create_indexes_fn=fake_create,
    )

    assert await sync.ensure("acme") is False
    assert rebuilt == []
    assert repo.mark_calls == []
    # Cached after first check.
    assert await sync.ensure("acme") is False
    assert repo.get_calls == 1


@pytest.mark.asyncio
async def test_ensure_runs_only_once_under_concurrency():
    repo = _FakeCoreSettingsRepo(_make_core_setting("acme", index_version=0))
    rebuilt: list[str] = []

    async def fake_create(nickname: str) -> None:
        await asyncio.sleep(0.01)
        rebuilt.append(nickname)

    sync = TenantIndexSync(
        target_version=1,
        core_settings_repo=repo,
        create_indexes_fn=fake_create,
    )

    results = await asyncio.gather(*(sync.ensure("acme") for _ in range(8)))
    assert results.count(True) == 1
    assert results.count(False) == 7
    assert rebuilt == ["acme"]


@pytest.mark.asyncio
async def test_ensure_runs_intermediate_index_drops_before_create():
    repo = _FakeCoreSettingsRepo(_make_core_setting("acme", index_version=1))
    events: list[tuple[str, ...]] = []

    async def fake_drop(
        nickname: str, collection_name: str, index_name: str
    ) -> None:
        events.append(("drop", nickname, collection_name, index_name))

    async def fake_create(nickname: str) -> None:
        events.append(("create", nickname))

    sync = TenantIndexSync(
        target_version=3,
        core_settings_repo=repo,
        create_indexes_fn=fake_create,
        drop_index_fn=fake_drop,
        drop_before_version={
            1: (("legacy", "ignored_idx"),),
            2: (("products", "sku_idx"),),
            3: (("clients", "phone_idx"),),
            4: (("future", "future_idx"),),
        },
    )

    assert await sync.ensure("acme") is True
    assert events == [
        ("drop", "acme", "products", "sku_idx"),
        ("drop", "acme", "clients", "phone_idx"),
        ("create", "acme"),
    ]
    assert repo.mark_calls == [("acme", 3)]


@pytest.mark.asyncio
async def test_ensure_returns_false_when_core_settings_missing():
    repo = _FakeCoreSettingsRepo(None)
    rebuilt: list[str] = []

    async def fake_create(nickname: str) -> None:
        rebuilt.append(nickname)

    sync = TenantIndexSync(
        target_version=1,
        core_settings_repo=repo,
        create_indexes_fn=fake_create,
    )

    assert await sync.ensure("new_tenant") is False
    assert rebuilt == []
    assert repo.mark_calls == []
