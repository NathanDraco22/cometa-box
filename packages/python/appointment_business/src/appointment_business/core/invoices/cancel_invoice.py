import asyncio
import logging
from collections.abc import Callable
from typing import Any

from pymongo.errors import OperationFailure

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services import MongoService

from .pipeline.base import Pipeline
from .pipeline.build_pipeline import build_cancel_invoice_pipeline
from .pipeline.context import CancelInvoiceContext

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _execute_pipeline(
    context: CancelInvoiceContext,
    pipeline: Pipeline[CancelInvoiceContext],
) -> CancelInvoiceContext:
    pipeline_result = await pipeline.run(context)
    executed = pipeline_result.context
    if executed.result is None:
        raise BusinessRuleException(
            "INVOICE_PIPELINE_RESULT_MISSING",
            "El pipeline no construyó el resultado de la factura cancelada.",
        )
    return executed


async def _run_in_transaction(
    context: CancelInvoiceContext,
    pipeline: Pipeline[CancelInvoiceContext],
    session_factory: Callable[[], Any] | None,
) -> CancelInvoiceContext:
    if session_factory is not None:
        async with session_factory() as session:
            context.session = session
            async with await session.start_transaction():
                return await _execute_pipeline(context, pipeline)

    mongo_client = MongoService().client
    if mongo_client is None:
        raise BusinessRuleException(
            "MONGO_CLIENT_NOT_INITIALIZED",
            "MongoService no está inicializado para abrir la transacción.",
        )

    async with mongo_client.start_session() as session:
        context.session = session
        async with await session.start_transaction():
            return await _execute_pipeline(context, pipeline)


async def cancel_invoice(
    invoice_id: str,
    cancelled_by: UserInDb,
    reason: str | None = None,
    *,
    cancellation_request_id: str | None = None,
    movement_document_id: str | None = None,
    pipeline: Pipeline[CancelInvoiceContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> InvoiceInDb:
    """Cancel an invoice atomically.

    Restores stock, cancels every associated receipt and records a cash
    outflow for the cash portion. Write conflicts (Mongo error 112) are
    retried with a small linear backoff.
    """
    pipeline = pipeline or build_cancel_invoice_pipeline()
    context: CancelInvoiceContext | None = None

    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            context = CancelInvoiceContext(
                invoice_id=invoice_id,
                cancelled_by=cancelled_by,
                reason=reason,
                cancellation_request_id=cancellation_request_id,
                movement_document_id=movement_document_id,
            )
            context = await _run_in_transaction(
                context, pipeline, session_factory
            )
            break
        except OperationFailure as error:
            if (
                error.code != WRITE_CONFLICT_CODE
                or attempt == MAX_WRITE_CONFLICT_RETRIES - 1
            ):
                raise
            logger.warning(
                "WriteConflict cancelling invoice %s (attempt %s), retrying",
                invoice_id,
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    if context is None or context.result is None:
        raise BusinessRuleException(
            "INVOICE_PIPELINE_RESULT_MISSING",
            "La factura no pudo cancelarse.",
        )

    return context.result


__all__ = ["cancel_invoice"]
