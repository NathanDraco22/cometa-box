from typing import Any

from pymongo import ReturnDocument

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


def _branch_filter(branch_id: str) -> dict[str, Any]:
    if branch_id == ORIGIN_BRANCH_ID:
        return {
            "$or": [
                {"branchId": ORIGIN_BRANCH_ID},
                {"branchId": {"$exists": False}},
            ]
        }
    return {"branchId": branch_id}


class AppointmentRequestsCollection(BaseMongoCollection):
    collection_name = "AppointmentRequests"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index(
            "id", unique=True, name="ux_appointment_requests_id"
        )
        await collection.create_index(
            "phone", name="ix_appointment_requests_phone"
        )
        await collection.create_index(
            "status", name="ix_appointment_requests_status"
        )
        await collection.create_index(
            [("branchId", 1), ("status", 1), ("createdAt", -1)],
            name="ix_appointment_requests_branch_status_created",
        )
        await collection.create_index(
            "preferredUserId",
            partialFilterExpression={"preferredUserId": {"$type": "string"}},
            name="ix_appointment_requests_preferred_user",
        )
        await collection.create_index(
            [
                ("requesterName", "text"),
                ("reason", "text"),
                ("phone", "text"),
                ("searchPrefixes", "text"),
            ],
            weights={
                "requesterName": 10,
                "reason": 8,
                "phone": 6,
                "searchPrefixes": 5,
            },
            default_language="spanish",
            name="tx_appointment_requests_search",
        )

    async def create_appointment_request(
        self, appointment_request: dict, session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(appointment_request, session=session)

    async def fetch_all_appointment_requests(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find({"isDeleted": {"$ne": True}})

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_appointment_requests(
        self,
        search: str | None = None,
        status: str | None = None,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}
        if status is not None:
            query["status"] = status
        if branch_id is not None:
            query.update(_branch_filter(branch_id))

        if search:
            pipeline: list[dict[str, Any]] = [
                {"$match": {"$text": {"$search": search}}},
                {"$addFields": {"score": {"$meta": "textScore"}}},
                {"$match": query},
                {"$sort": {"score": -1}},
            ]
            if offset:
                pipeline.append({"$skip": offset})
            if limit is not None:
                pipeline.append({"$limit": limit})
            cursor = await collection.aggregate(pipeline)
            result = await cursor.to_list(length=None)
            await cursor.close()
            return result

        cursor = collection.find(query).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def fetch_appointment_request_by_id(
        self, appointment_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": appointment_request_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def search_appointment_requests(
        self, query: str
    ) -> list[dict[str, Any]]:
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

    async def update_appointment_request_by_id(
        self,
        appointment_request_id: str,
        appointment_request: dict,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": appointment_request_id, "isDeleted": {"$ne": True}},
            {"$set": appointment_request},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        return result

    async def delete_appointment_request_by_id(
        self, appointment_request_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": appointment_request_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
