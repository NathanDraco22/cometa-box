from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.receipt_cancellation_requests import (
    ReceiptCancellationRequestInDb,
    ReceiptCancellationRequestsRepository,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.tools import TimeTools


async def cancel_receipt_cancellation_request(
    request_id: str,
    actor: UserInDb,
    *,
    requests_repo: ReceiptCancellationRequestsRepository | None = None,
) -> ReceiptCancellationRequestInDb:
    """Cancel a pending receipt cancellation request by its requester or an admin."""
    requests_repo = (
        requests_repo or ReceiptCancellationRequestsRepository.get_instance()
    )

    request = await requests_repo.get_receipt_cancellation_request_by_id(
        request_id
    )
    if request is None:
        raise NotFoundException(
            "CANCELLATION_REQUEST_NOT_FOUND",
            f"No existe la solicitud de anulación {request_id}.",
        )

    actor_role = (
        "admin"
        if actor.role == "admin" or actor.accessLevel >= 100
        else actor.role
    )
    decision = CancellationRequestPolicy.can_cancel_own_request(
        current_status=request.status,
        requester_id=request.requestedBy.id,
        actor_id=actor.id,
        actor_role=actor_role,
    )
    if not decision.allowed:
        raise BusinessRuleException(
            decision.code or "CANCELLATION_CANCEL_FORBIDDEN",
            decision.reason,
        )

    actor_info = UserInfo(
        id=actor.id,
        username=actor.username,
        fullName=actor.fullName,
    )
    updated = await requests_repo.update_status(
        request.id,
        status="cancelled",
        reviewed_by=actor_info,
        reviewed_at=TimeTools.get_now_in_milliseconds(),
    )
    if updated is None:
        raise NotFoundException(
            "CANCELLATION_REQUEST_NOT_FOUND",
            f"No existe la solicitud de anulación {request_id}.",
        )
    return updated


__all__ = ["cancel_receipt_cancellation_request"]
