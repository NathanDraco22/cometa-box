from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools

from ._branch_filter import apply_branch_filter


class DevolutionsCollection(BaseMongoCollection):
    collection_name = "Devolutions"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_indexes(
            [
                IndexModel(
                    [("id", 1)], unique=True, name="ux_devolutions_id"
                ),
                IndexModel(
                    [("docNumber", 1)],
                    unique=True,
                    name="ux_devolutions_doc_number",
                ),
                IndexModel(
                    [("originalInvoiceId", 1)],
                    name="ix_devolutions_original_invoice",
                ),
                IndexModel(
                    [("clientId", 1), ("createdAt", -1)],
                    name="ix_devolutions_client_created",
                ),
                IndexModel(
                    [("status", 1)], name="ix_devolutions_status"
                ),
                IndexModel(
                    [("createdBy.id", 1)],
                    name="ix_devolutions_created_by",
                ),
                IndexModel(
                    [("createdAt", -1)],
                    name="ix_devolutions_created_at",
                ),
                IndexModel(
                    [("branchId", 1), ("createdAt", -1)],
                    name="ix_devolutions_branch_created",
                ),
            ]
        )

    async def create_devolution(
        self, devolution: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(devolution, session=session)

    async def fetch_devolution_by_id(
        self, devolution_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": devolution_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_devolution_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"docNumber": doc_number, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_paginated_devolutions(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        original_invoice_id: str | None = None,
        status: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        apply_branch_filter(query, branch_id)
        if status is not None:
            query["status"] = status
        elif exclude_cancelled:
            query["status"] = {"$ne": "cancelled"}

        if client_id is not None:
            query["clientId"] = client_id
        if original_invoice_id is not None:
            query["originalInvoiceId"] = original_invoice_id

        if start_date is not None or end_date is not None:
            date_query: dict[str, int] = {}
            if start_date is not None:
                date_query["$gte"] = start_date
            if end_date is not None:
                date_query["$lte"] = end_date
            query["createdAt"] = date_query

        cursor = collection.find(query).sort("createdAt", -1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = (
            collection.find(
                {
                    "originalInvoiceId": invoice_id,
                    "isDeleted": {"$ne": True},
                },
                session=session,
            )
            .sort("createdAt", 1)
        )

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_completed_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = (
            collection.find(
                {
                    "originalInvoiceId": invoice_id,
                    "status": "completed",
                    "isDeleted": {"$ne": True},
                },
                session=session,
            )
            .sort("createdAt", 1)
        )

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def update_devolution_by_id(
        self,
        devolution_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": devolution_id, "isDeleted": {"$ne": True}},
            {"$set": data},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        return result

    async def delete_devolution_by_id(
        self, devolution_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": devolution_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
