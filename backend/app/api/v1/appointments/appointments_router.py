from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    CreateAppointment,
    UpdateAppointment,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import get_current_user, require_branch
from responses.v1.list_response import ListResponse

from .appointments_controller import appointments_controller

appointments_router = APIRouter(
    tags=["appointmentsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@appointments_router.post("")
async def create_appointment(
    body: CreateAppointment,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> AppointmentInDb:
    return await appointments_controller.create_appointment(
        body, current_user
    )


@appointments_router.get("")
async def get_appointments(
    search: str | None = None,
    startFrom: int | None = None,
    startTo: int | None = None,
    expandRecurrence: bool = False,
    assignedUserId: str | None = None,
    status: str | None = None,
    branchId: str | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[AppointmentInDb]:
    return await appointments_controller.get_appointments(
        search=search,
        startFrom=startFrom,
        startTo=startTo,
        expandRecurrence=expandRecurrence,
        assignedUserId=assignedUserId,
        status=status,
        branchId=branchId,
        limit=limit,
        offset=offset,
    )


@appointments_router.get("/{appointment_id}")
async def get_appointment_by_id(
    appointment_id: str,
) -> AppointmentInDb:
    return await appointments_controller.get_appointment_by_id(
        appointment_id
    )


@appointments_router.patch("/{appointment_id}")
async def update_appointment_by_id(
    appointment_id: str,
    body: UpdateAppointment,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> AppointmentInDb:
    return await appointments_controller.update_appointment_by_id(
        appointment_id, body, current_user
    )


@appointments_router.delete("/{appointment_id}")
async def delete_appointment_by_id(
    appointment_id: str,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> AppointmentInDb:
    return await appointments_controller.delete_appointment_by_id(
        appointment_id, current_user
    )
