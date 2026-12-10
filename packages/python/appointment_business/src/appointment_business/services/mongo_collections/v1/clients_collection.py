from typing import Any

from pymongo import ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class ClientsCollection(BaseMongoCollection):
    collection_name = "Clients"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index("id", unique=True, name="ux_clients_id")
        await collection.create_index("phone", name="ix_clients_phone")
        await collection.create_index(
            "email",
            partialFilterExpression={"email": {"$type": "string"}},
            name="ix_clients_email",
        )
        await collection.create_index(
            [("fullName", "text"), ("phone", "text"), ("searchPrefixes", "text")],
            weights={"fullName": 10, "phone": 8, "searchPrefixes": 5},
            default_language="spanish",
            name="tx_clients_search",
        )

    async def create_client(
        self, client: dict, session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(client, session=session)

    async def fetch_all_clients(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find({"isDeleted": {"$ne": True}})

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_client_by_id(self, client_id: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": client_id, "isDeleted": {"$ne": True}}
        )

    async def fetch_client_by_phone(
        self, phone: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"phone": phone, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def search_clients(self, query: str) -> list[dict[str, Any]]:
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

    async def update_client_by_id(
        self,
        client_id: str,
        client: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": client_id, "isDeleted": {"$ne": True}},
            {"$set": client},
            return_document=ReturnDocument.AFTER,
        )

        return result

    async def delete_client_by_id(self, client_id: str) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": client_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
