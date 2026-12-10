from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.receipt_cancellation_requests import (
    ApproveCancellationRequestBody,
    CancellationRequestStatus,
    CreateReceiptCancellationRequest,
    PendingCountResponse,
    ReceiptCancellationRequestInDb,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)
from responses.v1.list_response import ListResponse

from .receipt_cancellation_requests_controller import (
    receipt_cancellation_requests_controller,
)

receipt_cancellation_requests_router = APIRouter(
    tags=["receipt_cancellation_requestsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@receipt_cancellation_requests_router.post("")
async def create_receipt_cancellation_request(
    body: CreateReceiptCancellationRequest,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ReceiptCancellationRequestInDb:
    return await (
        receipt_cancellation_requests_controller.create_receipt_cancellation_request(
            body, current_user
        )
    )


@receipt_cancellation_requests_router.get("")
async def get_receipt_cancellation_requests(
    branchId: str | None = Query(default=None),
    status: CancellationRequestStatus | None = None,
    receiptId: str | None = None,
    requestedBy: str | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[ReceiptCancellationRequestInDb]:
    return await (
        receipt_cancellation_requests_controller.get_receipt_cancellation_requests(
            branch_id=branchId,
            status=status,
            receipt_id=receiptId,
            requested_by=requestedBy,
            start_date=startDate,
            end_date=endDate,
            limit=limit,
            offset=offset,
        )
    )


@receipt_cancellation_requests_router.get("/pending/count")
async def get_pending_receipt_cancellation_requests_count(
    branchId: str | None = Query(default=None),
) -> PendingCountResponse:
    return await receipt_cancellation_requests_controller.get_pending_count(
        branch_id=branchId
    )


@receipt_cancellation_requests_router.get("/{request_id}")
async def get_receipt_cancellation_request_by_id(
    request_id: str,
) -> ReceiptCancellationRequestInDb:
    return await (
        receipt_cancellation_requests_controller.get_receipt_cancellation_request_by_id(
            request_id
        )
    )


@receipt_cancellation_requests_router.post(
    "/{request_id}/approve",
    dependencies=[Depends(require_admin_user)],
)
async def approve_receipt_cancellation_request(
    request_id: str,
    body: ApproveCancellationRequestBody | None = None,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ReceiptCancellationRequestInDb:
    resolved_body = body or ApproveCancellationRequestBody()
    return await (
        receipt_cancellation_requests_controller.approve_receipt_cancellation_request(
            request_id, resolved_body, current_user
        )
    )


@receipt_cancellation_requests_router.post(
    "/{request_id}/reject",
    dependencies=[Depends(require_admin_user)],
)
async def reject_receipt_cancellation_request(
    request_id: str,
    body: RejectCancellationRequestBody,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ReceiptCancellationRequestInDb:
    return await (
        receipt_cancellation_requests_controller.reject_receipt_cancellation_request(
            request_id, body, current_user
        )
    )


@receipt_cancellation_requests_router.post("/{request_id}/cancel")
async def cancel_receipt_cancellation_request(
    request_id: str,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ReceiptCancellationRequestInDb:
    return await (
        receipt_cancellation_requests_controller.cancel_receipt_cancellation_request(
            request_id, current_user
        )
    )
