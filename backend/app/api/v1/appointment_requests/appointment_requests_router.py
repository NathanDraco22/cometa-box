from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.appointment_requests import (
    AppointmentRequestInDb,
    CreateAppointmentRequest,
    UpdateAppointmentRequest,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
    require_public_request_access,
)
from responses.v1.list_response import ListResponse

from .appointment_requests_controller import appointment_requests_controller
from .appointment_requests_schemas import (
    ApproveAppointmentRequest,
    ApproveAppointmentRequestResult,
    RejectAppointmentRequest,
)

appointment_requests_router = APIRouter(
    tags=["appointment_requestsV1"],
    dependencies=[Depends(require_branch)],
)


@appointment_requests_router.post(
    "", dependencies=[Depends(require_public_request_access)]
)
async def create_appointment_request(
    body: CreateAppointmentRequest,
) -> AppointmentRequestInDb:
    return await appointment_requests_controller.create_appointment_request(
        body
    )


@appointment_requests_router.get("")
async def get_appointment_requests(
    search: str | None = None,
    status: str | None = None,
    branchId: str | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
    _current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ListResponse[AppointmentRequestInDb]:
    return await appointment_requests_controller.get_appointment_requests(
        search=search,
        status=status,
        branchId=branchId,
        limit=limit,
        offset=offset,
    )


@appointment_requests_router.get("/{appointment_request_id}")
async def get_appointment_request_by_id(
    appointment_request_id: str,
    _current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> AppointmentRequestInDb:
    return (
        await appointment_requests_controller.get_appointment_request_by_id(
            appointment_request_id
        )
    )


@appointment_requests_router.patch("/{appointment_request_id}")
async def update_appointment_request_by_id(
    appointment_request_id: str,
    body: UpdateAppointmentRequest,
    _current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> AppointmentRequestInDb:
    return (
        await appointment_requests_controller.update_appointment_request_by_id(
            appointment_request_id, body
        )
    )


@appointment_requests_router.delete("/{appointment_request_id}")
async def delete_appointment_request_by_id(
    appointment_request_id: str,
    _current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> AppointmentRequestInDb:
    return (
        await appointment_requests_controller.delete_appointment_request_by_id(
            appointment_request_id
        )
    )


@appointment_requests_router.post("/{appointment_request_id}/approve")
async def approve_appointment_request_endpoint(
    appointment_request_id: str,
    body: ApproveAppointmentRequest,
    admin: UserInDb = Depends(require_admin_user),  # noqa: B008
) -> ApproveAppointmentRequestResult:
    return await appointment_requests_controller.approve(
        appointment_request_id, body, admin
    )


@appointment_requests_router.post("/{appointment_request_id}/reject")
async def reject_appointment_request_endpoint(
    appointment_request_id: str,
    body: RejectAppointmentRequest,
    admin: UserInDb = Depends(require_admin_user),  # noqa: B008
) -> AppointmentRequestInDb:
    return await appointment_requests_controller.reject(
        appointment_request_id, body, admin
    )
