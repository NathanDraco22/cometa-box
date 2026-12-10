from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.invoice_cancellation_requests import (
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.tools import TimeTools


async def cancel_invoice_cancellation(
    request_id: str,
    actor: UserInDb,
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

    decision = CancellationRequestPolicy.can_cancel_own_request(
        current_status=request_doc.status,
        requester_id=request_doc.requestedBy.id,
        actor_id=actor.id,
        actor_role=actor.role,
    )
    if not decision.allowed:
        raise BusinessRuleException(
            decision.code or "CANCELLATION_CANCEL_FORBIDDEN",
            decision.reason,
        )

    now_ms = TimeTools.get_now_in_milliseconds()
    updated = await requests_repo.update_invoice_cancellation_request_fields(
        request_id,
        {
            "status": "cancelled",
            "updatedAt": now_ms,
        },
    )
    if updated is None:
        raise NotFoundException("CANCELLATION_REQUEST_NOT_FOUND")
    return updated


__all__ = ["cancel_invoice_cancellation"]
