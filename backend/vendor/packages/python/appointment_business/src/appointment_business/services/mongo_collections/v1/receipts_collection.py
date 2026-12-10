from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools

from ._branch_filter import apply_branch_filter


class ReceiptsCollection(BaseMongoCollection):
    collection_name = "Receipts"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_indexes(
            [
                IndexModel([("id", 1)], unique=True, name="ux_receipts_id"),
                IndexModel(
                    [("docNumber", 1)],
                    unique=True,
                    name="ux_receipts_doc_number",
                ),
                IndexModel(
                    [("clientId", 1), ("createdAt", -1)],
                    name="ix_receipts_client_created",
                ),
                IndexModel(
                    [("appliedInvoices.invoiceId", 1)],
                    name="ix_receipts_invoice",
                ),
                IndexModel([("createdBy.id", 1)], name="ix_receipts_created_by"),
                IndexModel(
                    [("paymentMethod", 1)], name="ix_receipts_payment_method"
                ),
                IndexModel(
                    [("isMixedPayment", 1)],
                    name="ix_receipts_is_mixed_payment",
                ),
                IndexModel(
                    [("createdAt", -1)], name="ix_receipts_created_at"
                ),
                IndexModel(
                    [("branchId", 1), ("createdAt", -1)],
                    name="ix_receipts_branch_created",
                ),
            ]
        )

    @staticmethod
    def _build_filters(
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        apply_branch_filter(query, branch_id)
        if client_id is not None:
            query["clientId"] = client_id
        if payment_method is not None:
            query["paymentMethod"] = payment_method
        if is_mixed_payment is not None:
            query["isMixedPayment"] = is_mixed_payment

        if start_date is not None or end_date is not None:
            date_query: dict[str, int] = {}
            if start_date is not None:
                date_query["$gte"] = start_date
            if end_date is not None:
                date_query["$lte"] = end_date
            query["createdAt"] = date_query

        if exclude_cancelled:
            query["cancelledAt"] = None

        return query

    async def create_receipt(
        self, receipt: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(receipt, session=session)

    async def fetch_receipt_by_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": receipt_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_receipt_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"docNumber": doc_number, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_paginated_receipts(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )

        cursor = collection.find(query).sort("createdAt", -1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find(
            {
                "appliedInvoices.invoiceId": invoice_id,
                "isDeleted": {"$ne": True},
            },
            session=session,
        ).sort("createdAt", -1)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def update_receipt_by_id(
        self,
        receipt_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {"id": receipt_id, "isDeleted": {"$ne": True}},
            {"$set": data},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def cancel_receipt_by_id(
        self,
        receipt_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        now = TimeTools.get_now_in_milliseconds()
        updates: dict[str, Any] = {
            "isDeleted": True,
            "deletedAt": now,
            "cancelledAt": now,
            "cancelledBy": cancelled_by,
            "cancellationReason": reason,
            "updatedAt": now,
        }
        if cancellation_request_id is not None:
            updates["cancellationRequestId"] = cancellation_request_id

        return await collection.find_one_and_update(
            {"id": receipt_id, "isDeleted": {"$ne": True}},
            {"$set": updates},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def get_totals(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ):
        from appointment_business.repos.v1.receipts.models.receipt_totals import (
            ReceiptTotals,
        )

        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )

        cursor = collection.find(query, {"total": 1})
        documents = await cursor.to_list(length=None)
        await cursor.close()

        return ReceiptTotals(
            count=len(documents),
            total=sum(document.get("total", 0) for document in documents),
        )

    async def get_totals_by_payment_method(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ):
        from appointment_business.repos.v1.receipts.models.receipt_totals import (
            ReceiptPaymentMethodTotal,
        )

        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )

        cursor = collection.find(query, {"paymentMethod": 1, "total": 1})
        documents = await cursor.to_list(length=None)
        await cursor.close()

        grouped: dict[str, ReceiptPaymentMethodTotal] = {}
        for document in documents:
            method = document.get("paymentMethod") or "other"
            current = grouped.get(method)
            if current is None:
                grouped[method] = ReceiptPaymentMethodTotal(
                    paymentMethod=method,
                    count=1,
                    total=document.get("total", 0),
                )
                continue
            grouped[method] = ReceiptPaymentMethodTotal(
                paymentMethod=method,
                count=current.count + 1,
                total=current.total + document.get("total", 0),
            )

        return sorted(
            grouped.values(),
            key=lambda item: item.paymentMethod,
        )

    async def cancel_mixed_receipts_for_invoice(
        self,
        invoice_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> int:
        collection = self._collection
        now = TimeTools.get_now_in_milliseconds()
        updates: dict[str, Any] = {
            "isDeleted": True,
            "deletedAt": now,
            "cancelledAt": now,
            "cancelledBy": cancelled_by,
            "cancellationReason": reason,
            "updatedAt": now,
        }
        if cancellation_request_id is not None:
            updates["cancellationRequestId"] = cancellation_request_id

        result = await collection.update_many(
            {
                "appliedInvoices.invoiceId": invoice_id,
                "isMixedPayment": True,
                "isDeleted": {"$ne": True},
            },
            {"$set": updates},
            session=session,
        )

        return result.modified_count
