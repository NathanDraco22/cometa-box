from typing import Any

from appointment_business.core.branches import BranchResolver
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.appointments import AppointmentPolicy
from appointment_business.tools import RRuleTools, SearchTools, TimeTools, UuidTool

from .data.appointments_datasource import AppointmentsDataSource
from .models.appointment_model import (
    AppointmentInDb,
    CreateAppointment,
    UpdateAppointment,
)

# Recurrence occurrences are only expanded inside a bounded window to keep the
# overlap query predictable. 90 days on each side is enough for daily/weekly
# series and avoids expanding unbounded rules.
RECURRENCE_WINDOW_MS = 90 * 24 * 60 * 60 * 1000


class AppointmentsRepository:
    _instance: "AppointmentsRepository|None" = None

    def __init__(
        self,
        appointments_ds: AppointmentsDataSource,
        branch_resolver: BranchResolver | None = None,
    ):
        self.appointments_ds = appointments_ds
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    async def _validate_branch_query(self, branch_id: str | None) -> None:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)

    @classmethod
    def get_instance(cls) -> "AppointmentsRepository":
        if cls._instance is None:
            cls._instance = cls(AppointmentsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(appointment: dict) -> list[str]:
        return SearchTools.generate_prefixes(
            appointment.get("title"),
            appointment.get("reason"),
            appointment.get("serviceType"),
            appointment.get("clientName"),
            appointment.get("clientPhone"),
        )

    @staticmethod
    def _policy_from_document(document: dict[str, Any]) -> AppointmentPolicy:
        return AppointmentPolicy(
            status=document.get("status", "scheduled"),
            start_at=document["startAt"],
            end_at=document["endAt"],
            rrule=document.get("rrule"),
            is_deleted=document.get("isDeleted", False),
            is_recurrence_exception=document.get(
                "isRecurrenceException", False
            ),
        )

    @staticmethod
    def _validate_time_and_rule(
        start_at: int, end_at: int, rrule: str | None
    ) -> None:
        policy = AppointmentPolicy(
            status="scheduled",
            start_at=start_at,
            end_at=end_at,
            rrule=rrule,
        )
        range_decision = policy.validate_time_range(start_at, end_at)
        if not range_decision.allowed:
            raise BusinessRuleException(
                range_decision.code or "INVALID_TIME_RANGE",
                range_decision.reason,
            )

        rule_decision = policy.validate_rrule(rrule)
        if not rule_decision.allowed:
            raise BusinessRuleException(
                rule_decision.code or "INVALID_RRULE",
                rule_decision.reason,
            )

    @staticmethod
    def _expand_overlap_ranges(
        document: dict[str, Any],
        window_start: int,
        window_end: int,
    ) -> list[tuple[int, int]]:
        policy = AppointmentsRepository._policy_from_document(document)
        duration = max(0, document["endAt"] - document["startAt"])

        if policy.is_recurring() and not policy.is_exception_occurrence():
            occurrences = RRuleTools.expand(
                policy.rrule,
                document["startAt"],
                window_start,
                window_end,
                document.get("recurrenceExceptionDates"),
            )
            return [(occurrence, occurrence + duration) for occurrence in occurrences]

        return [(document["startAt"], document["endAt"])]

    async def assert_slot_available(
        self,
        *,
        start_at: int,
        end_at: int,
        assigned_user_id: str,
        rrule: str | None = None,
        session: Any = None,
        exclude_appointment_id: str | None = None,
        exclude_series_id: str | None = None,
    ) -> None:
        """Validate the range, the RRULE and the assignee's calendar."""
        self._validate_time_and_rule(start_at, end_at, rrule)

        window_start = start_at - RECURRENCE_WINDOW_MS
        window_end = end_at + RECURRENCE_WINDOW_MS

        candidates = (
            await self.appointments_ds.get_appointments_for_overlap(
                window_start,
                window_end,
                assigned_user_id,
                session=session,
            )
            if session is not None
            else await self.appointments_ds.get_appointments_for_overlap(
                window_start,
                window_end,
                assigned_user_id,
            )
        )

        ranges: list[tuple[int, int]] = []
        for candidate in candidates:
            if candidate.get("assignedUserId") != assigned_user_id:
                continue

            candidate_id = candidate.get("id")
            if (
                exclude_appointment_id is not None
                and candidate_id == exclude_appointment_id
            ):
                continue
            if (
                exclude_series_id is not None
                and candidate.get("recurrenceSeriesId") == exclude_series_id
            ):
                continue

            policy = self._policy_from_document(candidate)
            if not policy.is_active_for_overlap():
                continue

            ranges.extend(
                self._expand_overlap_ranges(
                    candidate,
                    window_start,
                    window_end,
                )
            )

        checker = AppointmentPolicy(
            status="scheduled",
            start_at=start_at,
            end_at=end_at,
        )
        if checker.has_overlap(start_at, end_at, ranges):
            raise BusinessRuleException(
                "APPOINTMENT_OVERLAP",
                (
                    "El usuario asignado ya tiene una cita que se solapa con "
                    f"el rango [{start_at}, {end_at})."
                ),
            )

    async def create_appointment(
        self,
        create_appointment: CreateAppointment,
        session: Any = None,
    ) -> AppointmentInDb:
        requested_branch = (
            create_appointment.branchId
            if "branchId" in create_appointment.model_fields_set
            else None
        )
        branch_id = await self.branch_resolver.resolve(requested_branch)

        data = create_appointment.model_dump()
        data["branchId"] = branch_id

        await self.assert_slot_available(
            start_at=data["startAt"],
            end_at=data["endAt"],
            assigned_user_id=data["assignedUserId"],
            rrule=data.get("rrule"),
            session=session,
        )

        new_appointment = AppointmentInDb(
            id=UuidTool.generate_uuid(),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            searchPrefixes=self._build_search_prefixes(data),
            **data,
        )

        if session is None:
            await self.appointments_ds.create_appointment(
                new_appointment.model_dump()
            )
        else:
            await self.appointments_ds.create_appointment(
                new_appointment.model_dump(), session=session
            )
        return new_appointment

    async def get_all_appointments(self) -> list[AppointmentInDb]:
        results = await self.appointments_ds.get_all_appointments()
        return [AppointmentInDb.model_validate(result) for result in results]

    async def get_appointment_by_id(
        self, appointment_id: str
    ) -> AppointmentInDb | None:
        result = await self.appointments_ds.get_appointment_by_id(appointment_id)

        if result is None:
            return None

        return AppointmentInDb.model_validate(result)

    async def get_appointments_in_range(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str | None = None,
        expand_recurrence: bool = False,
        search: str | None = None,
        status: str | None = None,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
        session: Any = None,
    ) -> list[AppointmentInDb]:
        await self._validate_branch_query(branch_id)
        extra_kwargs: dict[str, Any] = {}
        if branch_id is not None:
            extra_kwargs["branch_id"] = branch_id

        documents = (
            await self.appointments_ds.get_appointments_in_range(
                start_ms,
                end_ms,
                assigned_user_id=assigned_user_id,
                status=status,
                search=search,
                session=session,
                **extra_kwargs,
            )
            if session is not None
            else await self.appointments_ds.get_appointments_in_range(
                start_ms,
                end_ms,
                assigned_user_id=assigned_user_id,
                status=status,
                search=search,
                **extra_kwargs,
            )
        )

        appointments: list[AppointmentInDb] = []
        for document in documents:
            appointment = AppointmentInDb.model_validate(document)
            if appointment.isDeleted:
                continue

            if (
                expand_recurrence
                and appointment.rrule
                and not appointment.isRecurrenceException
            ):
                duration = max(
                    0, appointment.endAt - appointment.startAt
                )
                occurrences = RRuleTools.expand(
                    appointment.rrule,
                    appointment.startAt,
                    start_ms,
                    end_ms,
                    appointment.recurrenceExceptionDates,
                )
                for occurrence in occurrences:
                    appointments.append(
                        appointment.model_copy(
                            update={
                                "startAt": occurrence,
                                "endAt": occurrence + duration,
                                "originalStartAt": appointment.startAt,
                                "recurrenceSeriesId": (
                                    appointment.recurrenceSeriesId
                                    or appointment.id
                                ),
                            }
                        )
                    )
                continue

            if (
                appointment.endAt > start_ms
                and appointment.startAt < end_ms
            ):
                appointments.append(appointment)

        appointments.sort(key=lambda item: item.startAt)

        if offset:
            appointments = appointments[offset:]
        if limit is not None:
            appointments = appointments[:limit]

        return appointments

    async def search_appointments(self, query: str) -> list[AppointmentInDb]:
        results = await self.appointments_ds.search_appointments(query)
        return [AppointmentInDb.model_validate(result) for result in results]

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: UpdateAppointment,
        session: Any = None,
    ) -> AppointmentInDb | None:
        data = appointment.model_dump(exclude_unset=True)

        existing_appointment = await self.get_appointment_by_id(appointment_id)
        if existing_appointment is None:
            return None

        await self.branch_resolver.assert_document_branch(
            existing_appointment.branchId
        )

        if not data:
            return existing_appointment

        if "branchId" in appointment.model_fields_set:
            data["branchId"] = await self.branch_resolver.resolve(
                appointment.branchId
            )

        merged = {**existing_appointment.model_dump(), **data}
        self._validate_time_and_rule(
            merged["startAt"], merged["endAt"], merged.get("rrule")
        )

        slot_changed = any(
            field in data
            for field in (
                "startAt",
                "endAt",
                "assignedUserId",
                "rrule",
                "recurrenceExceptionDates",
            )
        )

        if slot_changed:
            await self.assert_slot_available(
                start_at=merged["startAt"],
                end_at=merged["endAt"],
                assigned_user_id=merged["assignedUserId"],
                rrule=merged.get("rrule"),
                session=session,
                exclude_appointment_id=appointment_id,
                exclude_series_id=(
                    existing_appointment.recurrenceSeriesId
                    or (
                        existing_appointment.id
                        if existing_appointment.rrule
                        else None
                    )
                ),
            )

        next_status = data.get("status")
        if next_status is not None and next_status != existing_appointment.status:
            policy = self._policy_from_document(
                existing_appointment.model_dump()
            )
            decision = policy.can_transition_status(next_status)
            if not decision.allowed:
                raise BusinessRuleException(
                    decision.code or "INVALID_STATUS_TRANSITION",
                    decision.reason,
                )
            if next_status == "confirmed":
                data["confirmedAt"] = TimeTools.get_now_in_milliseconds()

        data["searchPrefixes"] = self._build_search_prefixes(merged)
        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = (
            await self.appointments_ds.update_appointment_by_id(
                appointment_id, data, session=session
            )
            if session is not None
            else await self.appointments_ds.update_appointment_by_id(
                appointment_id, data
            )
        )

        if result is None:
            return None

        return AppointmentInDb.model_validate(result)

    async def change_status_by_id(
        self,
        appointment_id: str,
        status: str,
        *,
        cancelled_reason: str | None = None,
        session: Any = None,
    ) -> AppointmentInDb | None:
        fields: dict[str, Any] = {"status": status}
        if cancelled_reason is not None:
            fields["cancelledReason"] = cancelled_reason

        return await self.update_appointment_by_id(
            appointment_id,
            UpdateAppointment(**fields),
            session=session,
        )

    async def delete_appointment_by_id(
        self, appointment_id: str
    ) -> AppointmentInDb | None:
        existing_appointment = await self.get_appointment_by_id(appointment_id)
        if existing_appointment is None:
            return None

        await self.branch_resolver.assert_document_branch(
            existing_appointment.branchId
        )

        result = await self.appointments_ds.delete_appointment_by_id(
            appointment_id
        )

        if result is None:
            return None

        return AppointmentInDb.model_validate(result)
