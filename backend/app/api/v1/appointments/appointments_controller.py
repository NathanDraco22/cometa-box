from appointment_business.core.app_notifier import AppNotifier
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.users import UserPolicy
from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    AppointmentsRepository,
    CreateAppointment,
    UpdateAppointment,
)
from appointment_business.repos.v1.users import UserInDb, UsersRepository
from appointment_business.tools import TimeTools
from responses.v1.list_response import ListResponse

DEFAULT_RANGE_MS = 366 * 24 * 60 * 60 * 1000


def _user_policy(user: UserInDb) -> UserPolicy:
    return UserPolicy(
        user_id=user.id,
        role=user.role,
        access_level=user.accessLevel,
        can_receive_appointments=user.canReceiveAppointments,
        is_active=user.isActive,
        is_deleted=user.isDeleted,
    )


class AppointmentsController:
    def __init__(
        self,
        appointments_repo: AppointmentsRepository,
        users_repo: UsersRepository | None = None,
        notifier: AppNotifier | None = None,
    ) -> None:
        self.appointments_repo = appointments_repo
        self.users_repo = users_repo or UsersRepository.get_instance()
        self.notifier = notifier or AppNotifier()

    async def _assignee_chat_id(self, assigned_user_id: str) -> str | None:
        user = await self.users_repo.get_user_by_id(assigned_user_id)
        return user.telegramChatId if user is not None else None

    async def create_appointment(
        self, body: CreateAppointment, current_user: UserInDb
    ) -> AppointmentInDb:
        policy = _user_policy(current_user)
        if (
            not policy.can_manage_all_appointments()
            and body.assignedUserId != current_user.id
        ):
            raise BusinessRuleException(
                "APPOINTMENT_ASSIGNMENT_NOT_ALLOWED",
                "Un usuario staff solo puede asignarse citas a sí mismo.",
            )

        secured_body = body.model_copy(
            update={"createdByUserId": current_user.id}
        )
        appointment = await self.appointments_repo.create_appointment(
            secured_body
        )
        await self.notifier.notify_appointment_created(
            appointment,
            await self._assignee_chat_id(appointment.assignedUserId),
        )
        return appointment

    async def get_appointments(
        self,
        search: str | None = None,
        startFrom: int | None = None,
        startTo: int | None = None,
        expandRecurrence: bool = False,
        assignedUserId: str | None = None,
        status: str | None = None,
        branchId: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[AppointmentInDb]:
        start_ms = startFrom if startFrom is not None else 0
        if startTo is not None:
            end_ms = startTo
        elif startFrom is not None:
            end_ms = startFrom + DEFAULT_RANGE_MS
        else:
            end_ms = (
                TimeTools.get_now_in_milliseconds() + DEFAULT_RANGE_MS
            )

        appointments = (
            await self.appointments_repo.get_appointments_in_range(
                start_ms,
                end_ms,
                assigned_user_id=assignedUserId,
                expand_recurrence=expandRecurrence,
                search=search,
                status=status,
                branch_id=branchId,
                limit=limit,
                offset=offset,
            )
        )
        return ListResponse(count=len(appointments), data=appointments)

    async def get_all_appointments(self) -> ListResponse[AppointmentInDb]:
        appointments = await self.appointments_repo.get_all_appointments()
        return ListResponse(count=len(appointments), data=appointments)

    async def get_appointment_by_id(
        self, appointment_id: str
    ) -> AppointmentInDb:
        appointment = await self.appointments_repo.get_appointment_by_id(
            appointment_id
        )
        if appointment is None:
            raise NotFoundException("APPOINTMENT_NOT_FOUND")
        return appointment

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        body: UpdateAppointment,
        current_user: UserInDb,
    ) -> AppointmentInDb:
        existing = await self.appointments_repo.get_appointment_by_id(
            appointment_id
        )
        if existing is None:
            raise NotFoundException("APPOINTMENT_NOT_FOUND")

        decision = _user_policy(current_user).can_modify_appointment(
            existing.assignedUserId
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "APPOINTMENT_NOT_ASSIGNED",
                decision.reason,
            )

        policy = _user_policy(current_user)
        if (
            body.assignedUserId is not None
            and not policy.can_manage_all_appointments()
            and body.assignedUserId != current_user.id
        ):
            raise BusinessRuleException(
                "APPOINTMENT_ASSIGNMENT_NOT_ALLOWED",
                "Un usuario staff solo puede asignarse citas a sí mismo.",
            )

        updated = await self.appointments_repo.update_appointment_by_id(
            appointment_id, body
        )
        if updated is None:
            raise NotFoundException("APPOINTMENT_NOT_FOUND")

        changed_fields = body.model_fields_set
        if updated.status == "cancelled" and "status" in changed_fields:
            await self.notifier.notify_appointment_cancelled(
                updated,
                await self._assignee_chat_id(updated.assignedUserId),
            )
        elif changed_fields & {
            "startAt",
            "endAt",
            "assignedUserId",
            "rrule",
        }:
            await self.notifier.notify_appointment_rescheduled(
                updated,
                await self._assignee_chat_id(updated.assignedUserId),
            )

        return updated

    async def delete_appointment_by_id(
        self, appointment_id: str, current_user: UserInDb
    ) -> AppointmentInDb:
        existing = await self.appointments_repo.get_appointment_by_id(
            appointment_id
        )
        if existing is None:
            raise NotFoundException("APPOINTMENT_NOT_FOUND")

        decision = _user_policy(current_user).can_modify_appointment(
            existing.assignedUserId
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "APPOINTMENT_NOT_ASSIGNED",
                decision.reason,
            )

        deleted = await self.appointments_repo.delete_appointment_by_id(
            appointment_id
        )
        if deleted is None:
            raise NotFoundException("APPOINTMENT_NOT_FOUND")

        await self.notifier.notify_appointment_cancelled(
            deleted,
            await self._assignee_chat_id(deleted.assignedUserId),
        )
        return deleted


appointments_controller = AppointmentsController(
    appointments_repo=AppointmentsRepository.get_instance(),
)
