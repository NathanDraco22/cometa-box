from appointment_business.tools import TimeTools

from .data.api_keys_datasource import ApiKeysDataSource
from .models.api_key_model import ApiKeyInDb, CreateApiKey, UpdateApiKey


class ApiKeysRepository:
    _instance: "ApiKeysRepository|None" = None

    def __init__(self, api_keys_ds: ApiKeysDataSource):
        self.api_keys_ds = api_keys_ds

    @classmethod
    def get_instance(cls) -> "ApiKeysRepository":
        if cls._instance is None:
            cls._instance = cls(ApiKeysDataSource())
        return cls._instance

    async def create_api_key(self, create_api_key: CreateApiKey) -> ApiKeyInDb:
        # Key material generation and hashing belong to the auth layer.
        raise NotImplementedError()

    async def get_all_api_keys(self) -> list[ApiKeyInDb]:
        results = await self.api_keys_ds.get_all_api_keys()
        return [ApiKeyInDb.model_validate(result) for result in results]

    async def get_api_key_by_id(self, api_key_id: str) -> ApiKeyInDb | None:
        result = await self.api_keys_ds.get_api_key_by_id(api_key_id)

        if result is None:
            return None

        return ApiKeyInDb.model_validate(result)

    async def get_api_key_by_hash(self, key_hash: str) -> ApiKeyInDb | None:
        result = await self.api_keys_ds.get_api_key_by_hash(key_hash)

        if result is None:
            return None

        return ApiKeyInDb.model_validate(result)

    async def search_api_keys(self, query: str) -> list[ApiKeyInDb]:
        results = await self.api_keys_ds.search_api_keys(query)
        return [ApiKeyInDb.model_validate(result) for result in results]

    async def update_api_key_by_id(
        self, api_key_id: str, api_key: UpdateApiKey
    ) -> ApiKeyInDb | None:
        data = api_key.model_dump(exclude_unset=True)

        if not data:
            return await self.get_api_key_by_id(api_key_id)

        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = await self.api_keys_ds.update_api_key_by_id(api_key_id, data)

        if result is None:
            return None

        return ApiKeyInDb.model_validate(result)

    async def delete_api_key_by_id(self, api_key_id: str) -> ApiKeyInDb | None:
        result = await self.api_keys_ds.delete_api_key_by_id(
            api_key_id, TimeTools.get_now_in_milliseconds()
        )

        if result is None:
            return None

        return ApiKeyInDb.model_validate(result)
