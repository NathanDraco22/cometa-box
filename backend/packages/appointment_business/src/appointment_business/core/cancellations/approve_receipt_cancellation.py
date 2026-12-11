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
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementsRepository,
    CreateCashMovement,
)
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.receipt_cancellation_requests import (
    ReceiptCancellationRequestInDb,
    ReceiptCancellationRequestsRepository,
)
from appointment_business.repos.v1.receipts import ReceiptsRepository
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services import MongoService
from appointment_business.tools import TimeTools

logger = logging.getLogger(__name__)

MAX_WRITE_CONFLICT_RETRIES = 3
WRITE_CONFLICT_CODE = 112


async def _execute_approve(
    request_id: str,
    reviewer: UserInDb,
    review_notes: str,
    requests_repo: ReceiptCancellationRequestsRepository,
    receipts_repo: ReceiptsRepository,
    cash_movements_repo: CashMovementsRepository,
    session: Any,
) -> ReceiptCancellationRequestInDb:
    request = await requests_repo.get_receipt_cancellation_request_by_id(
        request_id, session=session
    )
    if request is None:
        raise NotFoundException(
            "CANCELLATION_REQUEST_NOT_FOUND",
            f"No existe la solicitud de anulación {request_id}.",
        )

    reviewer_role = (
        "admin"
        if reviewer.role == "admin" or reviewer.accessLevel >= 100
        else reviewer.role
    )
    decision = CancellationRequestPolicy.can_review(
        current_status=request.status,
        reviewer_role=reviewer_role,
    )
    if not decision.allowed:
        raise BusinessRuleException(
            decision.code or "CANCELLATION_REVIEW_FORBIDDEN",
            decision.reason,
        )

    receipt = await receipts_repo.get_receipt_by_id(
        request.receiptId, session=session
    )
    if receipt is None:
        raise NotFoundException(
            "RECEIPT_NOT_FOUND",
            f"No existe el recibo {request.receiptId}.",
        )

    receipts_repo.validate_receipt_cancellation(receipt)

    await receipts_repo.revert_invoice_payments(receipt, session=session)

    if receipt.paymentMethod == "cash":
        await cash_movements_repo.create_cash_movement(
            CreateCashMovement(
                branchId=receipt.branchId,
                type="out",
                amount=receipt.total,
                reason=f"Anulación de recibo {receipt.docNumber}",
            ),
            reviewer,
            session=session,
        )

    await receipts_repo.mark_receipt_cancelled(
        receipt.id,
        reviewer,
        request.reason,
        session=session,
        cancellation_request_id=request.id,
    )

    reviewer_info = UserInfo(
        id=reviewer.id,
        username=reviewer.username,
        fullName=reviewer.fullName,
    )
    updated = await requests_repo.update_status(
        request.id,
        status="approved",
        reviewed_by=reviewer_info,
        reviewed_at=TimeTools.get_now_in_milliseconds(),
        review_notes=review_notes,
        session=session,
    )
    if updated is None:
        raise NotFoundException(
            "CANCELLATION_REQUEST_NOT_FOUND",
            f"No existe la solicitud de anulación {request_id}.",
        )
    return updated


async def _run_in_transaction(
    request_id: str,
    reviewer: UserInDb,
    review_notes: str,
    requests_repo: ReceiptCancellationRequestsRepository,
    receipts_repo: ReceiptsRepository,
    cash_movements_repo: CashMovementsRepository,
    session_factory: Callable[[], Any] | None,
) -> ReceiptCancellationRequestInDb:
    if session_factory is not None:
        async with (
            session_factory() as session,
            await session.start_transaction(),
        ):
            return await _execute_approve(
                request_id,
                reviewer,
                review_notes,
                requests_repo,
                receipts_repo,
                cash_movements_repo,
                session,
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
        return await _execute_approve(
            request_id,
            reviewer,
            review_notes,
            requests_repo,
            receipts_repo,
            cash_movements_repo,
            session,
        )


async def _notify_post_commit(
    updated_request: ReceiptCancellationRequestInDb,
) -> None:
    try:
        get_instance = getattr(AppNotifier, "get_instance", None)
        notifier = get_instance() if callable(get_instance) else AppNotifier()
        notify_fn = getattr(notifier, "notify_receipt_cancellation", None)
        if callable(notify_fn):
            await notify_fn(updated_request)
    except Exception as error:  # noqa: BLE001 - fail-safe post-commit
        logger.warning(
            "Post-commit notification failed for receipt cancellation %s: %s",
            updated_request.id,
            error,
        )


async def approve_receipt_cancellation_request(
    request_id: str,
    reviewer: UserInDb,
    review_notes: str = "",
    *,
    requests_repo: ReceiptCancellationRequestsRepository | None = None,
    receipts_repo: ReceiptsRepository | None = None,
    cash_movements_repo: CashMovementsRepository | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> ReceiptCancellationRequestInDb:
    """Approve a receipt cancellation request atomically and revert invoice balances."""
    requests_repo = (
        requests_repo or ReceiptCancellationRequestsRepository.get_instance()
    )
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    cash_movements_repo = (
        cash_movements_repo or CashMovementsRepository.get_instance()
    )

    updated: ReceiptCancellationRequestInDb | None = None
    for attempt in range(MAX_WRITE_CONFLICT_RETRIES):
        try:
            updated = await _run_in_transaction(
                request_id,
                reviewer,
                review_notes,
                requests_repo,
                receipts_repo,
                cash_movements_repo,
                session_factory,
            )
            break
        except OperationFailure as error:
            if (
                error.code != WRITE_CONFLICT_CODE
                or attempt == MAX_WRITE_CONFLICT_RETRIES - 1
            ):
                raise
            logger.warning(
                "WriteConflict approving receipt cancellation %s (attempt %s), retrying",
                request_id,
                attempt + 1,
            )
            await asyncio.sleep(0.3 * (attempt + 1))

    if updated is None:
        raise BusinessRuleException(
            "RECEIPT_CANCELLATION_APPROVE_FAILED",
            "No se pudo aprobar la solicitud de anulación.",
        )

    await _notify_post_commit(updated)
    return updated


__all__ = ["approve_receipt_cancellation_request"]
