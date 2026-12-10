from appointment_business.core.exceptions import BusinessRuleException

from ..base import PipelineStep
from ..context import ApproveAppointmentRequestContext


class ApproveRequestStep(PipelineStep[ApproveAppointmentRequestContext]):
    def __init__(self, appointment_requests_repo) -> None:
        self.appointment_requests_repo = appointment_requests_repo

    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        appointment_request = context.appointment_request
        appointment = context.appointment
        client = context.client

        if (
            appointment_request is None
            or appointment is None
            or client is None
        ):
            raise BusinessRuleException(
                "APPROVAL_PIPELINE_CONTEXT_INCOMPLETE",
                "No hay cita o cliente para marcar la solicitud como aprobada.",
            )

        context.appointment_request = (
            await self.appointment_requests_repo.mark_approved(
                appointment_request.id,
                resolved_appointment_id=appointment.id,
                resolved_client_id=client.id,
                resolved_by_user_id=context.approved_by.id,
                session=context.session,
            )
        )
