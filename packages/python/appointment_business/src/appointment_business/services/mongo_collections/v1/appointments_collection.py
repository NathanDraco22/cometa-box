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


class AppointmentsCollection(BaseMongoCollection):
    collection_name = "Appointments"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index("id", unique=True, name="ux_appointments_id")
        await collection.create_index(
            [("assignedUserId", 1), ("startAt", 1), ("endAt", 1)],
            name="ix_appointments_assignee_range",
        )
        await collection.create_index(
            [("clientId", 1), ("startAt", 1)], name="ix_appointments_client_range"
        )
        await collection.create_index("startAt", name="ix_appointments_start_at")
        await collection.create_index("status", name="ix_appointments_status")
        await collection.create_index(
            [("branchId", 1), ("startAt", 1)],
            name="ix_appointments_branch_start",
        )
        await collection.create_index(
            [("branchId", 1), ("assignedUserId", 1), ("startAt", 1)],
            name="ix_appointments_branch_assignee_start",
        )
        await collection.create_index(
            "recurrenceSeriesId",
            partialFilterExpression={"recurrenceSeriesId": {"$type": "string"}},
            name="ix_appointments_recurrence_series",
        )
        await collection.create_index(
            [
                ("title", "text"),
                ("reason", "text"),
                ("clientName", "text"),
                ("clientPhone", "text"),
                ("searchPrefixes", "text"),
            ],
            weights={
                "title": 10,
                "reason": 8,
                "clientName": 8,
                "clientPhone": 6,
                "searchPrefixes": 5,
            },
            default_language="spanish",
            name="tx_appointments_search",
        )

    async def create_appointment(
        self, appointment: dict, session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(appointment, session=session)

    async def fetch_all_appointments(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find({"isDeleted": {"$ne": True}})

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": appointment_id, "isDeleted": {"$ne": True}}
        )

    async def fetch_appointments_for_overlap(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        """Active appointments for an assignee that may collide with a range.

        Non-recurring documents are filtered by the ``[start, end)`` overlap
        condition. Recurring series are always fetched (their occurrences must
        be expanded in Python) as long as they start before ``end_ms``.
        """
        collection = self._collection
        query = {
            "isDeleted": {"$ne": True},
            "assignedUserId": assigned_user_id,
            "status": {"$in": ["scheduled", "confirmed"]},
            "$or": [
                {"startAt": {"$lt": end_ms}, "endAt": {"$gt": start_ms}},
                {
                    "rrule": {"$type": "string"},
                    "startAt": {"$lte": end_ms},
                },
            ],
        }
        cursor = collection.find(query, session=session)
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def fetch_appointments_in_range(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str | None = None,
        status: str | None = None,
        search: str | None = None,
        branch_id: str | None = None,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        collection = self._collection

        query: dict[str, Any] = {"isDeleted": {"$ne": True}}
        if assigned_user_id is not None:
            query["assignedUserId"] = assigned_user_id
        if status is not None:
            query["status"] = status

        range_or = [
            {"startAt": {"$lt": end_ms}, "endAt": {"$gt": start_ms}},
            # A recurring series may have started before the window and still
            # produce occurrences inside it.
            {"rrule": {"$type": "string"}, "startAt": {"$lte": end_ms}},
        ]
        if branch_id is not None:
            branch_condition = _branch_filter(branch_id)
            if "$or" in branch_condition:
                query["$and"] = [{"$or": range_or}, branch_condition]
            else:
                query["branchId"] = branch_condition["branchId"]
                query["$or"] = range_or
        else:
            query["$or"] = range_or

        if search:
            pipeline = [
                {"$match": {"$text": {"$search": search}}},
                {"$addFields": {"score": {"$meta": "textScore"}}},
                {"$match": query},
                {"$sort": {"score": -1}},
            ]
            cursor = await collection.aggregate(pipeline, session=session)
            result = await cursor.to_list(length=None)
            await cursor.close()
            return result

        cursor = collection.find(query, session=session)
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def search_appointments(self, query: str) -> list[dict[str, Any]]:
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

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: dict,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": appointment_id, "isDeleted": {"$ne": True}},
            {"$set": appointment},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        return result

    async def delete_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": appointment_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
