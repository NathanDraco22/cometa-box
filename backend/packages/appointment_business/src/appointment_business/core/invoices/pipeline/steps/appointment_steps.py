from appointment_business.repos.v1.appointments import UpdateAppointment

from ..base import PipelineStep
from ..context import CancelInvoiceContext, CompleteInvoiceContext


class LinkAppointmentStep(PipelineStep[CompleteInvoiceContext]):
    def __init__(self, appointments_repo) -> None:
        self.appointments_repo = appointments_repo

    def should_execute(self, context: CompleteInvoiceContext) -> bool:
        return (
            context.invoice is not None
            and context.invoice.appointmentId is not None
        )

    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None or invoice.appointmentId is None:
            return

        await self.appointments_repo.update_appointment_by_id(
            invoice.appointmentId,
            UpdateAppointment(invoiceId=invoice.id),
            session=context.session,
        )


class UnlinkAppointmentStep(PipelineStep[CancelInvoiceContext]):
    def __init__(self, appointments_repo) -> None:
        self.appointments_repo = appointments_repo

    def should_execute(self, context: CancelInvoiceContext) -> bool:
        return (
            context.invoice is not None
            and context.invoice.appointmentId is not None
        )

    async def execute(self, context: CancelInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None or invoice.appointmentId is None:
            return

        await self.appointments_repo.update_appointment_by_id(
            invoice.appointmentId,
            UpdateAppointment(invoiceId=None),
            session=context.session,
        )


__all__ = ["LinkAppointmentStep", "UnlinkAppointmentStep"]
