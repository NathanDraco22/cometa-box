from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from pymongo.errors import OperationFailure

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.services import MongoService

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _execute[T](
    operation: Callable[[Any], Awaitable[T]],
    session_factory: Callable[[], Any] | None,
) -> T:
    if session_factory is not None:
        async with (
            session_factory() as session,
            await session.start_transaction(),
        ):
            return await operation(session)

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
        return await operation(session)


async def run_in_transaction[T](
    operation: Callable[[Any], Awaitable[T]],
    session_factory: Callable[[], Any] | None = None,
) -> T:
    """Run a product write operation atomically.

    The caller passes the use case a ``session_factory`` in tests. In
    production the Mongo client from ``MongoService`` is used, so a replica set
    is required (same requirement as invoicing and devolutions).
    """

    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            return await _execute(operation, session_factory)
        except OperationFailure as error:
            if (
                error.code != WRITE_CONFLICT_CODE
                or attempt == MAX_WRITE_CONFLICT_RETRIES - 1
            ):
                raise
            logger.warning(
                "WriteConflict in product operation (attempt %s), retrying",
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    raise BusinessRuleException(
        "PRODUCT_WRITE_CONFLICT",
        "La operación de producto no pudo completarse por conflictos.",
    )


__all__ = ["run_in_transaction"]
