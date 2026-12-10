from typing import Any

from pymongo import ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class CountersCollection(BaseMongoCollection):
    collection_name = "Counters"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index("id", unique=True, name="ux_counters_id")

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> dict[str, Any]:
        """Atomically increment a counter, creating it on first use.

        The document ``id`` is the counter name (e.g. ``userId``), matching the
        key built by ``onion_auth.CounterManager``.
        """
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": counter_name},
            {
                "$inc": {"value": 1},
                "$setOnInsert": {
                    "createdAt": TimeTools.get_now_in_milliseconds(),
                    "updatedAt": None,
                    "isDeleted": False,
                },
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        if result is None:
            raise RuntimeError(f"Counter '{counter_name}' could not be incremented")

        return result

    async def create_counter(self, counter: dict) -> None:
        collection = self._collection
        await collection.insert_one(counter)

    async def fetch_all_counters(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find({"isDeleted": {"$ne": True}})

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_counter_by_id(self, counter_id: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": counter_id, "isDeleted": {"$ne": True}}
        )

    async def update_counter_by_id(
        self,
        counter_id: str,
        counter: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": counter_id, "isDeleted": {"$ne": True}},
            {"$set": counter},
            return_document=ReturnDocument.AFTER,
        )

        return result

    async def delete_counter_by_id(self, counter_id: str) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": counter_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
