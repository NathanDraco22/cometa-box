from typing import Any

from pymongo import ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class UsersCollection(BaseMongoCollection):
    collection_name = "Users"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index("id", unique=True, name="ux_users_id")
        await collection.create_index(
            "username", unique=True, name="ux_users_username"
        )
        await collection.create_index(
            "email",
            unique=True,
            partialFilterExpression={"email": {"$type": "string"}},
            name="ux_users_email",
        )
        await collection.create_index(
            "phone",
            partialFilterExpression={"phone": {"$type": "string"}},
            name="ix_users_phone",
        )
        await collection.create_index(
            "canReceiveAppointments", name="ix_users_can_receive_appointments"
        )
        await collection.create_index(
            [("fullName", "text"), ("searchPrefixes", "text")],
            weights={"fullName": 10, "searchPrefixes": 5},
            default_language="spanish",
            name="tx_users_search",
        )

    async def create_user(self, user: dict) -> None:
        collection = self._collection
        await collection.insert_one(user)

    async def fetch_all_users(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find({"isDeleted": {"$ne": True}})

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_user_by_id(
        self, user_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": user_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_user_by_username(self, username: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"username": username, "isDeleted": {"$ne": True}}
        )

    async def fetch_user_by_email(self, email: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"email": email, "isDeleted": {"$ne": True}}
        )

    async def fetch_user_by_phone(self, phone: str) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"phone": phone, "isDeleted": {"$ne": True}}
        )

    async def search_users(self, query: str) -> list[dict[str, Any]]:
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

    async def update_user_by_id(
        self,
        user_id: str,
        user: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": user_id, "isDeleted": {"$ne": True}},
            {"$set": user},
            return_document=ReturnDocument.AFTER,
        )

        return result

    async def delete_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": user_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
