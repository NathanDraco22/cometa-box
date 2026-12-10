from ..base import PipelineStep
from ..context import ApproveAppointmentRequestContext


class ValidateTimeSlotStep(PipelineStep[ApproveAppointmentRequestContext]):
    def __init__(self, appointments_repo) -> None:
        self.appointments_repo = appointments_repo

    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        data = context.request_data
        appointment_request = context.appointment_request

        await self.appointments_repo.assert_slot_available(
            start_at=data.start_at,
            end_at=data.end_at,
            assigned_user_id=data.assigned_user_id,
            rrule=data.rrule,
            session=context.session,
            exclude_appointment_id=(
                appointment_request.resolvedAppointmentId
                if appointment_request is not None
                else None
            ),
        )
