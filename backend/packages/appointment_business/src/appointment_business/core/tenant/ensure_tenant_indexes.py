"""Lazy per-tenant MongoDB index synchronization driven by ``INDEX_VERSION``."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Protocol

from pymongo.errors import OperationFailure

if TYPE_CHECKING:
    from appointment_business.repos.v1.core_settings import CoreSettingInDb

logger = logging.getLogger(__name__)

# Increment whenever collection indexes are added or changed.
INDEX_VERSION = 1

# Optional per-version index drops before recreating indexes:
# {target_version: ((collection_name, index_name), ...)}
INDEX_DROP_BEFORE_VERSION: dict[int, tuple[tuple[str, str], ...]] = {}

# MongoDB error codes when a collection (26) or index (27) does not exist yet.
_IGNORABLE_DROP_CODES = frozenset({26, 27})


class _CoreSettingsRepoProtocol(Protocol):
    async def get_core_setting_by_nickname(
        self, nickname: str
    ) -> CoreSettingInDb | None: ...

    async def mark_index_version(
        self, nickname: str, index_version: int
    ) -> CoreSettingInDb | None: ...


async def _default_create_indexes(nickname: str) -> None:
    from appointment_business.services.mongo_service import MongoService

    await MongoService().create_tenant_indexes(nickname)


async def _default_drop_index(
    nickname: str, collection_name: str, index_name: str
) -> None:
    from appointment_business.services.mongo_service import MongoService

    collection = MongoService().get_collection(
        collection_name, database_name=nickname
    )
    try:
        await collection.drop_index(index_name)
    except OperationFailure as error:
        if error.code in _IGNORABLE_DROP_CODES:
            return
        raise


class TenantIndexSync:
    """Ensures a tenant database's indexes match ``target_version``."""

    def __init__(
        self,
        *,
        target_version: int = INDEX_VERSION,
        core_settings_repo: _CoreSettingsRepoProtocol | None = None,
        create_indexes_fn: Callable[[str], Awaitable[None]] | None = None,
        drop_index_fn: Callable[[str, str, str], Awaitable[None]] | None = None,
        drop_before_version: dict[int, tuple[tuple[str, str], ...]]
        | None = None,
    ) -> None:
        self.target_version = target_version
        self._core_settings_repo = core_settings_repo
        self._create_indexes_fn = create_indexes_fn or _default_create_indexes
        self._drop_index_fn = drop_index_fn or _default_drop_index
        self._drop_before_version = (
            INDEX_DROP_BEFORE_VERSION
            if drop_before_version is None
            else drop_before_version
        )
        self._verified: dict[str, int] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _get_repo(self) -> _CoreSettingsRepoProtocol:
        if self._core_settings_repo is not None:
            return self._core_settings_repo
        from appointment_business.repos.v1.core_settings import (
            CoreSettingsRepository,
        )

        return CoreSettingsRepository.get_instance()

    def _get_lock(self, nickname: str) -> asyncio.Lock:
        lock = self._locks.get(nickname)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[nickname] = lock
        return lock

    def mark_synced(self, nickname: str, version: int | None = None) -> None:
        self._verified[nickname] = (
            self.target_version if version is None else version
        )

    def reset_cache(self) -> None:
        self._verified.clear()
        self._locks.clear()

    async def _run_drops(self, nickname: str, current_version: int) -> None:
        for version in sorted(self._drop_before_version):
            if current_version < version <= self.target_version:
                for collection_name, index_name in self._drop_before_version[
                    version
                ]:
                    await self._drop_index_fn(
                        nickname, collection_name, index_name
                    )

    async def ensure(self, nickname: str) -> bool:
        """Ensure indexes for ``nickname`` are at ``target_version``.

        Returns ``True`` if indexes were rebuilt during this call, ``False``
        when already up-to-date or when the tenant has no ``CoreSettings``.
        """

        if self._verified.get(nickname) == self.target_version:
            return False

        lock = self._get_lock(nickname)
        async with lock:
            if self._verified.get(nickname) == self.target_version:
                return False

            repo = self._get_repo()
            core_setting = await repo.get_core_setting_by_nickname(nickname)
            if core_setting is None:
                return False

            if core_setting.indexVersion == self.target_version:
                self._verified[nickname] = self.target_version
                return False

            logger.info(
                "Updating indexes for tenant %s from v%s to v%s",
                nickname,
                core_setting.indexVersion,
                self.target_version,
            )
            await self._run_drops(nickname, core_setting.indexVersion)
            await self._create_indexes_fn(nickname)
            await repo.mark_index_version(nickname, self.target_version)
            self._verified[nickname] = self.target_version
            return True


_default_sync = TenantIndexSync()


async def ensure_tenant_indexes(nickname: str) -> bool:
    """Module-level helper using the shared ``TenantIndexSync`` instance."""

    return await _default_sync.ensure(nickname)


def mark_tenant_index_synced(
    nickname: str, version: int | None = None
) -> None:
    _default_sync.mark_synced(nickname, version)


def reset_tenant_index_cache() -> None:
    _default_sync.reset_cache()
