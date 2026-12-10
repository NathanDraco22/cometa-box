from appointment_business.core.app_notifier import AppNotifier
from appointment_business.core.appointment_requests import approve_appointment_request
from appointment_business.core.appointment_requests.pipeline.context import (
    ApproveAppointmentRequestResult as ApproveResult,
)
from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.appointment_requests import (
    AppointmentRequestInDb,
    AppointmentRequestsRepository,
    CreateAppointmentRequest,
    UpdateAppointmentRequest,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse

from .appointment_requests_schemas import (
    ApproveAppointmentRequest,
    ApproveAppointmentRequestResult,
    RejectAppointmentRequest,
)


class AppointmentRequestsController:
    def __init__(
        self,
        appointment_requests_repo: AppointmentRequestsRepository,
        notifier: AppNotifier | None = None,
        approve_use_case=approve_appointment_request,
    ) -> None:
        self.appointment_requests_repo = appointment_requests_repo
        self.notifier = notifier or AppNotifier()
        self.approve_use_case = approve_use_case

    async def create_appointment_request(
        self, body: CreateAppointmentRequest
    ) -> AppointmentRequestInDb:
        appointment_request = (
            await self.appointment_requests_repo.create_appointment_request(
                body
            )
        )
        await self.notifier.notify_new_request(appointment_request)
        return appointment_request

    async def get_appointment_requests(
        self,
        search: str | None = None,
        status: str | None = None,
        branchId: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[AppointmentRequestInDb]:
        appointment_requests = (
            await self.appointment_requests_repo.get_appointment_requests(
                search=search,
                status=status,
                branch_id=branchId,
                limit=limit,
                offset=offset,
            )
        )
        return ListResponse(
            count=len(appointment_requests), data=appointment_requests
        )

    async def get_all_appointment_requests(
        self,
    ) -> ListResponse[AppointmentRequestInDb]:
        return await self.get_appointment_requests()

    async def get_appointment_request_by_id(
        self, appointment_request_id: str
    ) -> AppointmentRequestInDb:
        appointment_request = (
            await self.appointment_requests_repo.get_appointment_request_by_id(
                appointment_request_id
            )
        )
        if appointment_request is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")
        return appointment_request

    async def update_appointment_request_by_id(
        self,
        appointment_request_id: str,
        body: UpdateAppointmentRequest,
    ) -> AppointmentRequestInDb:
        updated = (
            await self.appointment_requests_repo.update_appointment_request_by_id(
                appointment_request_id, body
            )
        )
        if updated is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")
        return updated

    async def delete_appointment_request_by_id(
        self, appointment_request_id: str
    ) -> AppointmentRequestInDb:
        deleted = (
            await self.appointment_requests_repo.delete_appointment_request_by_id(
                appointment_request_id
            )
        )
        if deleted is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")
        return deleted

    async def approve(
        self,
        appointment_request_id: str,
        body: ApproveAppointmentRequest,
        approved_by: UserInDb,
    ) -> ApproveAppointmentRequestResult:
        result: ApproveResult = await self.approve_use_case(
            appointment_request_id,
            body.to_data(),
            approved_by,
            notifier=self.notifier,
        )
        return ApproveAppointmentRequestResult(
            appointment=result.appointment,
            client=result.client,
            request=result.request,
        )

    async def reject(
        self,
        appointment_request_id: str,
        body: RejectAppointmentRequest,
        rejected_by: UserInDb,
    ) -> AppointmentRequestInDb:
        return await self.appointment_requests_repo.mark_rejected(
            appointment_request_id,
            rejection_reason=body.rejectionReason,
            resolved_by_user_id=rejected_by.id,
        )


appointment_requests_controller = AppointmentRequestsController(
    appointment_requests_repo=AppointmentRequestsRepository.get_instance(),
)
