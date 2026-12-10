from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    ReceiptsCollection,
)


class ReceiptsDataSource:
    async def create_receipt(
        self, receipt: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = ReceiptsCollection.get_instance()
        await collection.create_receipt(receipt, session=session)
        return receipt

    async def get_receipt_by_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ReceiptsCollection.get_instance()
        return await collection.fetch_receipt_by_id(
            receipt_id, session=session
        )

    async def get_receipt_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ReceiptsCollection.get_instance()
        return await collection.fetch_receipt_by_doc_number(
            doc_number, session=session
        )

    async def get_receipts(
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
        collection = ReceiptsCollection.get_instance()
        return await collection.fetch_paginated_receipts(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )

    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        collection = ReceiptsCollection.get_instance()
        return await collection.fetch_receipts_by_invoice(
            invoice_id, session=session
        )

    async def update_receipt_by_id(
        self,
        receipt_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = ReceiptsCollection.get_instance()
        return await collection.update_receipt_by_id(
            receipt_id, data, session=session
        )

    async def cancel_receipt_by_id(
        self,
        receipt_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> dict[str, Any] | None:
        collection = ReceiptsCollection.get_instance()
        return await collection.cancel_receipt_by_id(
            receipt_id,
            cancelled_by,
            reason,
            session=session,
            cancellation_request_id=cancellation_request_id,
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
        collection = ReceiptsCollection.get_instance()
        return await collection.get_totals(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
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
        collection = ReceiptsCollection.get_instance()
        return await collection.get_totals_by_payment_method(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )

    async def cancel_mixed_receipts_for_invoice(
        self,
        invoice_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> int:
        collection = ReceiptsCollection.get_instance()
        return await collection.cancel_mixed_receipts_for_invoice(
            invoice_id,
            cancelled_by,
            reason,
            session=session,
            cancellation_request_id=cancellation_request_id,
        )
