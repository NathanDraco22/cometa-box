from typing import Any

from onion_auth import CounterManager

from appointment_business.core.branches import BranchResolver
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.receipt_cancellation_requests_datasource import (
    ReceiptCancellationRequestsDataSource,
)
from .models.receipt_cancellation_request_model import (
    BaseReceiptCancellationRequest,
    CancellationRequestStatus,
    ReceiptCancellationRequestInDb,
)


class ReceiptCancellationRequestsRepository:
    _instance: "ReceiptCancellationRequestsRepository | None" = None

    def __init__(
        self,
        receipt_cancellation_requests_ds: ReceiptCancellationRequestsDataSource,
        counters_repo: CountersRepository | None = None,
        branch_resolver: BranchResolver | None = None,
    ) -> None:
        self.receipt_cancellation_requests_ds = receipt_cancellation_requests_ds
        self.counters_repo = (
            counters_repo
            if counters_repo is not None
            else CountersRepository.get_instance()
        )
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    async def _validate_branch_query(self, branch_id: str | None) -> None:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)

    @classmethod
    def get_instance(cls) -> "ReceiptCancellationRequestsRepository":
        if cls._instance is None:
            cls._instance = cls(ReceiptCancellationRequestsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(
        doc_number: str,
        receipt_doc_number: str,
        client_full_name: str,
        client_phone: str,
        requested_by_name: str,
    ) -> list[str]:
        return SearchTools.generate_prefixes(
            doc_number,
            receipt_doc_number,
            client_full_name,
            client_phone,
            requested_by_name,
        )

    async def next_doc_number(self, session: Any = None) -> str:
        return await CounterManager(self.counters_repo).next_number(
            "receipt_cancellation_requests",
            prefix="ANR-",
            width=6,
            session=session,
        )

    async def create_receipt_cancellation_request(
        self,
        request: BaseReceiptCancellationRequest,
        session: Any = None,
    ) -> ReceiptCancellationRequestInDb:
        branch_id = await self.branch_resolver.resolve(request.branchId)
        doc_number = (
            request.docNumber
            if request.docNumber
            else await self.next_doc_number(session=session)
        )
        now = TimeTools.get_now_in_milliseconds()
        data = request.model_dump()
        data["docNumber"] = doc_number
        data["branchId"] = branch_id

        new_request = ReceiptCancellationRequestInDb(
            id=UuidTool.generate_uuid(),
            status="pending",
            searchPrefixes=self._build_search_prefixes(
                doc_number,
                request.receiptDocNumber,
                request.clientInfo.fullName,
                request.clientInfo.phone,
                request.requestedBy.fullName,
            ),
            createdAt=now,
            updatedAt=None,
            **data,
        )
        await (
            self.receipt_cancellation_requests_ds.create_receipt_cancellation_request(
                new_request.model_dump(), session=session
            )
        )
        return new_request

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
    ) -> list[ReceiptCancellationRequestInDb]:
        await self._validate_branch_query(branch_id)
        results = await (
            self.receipt_cancellation_requests_ds.get_receipt_cancellation_requests(
                branch_id=branch_id,
                status=status,
                receipt_id=receipt_id,
                requested_by=requested_by,
                start_date=start_date,
                end_date=end_date,
                limit=limit,
                offset=offset,
            )
        )
        return [
            ReceiptCancellationRequestInDb.model_validate(result)
            for result in results
        ]

    async def count_pending(self, branch_id: str | None = None) -> int:
        await self._validate_branch_query(branch_id)
        return await self.receipt_cancellation_requests_ds.count_pending(
            branch_id=branch_id
        )

    async def has_pending_for_receipt(
        self, receipt_id: str, session: Any = None
    ) -> bool:
        pending = (
            await self.receipt_cancellation_requests_ds.get_pending_by_receipt_id(
                receipt_id, session=session
            )
        )
        return pending is not None

    async def get_receipt_cancellation_request_by_id(
        self,
        receipt_cancellation_request_id: str,
        session: Any = None,
    ) -> ReceiptCancellationRequestInDb | None:
        result = await (
            self.receipt_cancellation_requests_ds.get_receipt_cancellation_request_by_id(
                receipt_cancellation_request_id, session=session
            )
        )
        if result is None:
            return None
        return ReceiptCancellationRequestInDb.model_validate(result)

    async def update_status(
        self,
        receipt_cancellation_request_id: str,
        *,
        status: CancellationRequestStatus,
        reviewed_by: UserInfo | None = None,
        reviewed_at: int | None = None,
        review_notes: str | None = None,
        session: Any = None,
    ) -> ReceiptCancellationRequestInDb | None:
        existing = await self.get_receipt_cancellation_request_by_id(
            receipt_cancellation_request_id, session=session
        )
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)

        now = TimeTools.get_now_in_milliseconds()
        updates: dict[str, Any] = {
            "status": status,
            "updatedAt": now,
        }
        if reviewed_by is not None:
            updates["reviewedBy"] = reviewed_by.model_dump()
        if reviewed_at is not None:
            updates["reviewedAt"] = reviewed_at
        if review_notes is not None:
            updates["reviewNotes"] = review_notes

        result = await (
            self.receipt_cancellation_requests_ds.update_receipt_cancellation_request_by_id(
                receipt_cancellation_request_id, updates, session=session
            )
        )
        if result is None:
            return None
        return ReceiptCancellationRequestInDb.model_validate(result)
