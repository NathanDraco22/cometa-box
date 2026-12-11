from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.appointments import CreateAppointment

from ..base import PipelineStep
from ..context import ApproveAppointmentRequestContext


class PersistAppointmentStep(
    PipelineStep[ApproveAppointmentRequestContext]
):
    def __init__(self, appointments_repo) -> None:
        self.appointments_repo = appointments_repo

    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        data = context.request_data
        appointment_request = context.appointment_request
        client = context.client
        assigned_user = context.assigned_user

        if appointment_request is None or client is None or assigned_user is None:
            raise BusinessRuleException(
                "APPROVAL_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan datos de la solicitud, el cliente o el asignado.",
            )

        create_appointment = CreateAppointment(
            branchId=data.branch_id or appointment_request.branchId,
            title=data.title or f"Cita de {client.fullName}",
            reason=appointment_request.reason,
            serviceType=data.service_type,
            modality=data.modality or "in_person",
            location=data.location,
            priority=data.priority or "normal",
            clientId=client.id,
            clientName=client.fullName,
            clientPhone=client.phone,
            assignedUserId=assigned_user.id,
            assignedUserName=assigned_user.fullName,
            createdByUserId=context.approved_by.id,
            startAt=data.start_at,
            endAt=data.end_at,
            status="scheduled",
            notes=data.notes,
            internalNotes=data.internal_notes,
            sourceRequestId=appointment_request.id,
            rrule=data.rrule,
            recurrenceSeriesId=data.recurrence_series_id,
            recurrenceExceptionDates=data.recurrence_exception_dates,
            isRecurrenceException=data.is_recurrence_exception,
            originalStartAt=data.original_start_at,
        )

        context.appointment = await self.appointments_repo.create_appointment(
            create_appointment, session=context.session
        )
