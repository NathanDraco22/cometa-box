from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.users import UserPolicy

from ..base import PipelineStep
from ..context import ApproveAppointmentRequestContext


class ValidateAssigneeStep(PipelineStep[ApproveAppointmentRequestContext]):
    def __init__(self, users_repo) -> None:
        self.users_repo = users_repo

    async def execute(self, context: ApproveAppointmentRequestContext) -> None:
        assigned_user_id = context.request_data.assigned_user_id
        user = await self.users_repo.get_user_by_id(
            assigned_user_id, session=context.session
        )
        if user is None:
            raise NotFoundException("ASSIGNED_USER_NOT_FOUND")

        policy = UserPolicy(
            user_id=user.id,
            role=user.role,
            access_level=user.accessLevel,
            can_receive_appointments=user.canReceiveAppointments,
            is_active=user.isActive,
            is_deleted=user.isDeleted,
        )
        if not policy.can_receive_appointments():
            raise BusinessRuleException(
                "ASSIGNED_USER_CANNOT_RECEIVE_APPOINTMENTS",
                (
                    "El usuario asignado no está activo o no está habilitado "
                    "para recibir citas."
                ),
            )

        context.assigned_user = user
