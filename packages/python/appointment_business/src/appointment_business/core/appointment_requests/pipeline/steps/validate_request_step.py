from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.appointment_requests import (
    AppointmentRequestPolicy,
)

from ..base import PipelineStep
from ..context import ApproveAppointmentRequestContext


class ValidateRequestStep(PipelineStep[ApproveAppointmentRequestContext]):
    def __init__(self, appointment_requests_repo) -> None:
        self.appointment_requests_repo = appointment_requests_repo

    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        appointment_request = (
            await self.appointment_requests_repo.get_appointment_request_by_id(
                context.appointment_request_id,
                session=context.session,
            )
        )
        if appointment_request is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")

        decision = AppointmentRequestPolicy(
            appointment_request.status
        ).can_approve()
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "REQUEST_NOT_PENDING", decision.reason
            )

        context.appointment_request = appointment_request
