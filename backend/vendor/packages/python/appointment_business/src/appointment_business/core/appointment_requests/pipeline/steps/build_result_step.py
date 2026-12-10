from appointment_business.core.exceptions import BusinessRuleException

from ..base import PipelineStep
from ..context import (
    ApproveAppointmentRequestContext,
    ApproveAppointmentRequestResult,
)


class BuildResultStep(PipelineStep[ApproveAppointmentRequestContext]):
    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        if (
            context.appointment is None
            or context.client is None
            or context.appointment_request is None
        ):
            raise BusinessRuleException(
                "APPROVAL_PIPELINE_RESULT_MISSING",
                "El pipeline terminó sin cita, cliente o solicitud.",
            )

        context.result = ApproveAppointmentRequestResult(
            appointment=context.appointment,
            client=context.client,
            request=context.appointment_request,
        )
