from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.clients import CreateClient

from ..base import PipelineStep
from ..context import ApproveAppointmentRequestContext


class ResolveOrCreateClientStep(
    PipelineStep[ApproveAppointmentRequestContext]
):
    def __init__(self, clients_repo) -> None:
        self.clients_repo = clients_repo

    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        data = context.request_data
        appointment_request = context.appointment_request
        if appointment_request is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")

        if data.client_id:
            client = await self.clients_repo.get_client_by_id(data.client_id)
            if client is None:
                raise NotFoundException("CLIENT_NOT_FOUND")
            context.client = client
            return

        client = await self.clients_repo.get_client_by_phone(
            appointment_request.phone, session=context.session
        )
        if client is None:
            client = await self.clients_repo.create_client(
                CreateClient(
                    fullName=appointment_request.requesterName,
                    phone=appointment_request.phone,
                ),
                session=context.session,
            )

        context.client = client
