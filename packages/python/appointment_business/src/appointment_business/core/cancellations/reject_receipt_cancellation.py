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


async def reject_receipt_cancellation_request(
    request_id: str,
    reviewer: UserInDb,
    review_notes: str,
    *,
    requests_repo: ReceiptCancellationRequestsRepository | None = None,
) -> ReceiptCancellationRequestInDb:
    """Reject a pending receipt cancellation request."""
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

    reviewer_info = UserInfo(
        id=reviewer.id,
        username=reviewer.username,
        fullName=reviewer.fullName,
    )
    updated = await requests_repo.update_status(
        request.id,
        status="rejected",
        reviewed_by=reviewer_info,
        reviewed_at=TimeTools.get_now_in_milliseconds(),
        review_notes=review_notes,
    )
    if updated is None:
        raise NotFoundException(
            "CANCELLATION_REQUEST_NOT_FOUND",
            f"No existe la solicitud de anulación {request_id}.",
        )
    return updated


__all__ = ["reject_receipt_cancellation_request"]
