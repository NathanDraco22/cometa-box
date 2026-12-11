import time
from typing import Any

from onion_auth.core.counter import CounterManager
from onion_auth.core.security import ApiKeyManager
from onion_auth.models import (
    ApiKeyInDb,
    ApiKeyListResponse,
    ApiKeyPublic,
    CreateApiKey,
    CreatedApiKeyResponse,
)
from onion_auth.protocols import ApiKeysDataSourceProtocol, TenantResolver


class ApiKeysController:
    """Gestión y verificación de API Keys con almacenamiento seguro por hash SHA-256."""

    def __init__(
        self,
        data_source: ApiKeysDataSourceProtocol,
        *,
        counter_manager: CounterManager,
        tenant_resolver: TenantResolver | None = None,
        key_prefix: str = "onk",
        key_env: str = "live",
        id_prefix: str = "KEY-",
        id_width: int = 4,
    ) -> None:
        self.data_source = data_source
        self.counter_manager = counter_manager
        self.tenant_resolver = tenant_resolver
        self.key_prefix = key_prefix
        self.key_env = key_env
        self.id_prefix = id_prefix
        self.id_width = id_width

    def _current_tenant(self) -> str | None:
        if self.tenant_resolver is None:
            return None
        tenant = self.tenant_resolver()
        return tenant or None

    @staticmethod
    def _now_ms() -> int:
        return int(time.time() * 1000)

    async def create_api_key(
        self,
        create_dto: CreateApiKey,
        *,
        created_by: str | None = None,
        session: Any = None,
    ) -> CreatedApiKeyResponse:
        key_id = await self.counter_manager.next_number(
            "apiKeyId",
            prefix=self.id_prefix,
            width=self.id_width,
            tenant_id=self._current_tenant(),
            session=session,
        )
        raw_key = ApiKeyManager.generate_token(
            prefix=self.key_prefix,
            env=self.key_env,
        )
        key_hash = ApiKeyManager.hash_key(raw_key)
        masked_key = ApiKeyManager.mask_key(raw_key)
        now = self._now_ms()

        record = ApiKeyInDb(
            id=key_id,
            keyHash=key_hash,
            maskedKey=masked_key,
            isActive=True,
            createdAt=now,
            updatedAt=None,
            lastUsedAt=None,
            createdBy=created_by,
            isDeleted=False,
            **create_dto.model_dump(),
        )

        await self.data_source.create_api_key(record.model_dump())

        return CreatedApiKeyResponse(
            **record.to_public().model_dump(),
            rawKey=raw_key,
        )

    async def get_all_api_keys(self) -> ApiKeyListResponse:
        results = await self.data_source.get_all_api_keys()
        public_keys = [
            ApiKeyInDb.model_validate(item).to_public() for item in results
        ]
        return ApiKeyListResponse(count=len(public_keys), data=public_keys)

    async def get_api_key_by_id(self, key_id: str) -> ApiKeyPublic | None:
        result = await self.data_source.get_api_key_by_id(key_id)
        if result is None:
            return None
        return ApiKeyInDb.model_validate(result).to_public()

    async def toggle_api_key_status(
        self, key_id: str, is_active: bool
    ) -> ApiKeyPublic | None:
        now = self._now_ms()
        result = await self.data_source.toggle_api_key_status(
            key_id, is_active, now
        )
        if result is None:
            return None
        return ApiKeyInDb.model_validate(result).to_public()

    async def delete_api_key(self, key_id: str) -> ApiKeyPublic | None:
        now = self._now_ms()
        result = await self.data_source.delete_api_key_by_id(key_id, now)
        if result is None:
            return None
        return ApiKeyInDb.model_validate(result).to_public()

    async def verify_and_get_key(
        self, raw_key_value: str
    ) -> ApiKeyPublic | None:
        key_hash = ApiKeyManager.hash_key(raw_key_value)
        result = await self.data_source.get_api_key_by_hash(key_hash)
        if result is None:
            return None

        record = ApiKeyInDb.model_validate(result)
        if not record.isActive or record.isDeleted:
            return None

        now = self._now_ms()
        if record.expiresAt is not None and now >= record.expiresAt:
            return None

        await self.data_source.update_last_used_at(record.id, now)
        record.lastUsedAt = now

        return record.to_public()
