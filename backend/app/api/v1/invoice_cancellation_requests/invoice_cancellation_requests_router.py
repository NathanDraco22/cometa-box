from fastapi import APIRouter, Body, Depends, Query

from appointment_business.repos.v1.invoice_cancellation_requests import (
    ApproveCancellationRequestBody,
    CancellationRequestStatus,
    CreateInvoiceCancellationRequest,
    InvoiceCancellationRequestInDb,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)
from responses.v1.list_response import ListResponse

from .invoice_cancellation_requests_controller import (
    PendingCountResponse,
    invoice_cancellation_requests_controller,
)

invoice_cancellation_requests_router = APIRouter(
    tags=["invoice_cancellation_requestsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@invoice_cancellation_requests_router.post("")
async def create_invoice_cancellation_request(
    body: CreateInvoiceCancellationRequest,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceCancellationRequestInDb:
    return await (
        invoice_cancellation_requests_controller.create_invoice_cancellation_request(
            body, current_user
        )
    )


@invoice_cancellation_requests_router.get("")
async def get_invoice_cancellation_requests(
    branchId: str | None = Query(default=None),
    status: CancellationRequestStatus | None = None,
    invoiceId: str | None = None,
    requestedBy: str | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[InvoiceCancellationRequestInDb]:
    return await (
        invoice_cancellation_requests_controller.get_invoice_cancellation_requests(
            branch_id=branchId,
            status=status,
            invoice_id=invoiceId,
            requested_by=requestedBy,
            start_date=startDate,
            end_date=endDate,
            limit=limit,
            offset=offset,
        )
    )


@invoice_cancellation_requests_router.get("/pending/count")
async def count_pending_invoice_cancellation_requests(
    branchId: str | None = Query(default=None),
) -> PendingCountResponse:
    return await invoice_cancellation_requests_controller.count_pending(
        branch_id=branchId
    )


@invoice_cancellation_requests_router.get("/{request_id}")
async def get_invoice_cancellation_request_by_id(
    request_id: str,
) -> InvoiceCancellationRequestInDb:
    return await (
        invoice_cancellation_requests_controller.get_invoice_cancellation_request_by_id(
            request_id
        )
    )


@invoice_cancellation_requests_router.post(
    "/{request_id}/approve",
    dependencies=[Depends(require_admin_user)],
)
async def approve_invoice_cancellation_request(
    request_id: str,
    body: ApproveCancellationRequestBody = Body(  # noqa: B008
        default_factory=ApproveCancellationRequestBody
    ),
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceCancellationRequestInDb:
    return await (
        invoice_cancellation_requests_controller.approve_invoice_cancellation_request(
            request_id, body, current_user
        )
    )


@invoice_cancellation_requests_router.post(
    "/{request_id}/reject",
    dependencies=[Depends(require_admin_user)],
)
async def reject_invoice_cancellation_request(
    request_id: str,
    body: RejectCancellationRequestBody,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceCancellationRequestInDb:
    return await (
        invoice_cancellation_requests_controller.reject_invoice_cancellation_request(
            request_id, body, current_user
        )
    )


@invoice_cancellation_requests_router.post("/{request_id}/cancel")
async def cancel_invoice_cancellation_request(
    request_id: str,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceCancellationRequestInDb:
    return await (
        invoice_cancellation_requests_controller.cancel_invoice_cancellation_request(
            request_id, current_user
        )
    )
