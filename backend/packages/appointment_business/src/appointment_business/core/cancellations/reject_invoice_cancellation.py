from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.invoice_cancellation_requests import (
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.tools import TimeTools


async def reject_invoice_cancellation(
    request_id: str,
    reviewer: UserInDb,
    body: RejectCancellationRequestBody,
    *,
    requests_repo: InvoiceCancellationRequestsRepository | None = None,
) -> InvoiceCancellationRequestInDb:
    requests_repo = (
        requests_repo or InvoiceCancellationRequestsRepository.get_instance()
    )
    request_doc = await requests_repo.get_invoice_cancellation_request_by_id(
        request_id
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

    now_ms = TimeTools.get_now_in_milliseconds()
    reviewed_by = UserInfo(
        id=reviewer.id,
        username=reviewer.username,
        fullName=reviewer.fullName,
    ).model_dump()
    updated = await requests_repo.update_invoice_cancellation_request_fields(
        request_id,
        {
            "status": "rejected",
            "reviewedBy": reviewed_by,
            "reviewedAt": now_ms,
            "reviewNotes": body.reviewNotes,
            "updatedAt": now_ms,
        },
    )
    if updated is None:
        raise NotFoundException("CANCELLATION_REQUEST_NOT_FOUND")
    return updated


__all__ = ["reject_invoice_cancellation"]
