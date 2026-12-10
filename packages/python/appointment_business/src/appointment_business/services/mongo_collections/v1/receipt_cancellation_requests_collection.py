from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools

from ._branch_filter import apply_branch_filter


class ReceiptCancellationRequestsCollection(BaseMongoCollection):
    collection_name = "ReceiptCancellationRequests"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_indexes(
            [
                IndexModel(
                    [("id", 1)],
                    unique=True,
                    name="ux_receipt_cancellation_requests_id",
                ),
                IndexModel(
                    [("docNumber", 1)],
                    unique=True,
                    name="ux_receipt_cancellation_requests_doc_number",
                ),
                IndexModel(
                    [("branchId", 1), ("status", 1), ("createdAt", -1)],
                    name="ix_receipt_cancellation_requests_branch_status_created",
                ),
                IndexModel(
                    [("receiptId", 1), ("status", 1)],
                    name="ix_receipt_cancellation_requests_receipt_status",
                ),
                IndexModel(
                    [("requestedBy.id", 1)],
                    name="ix_receipt_cancellation_requests_requested_by",
                ),
            ]
        )

    @staticmethod
    def _build_filters(
        branch_id: str | None = None,
        status: str | None = None,
        receipt_id: str | None = None,
        requested_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        apply_branch_filter(query, branch_id)
        if status is not None:
            query["status"] = status
        if receipt_id is not None:
            query["receiptId"] = receipt_id
        if requested_by is not None:
            query["requestedBy.id"] = requested_by

        if start_date is not None or end_date is not None:
            date_query: dict[str, int] = {}
            if start_date is not None:
                date_query["$gte"] = start_date
            if end_date is not None:
                date_query["$lte"] = end_date
            query["createdAt"] = date_query

        return query

    async def create_receipt_cancellation_request(
        self,
        receipt_cancellation_request: dict[str, Any],
        session: Any = None,
    ) -> None:
        collection = self._collection
        await collection.insert_one(
            receipt_cancellation_request, session=session
        )

    async def fetch_receipt_cancellation_requests(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        receipt_id: str | None = None,
        requested_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            status=status,
            receipt_id=receipt_id,
            requested_by=requested_by,
            start_date=start_date,
            end_date=end_date,
        )

        cursor = collection.find(query).sort("createdAt", -1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def count_pending(self, branch_id: str | None = None) -> int:
        collection = self._collection
        query = self._build_filters(branch_id=branch_id, status="pending")
        return await collection.count_documents(query)

    async def fetch_pending_by_receipt_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {
                "receiptId": receipt_id,
                "status": "pending",
                "isDeleted": {"$ne": True},
            },
            session=session,
        )

    async def fetch_receipt_cancellation_request_by_id(
        self, receipt_cancellation_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {
                "id": receipt_cancellation_request_id,
                "isDeleted": {"$ne": True},
            },
            session=session,
        )

    async def update_receipt_cancellation_request_by_id(
        self,
        receipt_cancellation_request_id: str,
        updates: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {
                "id": receipt_cancellation_request_id,
                "isDeleted": {"$ne": True},
            },
            {"$set": updates},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def delete_receipt_cancellation_request_by_id(
        self, receipt_cancellation_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        now = TimeTools.get_now_in_milliseconds()
        return await collection.find_one_and_update(
            {
                "id": receipt_cancellation_request_id,
                "isDeleted": {"$ne": True},
            },
            {"$set": {"isDeleted": True, "updatedAt": now}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
