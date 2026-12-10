from fastapi import APIRouter, Depends, Query

from api.v1.invoices.invoices_schemas import CancelDocumentRequest
from appointment_business.repos.v1.devolutions import (
    CreateDevolution,
    DevolutionInDb,
    DevolutionStatus,
    UpdateDevolution,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)
from responses.v1.list_response import ListResponse

from .devolutions_controller import devolutions_controller

devolutions_router = APIRouter(
    tags=["devolutionsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@devolutions_router.post("")
async def create_devolution(
    body: CreateDevolution,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> DevolutionInDb:
    return await devolutions_controller.create_devolution(body, current_user)


@devolutions_router.get("")
async def get_devolutions(
    branchId: str | None = Query(default=None),
    clientId: str | None = None,
    originalInvoiceId: str | None = None,
    status: DevolutionStatus | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    excludeCancelled: bool = False,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[DevolutionInDb]:
    return await devolutions_controller.get_devolutions(
        branch_id=branchId,
        client_id=clientId,
        original_invoice_id=originalInvoiceId,
        status=status,
        start_date=startDate,
        end_date=endDate,
        exclude_cancelled=excludeCancelled,
        limit=limit,
        offset=offset,
    )


@devolutions_router.get("/invoice/{invoice_id}")
async def get_devolutions_by_invoice(
    invoice_id: str,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[DevolutionInDb]:
    return await devolutions_controller.get_devolutions_by_invoice(
        invoice_id, limit=limit, offset=offset
    )


@devolutions_router.get("/doc/{doc_number}")
async def get_devolution_by_doc_number(
    doc_number: str,
) -> DevolutionInDb:
    return await devolutions_controller.get_devolution_by_doc_number(
        doc_number
    )


@devolutions_router.get("/{devolution_id}")
async def get_devolution_by_id(devolution_id: str) -> DevolutionInDb:
    return await devolutions_controller.get_devolution_by_id(devolution_id)


@devolutions_router.patch("/{devolution_id}")
async def update_devolution(
    devolution_id: str, body: UpdateDevolution
) -> DevolutionInDb:
    return await devolutions_controller.update_devolution(
        devolution_id, body
    )


@devolutions_router.post("/{devolution_id}/complete")
async def complete_devolution(
    devolution_id: str,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> DevolutionInDb:
    return await devolutions_controller.complete_devolution(
        devolution_id, current_user
    )


@devolutions_router.post(
    "/{devolution_id}/cancel", dependencies=[Depends(require_admin_user)]
)
async def cancel_devolution(
    devolution_id: str,
    body: CancelDocumentRequest,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> DevolutionInDb:
    return await devolutions_controller.cancel_devolution(
        devolution_id, body, current_user
    )
