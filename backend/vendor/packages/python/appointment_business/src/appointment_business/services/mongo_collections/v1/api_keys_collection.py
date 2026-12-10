from typing import Any

from pymongo import ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class ApiKeysCollection(BaseMongoCollection):
    collection_name = "ApiKeys"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index("id", unique=True, name="ux_api_keys_id")
        await collection.create_index(
            "keyHash", unique=True, name="ux_api_keys_key_hash"
        )
        await collection.create_index("isActive", name="ix_api_keys_is_active")
        await collection.create_index(
            [("name", "text"), ("searchPrefixes", "text")],
            weights={"name": 10, "searchPrefixes": 5},
            default_language="spanish",
            name="tx_api_keys_search",
        )

    async def create_api_key(self, api_key: dict) -> None:
        collection = self._collection
        await collection.insert_one(api_key)

    async def fetch_all_api_keys(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find({"isDeleted": {"$ne": True}})

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_api_key_by_id(self, api_key_id: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": api_key_id, "isDeleted": {"$ne": True}}
        )

    async def fetch_api_key_by_hash(self, key_hash: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"keyHash": key_hash, "isDeleted": {"$ne": True}}
        )

    async def search_api_keys(self, query: str) -> list[dict[str, Any]]:
        collection = self._collection
        pipeline = [
            {"$match": {"$text": {"$search": query}}},
            {"$addFields": {"score": {"$meta": "textScore"}}},
            {"$match": {"isDeleted": {"$ne": True}}},
            {"$sort": {"score": -1}},
        ]
        cursor = await collection.aggregate(pipeline)
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def update_api_key_by_id(
        self,
        api_key_id: str,
        api_key: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": api_key_id, "isDeleted": {"$ne": True}},
            {"$set": api_key},
            return_document=ReturnDocument.AFTER,
        )

        return result

    async def update_last_used_at(
        self, api_key_id: str, timestamp_ms: int
    ) -> None:
        collection = self._collection
        await collection.update_one(
            {"id": api_key_id, "isDeleted": {"$ne": True}},
            {"$set": {"lastUsedAt": timestamp_ms}},
        )

    async def toggle_api_key_status(
        self, api_key_id: str, is_active: bool, updated_at: int
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {"id": api_key_id, "isDeleted": {"$ne": True}},
            {"$set": {"isActive": is_active, "updatedAt": updated_at}},
            return_document=ReturnDocument.AFTER,
        )

    async def delete_api_key_by_id(
        self, api_key_id: str, updated_at: int | None = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": api_key_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": updated_at
                    or TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
