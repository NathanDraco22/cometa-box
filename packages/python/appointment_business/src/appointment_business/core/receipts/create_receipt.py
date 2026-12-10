import asyncio
import logging
from collections.abc import Callable
from typing import Any

from pymongo.errors import OperationFailure

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.receipts.pipeline.base import Pipeline
from appointment_business.core.receipts.pipeline.build_pipeline import (
    build_create_receipt_pipeline,
)
from appointment_business.core.receipts.pipeline.context import (
    CreateReceiptContext,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.receipts import CreateReceipt, ReceiptInDb
from appointment_business.repos.v1.receipts.receipts_repository import (
    ReceiptsRepository,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services import MongoService

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _execute_pipeline(
    context: CreateReceiptContext,
    pipeline: Pipeline[CreateReceiptContext],
) -> CreateReceiptContext:
    pipeline_result = await pipeline.run(context)
    executed = pipeline_result.context
    if executed.result is None:
        raise BusinessRuleException(
            "RECEIPT_PIPELINE_RESULT_MISSING",
            "El pipeline no construyó el resultado del recibo.",
        )
    return executed


async def _run_in_transaction(
    context: CreateReceiptContext,
    pipeline: Pipeline[CreateReceiptContext],
    session_factory: Callable[[], Any] | None,
) -> CreateReceiptContext:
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


async def create_receipt(
    create: CreateReceipt,
    created_by: UserInDb,
    *,
    receipts_repo: ReceiptsRepository | None = None,
    app_settings_repo: AppSettingsRepository | None = None,
    pipeline: Pipeline[CreateReceiptContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> ReceiptInDb:
    """Register a receipt and apply its payments atomically.

    The transaction lives only here. Steps read/write through the injected
    session. Write conflicts (Mongo error 112) are retried with a small linear
    backoff.
    """
    pipeline = pipeline or build_create_receipt_pipeline(
        receipts_repo=receipts_repo,
        app_settings_repo=app_settings_repo,
    )
    context: CreateReceiptContext | None = None

    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            context = CreateReceiptContext(
                create=create,
                created_by=created_by,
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
                "WriteConflict creating receipt (attempt %s), retrying",
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    if context is None or context.result is None:
        raise BusinessRuleException(
            "RECEIPT_PIPELINE_RESULT_MISSING",
            "El recibo no pudo registrarse.",
        )

    return context.result


__all__ = ["create_receipt"]
