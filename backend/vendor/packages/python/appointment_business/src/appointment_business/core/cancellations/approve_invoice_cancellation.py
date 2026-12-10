import asyncio
import logging
from collections.abc import Callable
from typing import Any

from pymongo.errors import OperationFailure

from appointment_business.core.app_notifier import AppNotifier
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.invoices.pipeline.base import Pipeline
from appointment_business.core.invoices.pipeline.build_pipeline import (
    build_cancel_invoice_pipeline,
)
from appointment_business.core.invoices.pipeline.context import (
    CancelInvoiceContext,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.invoice_cancellation_requests import (
    ApproveCancellationRequestBody,
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services import MongoService
from appointment_business.tools import TimeTools

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _approve_in_session(
    request_id: str,
    reviewer: UserInDb,
    body: ApproveCancellationRequestBody,
    *,
    session: Any,
    requests_repo: InvoiceCancellationRequestsRepository,
    cancel_pipeline: Pipeline[CancelInvoiceContext],
) -> InvoiceCancellationRequestInDb:
    request_doc = await requests_repo.get_invoice_cancellation_request_by_id(
        request_id, session=session
    )
    if request_doc is None:
        raise NotFoundException("CANCELLATION_REQUEST_NOT_FOUND")

    decision = CancellationRequestPolicy.can_review(
        current_status=request_doc.status,
        reviewer_role=reviewer.role,
    )
    if not decision.allowed:
        raise BusinessRuleException(
            decision.code or "CANCELLATION_REVIEW_FORBIDDEN",
            decision.reason,
        )

    cancel_context = CancelInvoiceContext(
        invoice_id=request_doc.invoiceId,
        cancelled_by=reviewer,
        reason=request_doc.reason,
        cancellation_request_id=request_doc.id,
        movement_document_id=request_doc.docNumber,
        session=session,
    )
    pipeline_result = await cancel_pipeline.run(cancel_context)
    if pipeline_result.context.result is None:
        raise BusinessRuleException(
            "INVOICE_PIPELINE_RESULT_MISSING",
            "El pipeline no construyó el resultado de la factura cancelada.",
        )

    now_ms = TimeTools.get_now_in_milliseconds()
    reviewed_by = UserInfo(
        id=reviewer.id,
        username=reviewer.username,
        fullName=reviewer.fullName,
    ).model_dump()
    updated = await requests_repo.update_invoice_cancellation_request_fields(
        request_id,
        {
            "status": "approved",
            "reviewedBy": reviewed_by,
            "reviewedAt": now_ms,
            "reviewNotes": body.reviewNotes,
            "updatedAt": now_ms,
        },
        session=session,
    )
    if updated is None:
        raise NotFoundException("CANCELLATION_REQUEST_NOT_FOUND")
    return updated


async def _run_in_transaction(
    request_id: str,
    reviewer: UserInDb,
    body: ApproveCancellationRequestBody,
    *,
    requests_repo: InvoiceCancellationRequestsRepository,
    cancel_pipeline: Pipeline[CancelInvoiceContext],
    session_factory: Callable[[], Any] | None,
) -> InvoiceCancellationRequestInDb:
    if session_factory is not None:
        async with (
            session_factory() as session,
            await session.start_transaction(),
        ):
            return await _approve_in_session(
                request_id,
                reviewer,
                body,
                session=session,
                requests_repo=requests_repo,
                cancel_pipeline=cancel_pipeline,
            )

    mongo_client = MongoService().client
    if mongo_client is None:
        raise BusinessRuleException(
            "MONGO_CLIENT_NOT_INITIALIZED",
            "MongoService no está inicializado para abrir la transacción.",
        )

    async with (
        mongo_client.start_session() as session,
        await session.start_transaction(),
    ):
        return await _approve_in_session(
            request_id,
            reviewer,
            body,
            session=session,
            requests_repo=requests_repo,
            cancel_pipeline=cancel_pipeline,
        )


async def approve_invoice_cancellation(
    request_id: str,
    reviewer: UserInDb,
    body: ApproveCancellationRequestBody | None = None,
    *,
    requests_repo: InvoiceCancellationRequestsRepository | None = None,
    cancel_pipeline: Pipeline[CancelInvoiceContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
    notifier: AppNotifier | None = None,
) -> InvoiceCancellationRequestInDb:
    """Approve an invoice cancellation request and cancel the invoice atomically."""
    requests_repo = (
        requests_repo or InvoiceCancellationRequestsRepository.get_instance()
    )
    cancel_pipeline = cancel_pipeline or build_cancel_invoice_pipeline()
    body = body or ApproveCancellationRequestBody()
    updated_request: InvoiceCancellationRequestInDb | None = None

    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            updated_request = await _run_in_transaction(
                request_id,
                reviewer,
                body,
                requests_repo=requests_repo,
                cancel_pipeline=cancel_pipeline,
                session_factory=session_factory,
            )
            break
        except OperationFailure as error:
            if (
                error.code != WRITE_CONFLICT_CODE
                or attempt == MAX_WRITE_CONFLICT_RETRIES - 1
            ):
                raise
            logger.warning(
                "WriteConflict approving invoice cancellation %s "
                "(attempt %s), retrying",
                request_id,
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    if updated_request is None:
        raise BusinessRuleException(
            "CANCELLATION_APPROVE_FAILED",
            "No se pudo aprobar la solicitud de anulación.",
        )

    await (notifier or AppNotifier()).notify_invoice_cancellation(
        updated_request
    )
    return updated_request


__all__ = ["approve_invoice_cancellation"]
