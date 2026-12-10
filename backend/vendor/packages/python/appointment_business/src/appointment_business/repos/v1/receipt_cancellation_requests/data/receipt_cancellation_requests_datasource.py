from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    ReceiptCancellationRequestsCollection,
)


class ReceiptCancellationRequestsDataSource:
    async def create_receipt_cancellation_request(
        self,
        receipt_cancellation_request: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any]:
        collection = ReceiptCancellationRequestsCollection.get_instance()
        await collection.create_receipt_cancellation_request(
            receipt_cancellation_request, session=session
        )
        return receipt_cancellation_request

    async def get_receipt_cancellation_requests(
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
        collection = ReceiptCancellationRequestsCollection.get_instance()
        return await collection.fetch_receipt_cancellation_requests(
            branch_id=branch_id,
            status=status,
            receipt_id=receipt_id,
            requested_by=requested_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )

    async def count_pending(self, branch_id: str | None = None) -> int:
        collection = ReceiptCancellationRequestsCollection.get_instance()
        return await collection.count_pending(branch_id=branch_id)

    async def get_pending_by_receipt_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ReceiptCancellationRequestsCollection.get_instance()
        return await collection.fetch_pending_by_receipt_id(
            receipt_id, session=session
        )

    async def get_receipt_cancellation_request_by_id(
        self, receipt_cancellation_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ReceiptCancellationRequestsCollection.get_instance()
        return await collection.fetch_receipt_cancellation_request_by_id(
            receipt_cancellation_request_id, session=session
        )

    async def update_receipt_cancellation_request_by_id(
        self,
        receipt_cancellation_request_id: str,
        updates: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = ReceiptCancellationRequestsCollection.get_instance()
        return await collection.update_receipt_cancellation_request_by_id(
            receipt_cancellation_request_id, updates, session=session
        )

    async def delete_receipt_cancellation_request_by_id(
        self, receipt_cancellation_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ReceiptCancellationRequestsCollection.get_instance()
        return await collection.delete_receipt_cancellation_request_by_id(
            receipt_cancellation_request_id, session=session
        )
