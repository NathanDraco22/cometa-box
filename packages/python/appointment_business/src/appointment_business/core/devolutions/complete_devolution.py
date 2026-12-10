import asyncio
import logging
from collections.abc import Callable
from typing import Any

from pymongo.errors import OperationFailure

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.devolutions import DevolutionInDb
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services import MongoService

from .pipeline.base import Pipeline
from .pipeline.build_pipeline import build_complete_devolution_pipeline
from .pipeline.context import CompleteDevolutionContext

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _execute_pipeline(
    context: CompleteDevolutionContext,
    pipeline: Pipeline[CompleteDevolutionContext],
) -> CompleteDevolutionContext:
    pipeline_result = await pipeline.run(context)
    executed = pipeline_result.context
    if executed.result is None:
        raise BusinessRuleException(
            "DEVOLUTION_PIPELINE_RESULT_MISSING",
            "El pipeline no construyó el resultado de la devolución.",
        )
    return executed


async def _run_in_transaction(
    context: CompleteDevolutionContext,
    pipeline: Pipeline[CompleteDevolutionContext],
    session_factory: Callable[[], Any] | None,
) -> CompleteDevolutionContext:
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


async def complete_devolution(
    devolution_id: str,
    completed_by: UserInDb,
    *,
    pipeline: Pipeline[CompleteDevolutionContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> DevolutionInDb:
    """Complete a devolution atomically and restore the returned stock.

    The transaction lives only here. Steps read/write through the injected
    session. Write conflicts (Mongo error 112) are retried with a small linear
    backoff.
    """
    pipeline = pipeline or build_complete_devolution_pipeline()
    context: CompleteDevolutionContext | None = None

    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            context = CompleteDevolutionContext(
                devolution_id=devolution_id,
                completed_by=completed_by,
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
                "WriteConflict completing devolution %s (attempt %s), "
                "retrying",
                devolution_id,
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    if context is None or context.result is None:
        raise BusinessRuleException(
            "DEVOLUTION_PIPELINE_RESULT_MISSING",
            "La devolución no pudo completarse.",
        )

    return context.result


__all__ = ["complete_devolution"]
