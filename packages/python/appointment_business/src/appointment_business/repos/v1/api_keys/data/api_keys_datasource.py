from typing import Any

from appointment_business.services.mongo_collections.v1 import ApiKeysCollection


class ApiKeysDataSource:
    async def create_api_key(self, api_key: dict[str, Any]) -> dict[str, Any]:
        collection = ApiKeysCollection.get_instance()
        await collection.create_api_key(api_key)
        return api_key

    async def get_all_api_keys(self) -> list[dict[str, Any]]:
        collection = ApiKeysCollection.get_instance()
        return await collection.fetch_all_api_keys()

    async def get_api_key_by_id(self, api_key_id: str) -> dict[str, Any] | None:
        collection = ApiKeysCollection.get_instance()
        return await collection.fetch_api_key_by_id(api_key_id)

    async def get_api_key_by_hash(self, key_hash: str) -> dict[str, Any] | None:
        collection = ApiKeysCollection.get_instance()
        return await collection.fetch_api_key_by_hash(key_hash)

    async def search_api_keys(self, query: str) -> list[dict[str, Any]]:
        collection = ApiKeysCollection.get_instance()
        return await collection.search_api_keys(query)

    async def update_api_key_by_id(
        self, api_key_id: str, api_key: dict[str, Any]
    ) -> dict[str, Any] | None:
        collection = ApiKeysCollection.get_instance()
        return await collection.update_api_key_by_id(api_key_id, api_key)

    async def update_last_used_at(
        self, api_key_id: str, timestamp_ms: int
    ) -> None:
        collection = ApiKeysCollection.get_instance()
        await collection.update_last_used_at(api_key_id, timestamp_ms)

    async def toggle_api_key_status(
        self, api_key_id: str, is_active: bool, updated_at: int
    ) -> dict[str, Any] | None:
        collection = ApiKeysCollection.get_instance()
        return await collection.toggle_api_key_status(
            api_key_id, is_active, updated_at
        )

    async def delete_api_key_by_id(
        self, api_key_id: str, updated_at: int | None = None
    ) -> dict[str, Any] | None:
        collection = ApiKeysCollection.get_instance()
        return await collection.delete_api_key_by_id(api_key_id, updated_at)
