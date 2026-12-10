from typing import Any

from onion_auth import CounterManager

from appointment_business.core.branches import BranchResolver
from appointment_business.repos.v1.counters import CountersRepository

from .data.invoice_cancellation_requests_datasource import (
    InvoiceCancellationRequestsDataSource,
)
from .models.invoice_cancellation_request_model import (
    InvoiceCancellationRequestInDb,
)


class InvoiceCancellationRequestsRepository:
    _instance: "InvoiceCancellationRequestsRepository | None" = None

    def __init__(
        self,
        invoice_cancellation_requests_ds: InvoiceCancellationRequestsDataSource,
        counters_repo: CountersRepository | None = None,
        branch_resolver: BranchResolver | None = None,
    ) -> None:
        self.invoice_cancellation_requests_ds = invoice_cancellation_requests_ds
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
    def get_instance(cls) -> "InvoiceCancellationRequestsRepository":
        if cls._instance is None:
            cls._instance = cls(InvoiceCancellationRequestsDataSource())
        return cls._instance

    async def next_doc_number(self, session: Any = None) -> str:
        return await CounterManager(self.counters_repo).next_number(
            "invoice_cancellation_requests",
            prefix="ANF-",
            width=6,
            session=session,
        )

    async def save_request(
        self,
        request_doc: InvoiceCancellationRequestInDb,
        session: Any = None,
    ) -> InvoiceCancellationRequestInDb:
        branch_id = await self.branch_resolver.resolve(request_doc.branchId)
        request_doc = request_doc.model_copy(update={"branchId": branch_id})
        await (
            self.invoice_cancellation_requests_ds.create_invoice_cancellation_request(
                request_doc.model_dump(), session=session
            )
        )
        return request_doc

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
    ) -> list[InvoiceCancellationRequestInDb]:
        await self._validate_branch_query(branch_id)
        results = await (
            self.invoice_cancellation_requests_ds.get_invoice_cancellation_requests(
                branch_id=branch_id,
                status=status,
                invoice_id=invoice_id,
                requested_by=requested_by,
                start_date=start_date,
                end_date=end_date,
                limit=limit,
                offset=offset,
            )
        )
        return [
            InvoiceCancellationRequestInDb.model_validate(item)
            for item in results
        ]

    async def count_pending(self, branch_id: str | None = None) -> int:
        await self._validate_branch_query(branch_id)
        return await self.invoice_cancellation_requests_ds.count_pending(
            branch_id=branch_id
        )

    async def has_pending_for_invoice(
        self, invoice_id: str, session: Any = None
    ) -> bool:
        return await (
            self.invoice_cancellation_requests_ds.has_pending_for_invoice(
                invoice_id, session=session
            )
        )

    async def get_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        session: Any = None,
    ) -> InvoiceCancellationRequestInDb | None:
        result = await (
            self.invoice_cancellation_requests_ds.get_invoice_cancellation_request_by_id(
                invoice_cancellation_request_id, session=session
            )
        )
        if result is None:
            return None
        return InvoiceCancellationRequestInDb.model_validate(result)

    async def update_invoice_cancellation_request_fields(
        self,
        invoice_cancellation_request_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> InvoiceCancellationRequestInDb | None:
        existing = await self.get_invoice_cancellation_request_by_id(
            invoice_cancellation_request_id, session=session
        )
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)
        if "branchId" in fields:
            fields = {
                **fields,
                "branchId": await self.branch_resolver.resolve(
                    fields["branchId"]
                ),
            }

        result = await (
            self.invoice_cancellation_requests_ds.update_invoice_cancellation_request_by_id(
                invoice_cancellation_request_id, fields, session=session
            )
        )
        if result is None:
            return None
        return InvoiceCancellationRequestInDb.model_validate(result)

    async def delete_invoice_cancellation_request_by_id(
        self,
        invoice_cancellation_request_id: str,
        session: Any = None,
    ) -> InvoiceCancellationRequestInDb | None:
        existing = await self.get_invoice_cancellation_request_by_id(
            invoice_cancellation_request_id, session=session
        )
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)

        result = await (
            self.invoice_cancellation_requests_ds.delete_invoice_cancellation_request_by_id(
                invoice_cancellation_request_id, session=session
            )
        )
        if result is None:
            return None
        return InvoiceCancellationRequestInDb.model_validate(result)
