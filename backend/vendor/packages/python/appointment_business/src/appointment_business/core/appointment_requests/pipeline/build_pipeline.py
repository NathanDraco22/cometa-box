from appointment_business.core.appointment_requests.pipeline.base import Pipeline
from appointment_business.core.appointment_requests.pipeline.context import (
    ApproveAppointmentRequestContext,
)
from appointment_business.core.appointment_requests.pipeline.steps import (
    ApproveRequestStep,
    BuildResultStep,
    PersistAppointmentStep,
    ResolveOrCreateClientStep,
    ValidateAssigneeStep,
    ValidateRequestStep,
    ValidateTimeSlotStep,
)
from appointment_business.repos.v1.appointment_requests import (
    AppointmentRequestsRepository,
)
from appointment_business.repos.v1.appointments import AppointmentsRepository
from appointment_business.repos.v1.clients import ClientsRepository
from appointment_business.repos.v1.users import UsersRepository


def build_approve_appointment_request_pipeline(
    appointment_requests_repo: AppointmentRequestsRepository | None = None,
    users_repo: UsersRepository | None = None,
    appointments_repo: AppointmentsRepository | None = None,
    clients_repo: ClientsRepository | None = None,
) -> Pipeline[ApproveAppointmentRequestContext]:
    appointment_requests_repo = (
        appointment_requests_repo or AppointmentRequestsRepository.get_instance()
    )
    users_repo = users_repo or UsersRepository.get_instance()
    appointments_repo = appointments_repo or AppointmentsRepository.get_instance()
    clients_repo = clients_repo or ClientsRepository.get_instance()

    return Pipeline(
        [
            ValidateRequestStep(appointment_requests_repo),
            ValidateAssigneeStep(users_repo),
            ValidateTimeSlotStep(appointments_repo),
            ResolveOrCreateClientStep(clients_repo),
            PersistAppointmentStep(appointments_repo),
            ApproveRequestStep(appointment_requests_repo),
            BuildResultStep(),
        ]
    )
