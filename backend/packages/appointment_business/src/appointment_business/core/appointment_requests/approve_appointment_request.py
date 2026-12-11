import asyncio
import logging
from collections.abc import Callable
from typing import Any

from pymongo.errors import OperationFailure

from appointment_business.core.app_notifier import AppNotifier
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services import MongoService

from .pipeline.base import Pipeline
from .pipeline.build_pipeline import (
    build_approve_appointment_request_pipeline,
)
from .pipeline.context import (
    ApproveAppointmentRequestContext,
    ApproveAppointmentRequestData,
    ApproveAppointmentRequestResult,
)

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _execute_pipeline(
    context: ApproveAppointmentRequestContext,
    pipeline: Pipeline[ApproveAppointmentRequestContext],
) -> ApproveAppointmentRequestContext:
    pipeline_result = await pipeline.run(context)
    executed = pipeline_result.context
    if executed.result is None:
        raise BusinessRuleException(
            "APPROVAL_PIPELINE_RESULT_MISSING",
            "El pipeline no construyó el resultado de la aprobación.",
        )
    return executed


async def _run_in_transaction(
    context: ApproveAppointmentRequestContext,
    pipeline: Pipeline[ApproveAppointmentRequestContext],
    session_factory: Callable[[], Any] | None,
) -> ApproveAppointmentRequestContext:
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


async def approve_appointment_request(
    appointment_request_id: str,
    request_data: ApproveAppointmentRequestData,
    approved_by: UserInDb,
    *,
    notifier: AppNotifier | None = None,
    pipeline: Pipeline[ApproveAppointmentRequestContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> ApproveAppointmentRequestResult:
    """Approve a request atomically and notify **after** the commit.

    The transaction lives only here. Steps just read/write through the
    injected session. Write conflicts (Mongo error 112) are retried with a
    small linear backoff.
    """
    pipeline = pipeline or build_approve_appointment_request_pipeline()
    context: ApproveAppointmentRequestContext | None = None

    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            context = ApproveAppointmentRequestContext(
                appointment_request_id=appointment_request_id,
                request_data=request_data,
                approved_by=approved_by,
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
                "WriteConflict approving request %s (attempt %s), retrying",
                appointment_request_id,
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    if context is None or context.result is None:
        raise BusinessRuleException(
            "APPROVAL_PIPELINE_RESULT_MISSING",
            "La aprobación no produjo resultado.",
        )

    result = context.result
    if notifier is not None:
        assignee_chat_id = (
            context.assigned_user.telegramChatId
            if context.assigned_user is not None
            else None
        )
        await notifier.notify_request_approved(
            result.appointment,
            result.client,
            result.request,
            assignee_chat_id,
        )

    return result
