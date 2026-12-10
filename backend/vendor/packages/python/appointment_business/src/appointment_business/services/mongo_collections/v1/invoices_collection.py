from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools

from ._branch_filter import apply_branch_filter


class InvoicesCollection(BaseMongoCollection):
    collection_name = "Invoices"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_indexes(
            [
                IndexModel([("id", 1)], unique=True, name="ux_invoices_id"),
                IndexModel(
                    [("docNumber", 1)],
                    unique=True,
                    name="ux_invoices_doc_number",
                ),
                IndexModel([("status", 1)], name="ix_invoices_status"),
                IndexModel(
                    [("financialStatus", 1)],
                    name="ix_invoices_financial_status",
                ),
                IndexModel(
                    [("clientId", 1), ("status", 1), ("createdAt", -1)],
                    name="ix_invoices_client_status_created",
                ),
                IndexModel(
                    [
                        ("clientId", 1),
                        ("financialStatus", 1),
                        ("createdAt", -1),
                    ],
                    name="ix_invoices_client_financial_created",
                ),
                IndexModel(
                    [("appointmentId", 1)],
                    partialFilterExpression={
                        "appointmentId": {"$type": "string"}
                    },
                    name="ix_invoices_appointment",
                ),
                IndexModel(
                    [("paymentType", 1)], name="ix_invoices_payment_type"
                ),
                IndexModel(
                    [("saleItems.product.id", 1)],
                    name="ix_invoices_product_id",
                ),
                IndexModel(
                    [("createdAt", -1)], name="ix_invoices_created_at"
                ),
                IndexModel(
                    [("branchId", 1), ("createdAt", -1)],
                    name="ix_invoices_branch_created",
                ),
                IndexModel(
                    [("branchId", 1), ("status", 1), ("createdAt", -1)],
                    name="ix_invoices_branch_status_created",
                ),
                IndexModel(
                    [("branchId", 1), ("saleItems.product.id", 1)],
                    name="ix_invoices_branch_product",
                ),
                IndexModel([("paidAt", -1)], name="ix_invoices_paid_at"),
                IndexModel([("createdBy.id", 1)], name="ix_invoices_created_by"),
                IndexModel(
                    [("searchPrefixes", "text")],
                    name="TextSearchIndex",
                ),
            ]
        )

    async def create_invoice(
        self, invoice: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(invoice, session=session)

    async def fetch_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": invoice_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_invoice_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"docNumber": doc_number, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_paginated_invoices(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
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

        if financial_status is not None:
            query["financialStatus"] = financial_status
        if client_id is not None:
            query["clientId"] = client_id
        if appointment_id is not None:
            query["appointmentId"] = appointment_id
        if payment_type is not None:
            query["paymentType"] = payment_type

        date_field = "paidAt" if by_paid_at else "createdAt"
        if start_date is not None or end_date is not None:
            date_query: dict[str, int] = {}
            if start_date is not None:
                date_query["$gte"] = start_date
            if end_date is not None:
                date_query["$lte"] = end_date
            query[date_field] = date_query

        cursor = collection.find(query).sort("createdAt", -1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    @staticmethod
    def _build_report_filters(
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        apply_branch_filter(query, branch_id)
        if status is not None:
            query["status"] = status
        elif exclude_cancelled:
            query["status"] = {"$ne": "cancelled"}

        if financial_status is not None:
            query["financialStatus"] = financial_status
        if client_id is not None:
            query["clientId"] = client_id
        if appointment_id is not None:
            query["appointmentId"] = appointment_id
        if payment_type is not None:
            query["paymentType"] = payment_type

        date_field = "paidAt" if by_paid_at else "createdAt"
        if start_date is not None or end_date is not None:
            date_query: dict[str, int] = {}
            if start_date is not None:
                date_query["$gte"] = start_date
            if end_date is not None:
                date_query["$lte"] = end_date
            query[date_field] = date_query

        return query

    async def fetch_totals(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ):
        from appointment_business.repos.v1.invoices.models.invoice_totals_model import (
            InvoiceTotals,
        )

        collection = self._collection
        query = self._build_report_filters(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )

        cursor = await collection.aggregate(
            [
                {"$match": query},
                {
                    "$group": {
                        "_id": None,
                        "count": {"$sum": 1},
                        "total": {"$sum": "$total"},
                        "totalCost": {"$sum": "$totalCost"},
                        "amountPaid": {"$sum": "$amountPaid"},
                        "totalRemaining": {
                            "$sum": {
                                "$max": [
                                    0,
                                    {
                                        "$subtract": [
                                            "$total",
                                            "$amountPaid",
                                        ]
                                    },
                                ]
                            }
                        },
                    }
                },
            ]
        )
        results = await cursor.to_list(length=None)
        await cursor.close()

        if not results:
            return InvoiceTotals()

        document = results[0]
        return InvoiceTotals(
            count=document.get("count", 0),
            total=document.get("total", 0),
            totalCost=document.get("totalCost", 0),
            amountPaid=document.get("amountPaid", 0),
            totalRemaining=document.get("totalRemaining", 0),
        )

    async def fetch_totals_by_payment_type(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ):
        from appointment_business.repos.v1.invoices.models.invoice_totals_model import (
            InvoicePaymentTypeTotal,
        )

        collection = self._collection
        query = self._build_report_filters(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )

        cursor = await collection.aggregate(
            [
                {"$match": query},
                {
                    "$group": {
                        "_id": "$paymentType",
                        "count": {"$sum": 1},
                        "total": {"$sum": "$total"},
                    }
                },
                {"$sort": {"_id": 1}},
            ]
        )
        results = await cursor.to_list(length=None)
        await cursor.close()

        return [
            InvoicePaymentTypeTotal(
                paymentType=document.get("_id") or "other",
                count=document.get("count", 0),
                total=document.get("total", 0),
            )
            for document in results
        ]

    async def fetch_product_sales(
        self, limit: int = 50, branch_id: str | None = None
    ):
        from appointment_business.repos.v1.invoices.models.invoice_totals_model import (
            ProductSalesSummary,
        )

        collection = self._collection
        match_query: dict[str, Any] = {
            "isDeleted": {"$ne": True},
            "status": "completed",
        }
        apply_branch_filter(match_query, branch_id)

        cursor = await collection.aggregate(
            [
                {"$match": match_query},
                {"$unwind": "$saleItems"},
                {
                    "$group": {
                        "_id": {
                            "productId": "$saleItems.product.id",
                            "name": "$saleItems.product.name",
                        },
                        "quantity": {"$sum": "$saleItems.quantity"},
                        "total": {"$sum": "$saleItems.total"},
                        "totalCost": {
                            "$sum": {
                                "$multiply": [
                                    "$saleItems.cost",
                                    "$saleItems.quantity",
                                ]
                            }
                        },
                    }
                },
                {"$sort": {"total": -1}},
                {"$limit": limit},
            ]
        )
        results = await cursor.to_list(length=None)
        await cursor.close()

        return [
            ProductSalesSummary(
                productId=document["_id"].get("productId") or "",
                name=document["_id"].get("name") or "",
                quantity=document.get("quantity", 0),
                total=document.get("total", 0),
                totalCost=document.get("totalCost", 0),
            )
            for document in results
        ]

    async def fetch_invoices_by_product(
        self,
        product_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query: dict[str, Any] = {
            "saleItems.product.id": product_id,
            "isDeleted": {"$ne": True},
        }
        apply_branch_filter(query, branch_id)
        cursor = (
            collection.find(query)
            .sort("createdAt", -1)
            .skip(offset)
        )
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_product_sales_total(
        self, product_id: str, branch_id: str | None = None
    ):
        from appointment_business.repos.v1.invoices.models.invoice_totals_model import (
            ProductSalesTotal,
        )

        collection = self._collection
        match_query: dict[str, Any] = {
            "isDeleted": {"$ne": True},
            "status": "completed",
            "saleItems.product.id": product_id,
        }
        apply_branch_filter(match_query, branch_id)

        cursor = await collection.aggregate(
            [
                {"$match": match_query},
                {"$unwind": "$saleItems"},
                {
                    "$match": {
                        "saleItems.product.id": product_id,
                    }
                },
                {
                    "$group": {
                        "_id": {
                            "productId": "$saleItems.product.id",
                            "name": "$saleItems.product.name",
                        },
                        "quantity": {"$sum": "$saleItems.quantity"},
                        "total": {"$sum": "$saleItems.total"},
                        "totalCost": {
                            "$sum": {
                                "$multiply": [
                                    "$saleItems.cost",
                                    "$saleItems.quantity",
                                ]
                            }
                        },
                    }
                },
            ]
        )
        results = await cursor.to_list(length=None)
        await cursor.close()

        if not results:
            return ProductSalesTotal(productId=product_id)

        document = results[0]
        return ProductSalesTotal(
            productId=document["_id"].get("productId") or product_id,
            name=document["_id"].get("name") or "",
            quantity=document.get("quantity", 0),
            total=document.get("total", 0),
            totalCost=document.get("totalCost", 0),
        )

    async def fetch_invoices_by_client(
        self,
        client_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = (
            collection.find({"clientId": client_id, "isDeleted": {"$ne": True}})
            .sort("createdAt", -1)
            .skip(offset)
        )
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_pending_invoices_by_client(
        self,
        client_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query: dict[str, Any] = {
            "clientId": client_id,
            "status": "completed",
            "financialStatus": {"$in": ["pending", "partiallyPaid"]},
            "isDeleted": {"$ne": True},
        }
        apply_branch_filter(query, branch_id)
        cursor = (
            collection.find(query)
            .sort("createdAt", -1)
            .skip(offset)
        )
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def update_invoice_by_id(
        self,
        invoice_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": invoice_id, "isDeleted": {"$ne": True}},
            {"$set": data},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        return result

    async def delete_invoice_by_id(
        self, invoice_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": invoice_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
