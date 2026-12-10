from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    InvoiceCancellationRequestsCollection,
)


class InvoiceCancellationRequestsDataSource:
    async def create_invoice_cancellation_request(
        self,
        invoice_cancellation_request: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any]:
        collection = InvoiceCancellationRequestsCollection.get_instance()
        await collection.create_invoice_cancellation_request(
            invoice_cancellation_request, session=session
        )
        return invoice_cancellation_request

    async def get_invoice_cancellation_requests(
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
        collection = InvoiceCancellationRequestsCollection.get_instance()
        return await collection.fetch_invoice_cancellation_requests(
            branch_id=branch_id,
            status=status,
            invoice_id=invoice_id,
            requested_by=requested_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )

    async def count_pending(self, branch_id: str | None = None) -> int:
        collection = InvoiceCancellationRequestsCollection.get_instance()
        return await collection.count_pending_invoice_cancellation_requests(
            branch_id=branch_id
        )

    async def has_pending_for_invoice(
        self, invoice_id: str, session: Any = None
    ) -> bool:
        collection = InvoiceCancellationRequestsCollection.get_instance()
        return await collection.has_pending_request_for_invoice(
            invoice_id, session=session
        )

    async def get_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = InvoiceCancellationRequestsCollection.get_instance()
        return await collection.fetch_invoice_cancellation_request_by_id(
            invoice_cancellation_request_id, session=session
        )

    async def update_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = InvoiceCancellationRequestsCollection.get_instance()
        return await collection.update_invoice_cancellation_request_by_id(
            invoice_cancellation_request_id, fields, session=session
        )

    async def delete_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = InvoiceCancellationRequestsCollection.get_instance()
        return await collection.delete_invoice_cancellation_request_by_id(
            invoice_cancellation_request_id, session=session
        )
