from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools

from ._branch_filter import apply_branch_filter


class InvoiceCancellationRequestsCollection(BaseMongoCollection):
    collection_name = "InvoiceCancellationRequests"

    @staticmethod
    def _build_filters(
        branch_id: str | None = None,
        status: str | None = None,
        invoice_id: str | None = None,
        requested_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        apply_branch_filter(query, branch_id)
        if status is not None:
            query["status"] = status
        if invoice_id is not None:
            query["invoiceId"] = invoice_id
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

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_indexes(
            [
                IndexModel(
                    [("id", 1)],
                    unique=True,
                    name="ux_invoice_cancellation_requests_id",
                ),
                IndexModel(
                    [("docNumber", 1)],
                    unique=True,
                    name="ux_invoice_cancellation_requests_doc_number",
                ),
                IndexModel(
                    [("branchId", 1), ("status", 1), ("createdAt", -1)],
                    name="ix_invoice_cancellation_requests_branch_status_created",
                ),
                IndexModel(
                    [("invoiceId", 1), ("status", 1)],
                    name="ix_invoice_cancellation_requests_invoice_status",
                ),
                IndexModel(
                    [("requestedBy.id", 1)],
                    name="ix_invoice_cancellation_requests_requested_by",
                ),
            ]
        )

    async def create_invoice_cancellation_request(
        self,
        invoice_cancellation_request: dict[str, Any],
        session: Any = None,
    ) -> None:
        collection = self._collection
        await collection.insert_one(
            invoice_cancellation_request, session=session
        )

    async def fetch_invoice_cancellation_requests(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        invoice_id: str | None = None,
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
            invoice_id=invoice_id,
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

    async def count_pending_invoice_cancellation_requests(
        self,
        branch_id: str | None = None,
    ) -> int:
        collection = self._collection
        query = self._build_filters(branch_id=branch_id, status="pending")
        return await collection.count_documents(query)

    async def has_pending_request_for_invoice(
        self,
        invoice_id: str,
        session: Any = None,
    ) -> bool:
        collection = self._collection
        doc = await collection.find_one(
            {
                "invoiceId": invoice_id,
                "status": "pending",
                "isDeleted": {"$ne": True},
            },
            {"_id": 1},
            session=session,
        )
        return doc is not None

    async def fetch_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {
                "id": invoice_cancellation_request_id,
                "isDeleted": {"$ne": True},
            },
            session=session,
        )

    async def update_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {
                "id": invoice_cancellation_request_id,
                "isDeleted": {"$ne": True},
            },
            {"$set": fields},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def delete_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        now_ms = TimeTools.get_now_in_milliseconds()
        return await collection.find_one_and_update(
            {
                "id": invoice_cancellation_request_id,
                "isDeleted": {"$ne": True},
            },
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": now_ms,
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session,
        )
