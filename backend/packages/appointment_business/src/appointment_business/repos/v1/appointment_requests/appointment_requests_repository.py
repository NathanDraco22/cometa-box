from typing import Any

from appointment_business.core.branches import BranchResolver
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.appointment_requests import (
    AppointmentRequestPolicy,
)
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.appointment_requests_datasource import AppointmentRequestsDataSource
from .models.appointment_request_model import (
    AppointmentRequestInDb,
    CreateAppointmentRequest,
    UpdateAppointmentRequest,
)


class AppointmentRequestsRepository:
    _instance: "AppointmentRequestsRepository|None" = None

    def __init__(
        self,
        appointment_requests_ds: AppointmentRequestsDataSource,
        branch_resolver: BranchResolver | None = None,
    ):
        self.appointment_requests_ds = appointment_requests_ds
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    async def _validate_branch_query(self, branch_id: str | None) -> None:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)

    @classmethod
    def get_instance(cls) -> "AppointmentRequestsRepository":
        if cls._instance is None:
            cls._instance = cls(AppointmentRequestsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(appointment_request: dict) -> list[str]:
        return SearchTools.generate_prefixes(
            appointment_request.get("requesterName"),
            appointment_request.get("phone"),
            appointment_request.get("reason"),
        )

    async def create_appointment_request(
        self,
        create_appointment_request: CreateAppointmentRequest,
        session: Any = None,
    ) -> AppointmentRequestInDb:
        requested_branch = (
            create_appointment_request.branchId
            if "branchId" in create_appointment_request.model_fields_set
            else None
        )
        branch_id = await self.branch_resolver.resolve(requested_branch)

        data = create_appointment_request.model_dump()
        data["branchId"] = branch_id
        new_appointment_request = AppointmentRequestInDb(
            id=UuidTool.generate_uuid(),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            searchPrefixes=self._build_search_prefixes(data),
            **data,
        )

        if session is None:
            await self.appointment_requests_ds.create_appointment_request(
                new_appointment_request.model_dump()
            )
        else:
            await self.appointment_requests_ds.create_appointment_request(
                new_appointment_request.model_dump(), session=session
            )
        return new_appointment_request

    async def get_all_appointment_requests(
        self,
    ) -> list[AppointmentRequestInDb]:
        results = (
            await self.appointment_requests_ds.get_all_appointment_requests()
        )
        return [
            AppointmentRequestInDb.model_validate(result) for result in results
        ]

    async def get_appointment_requests(
        self,
        search: str | None = None,
        status: str | None = None,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[AppointmentRequestInDb]:
        await self._validate_branch_query(branch_id)
        extra_kwargs: dict[str, Any] = {}
        if branch_id is not None:
            extra_kwargs["branch_id"] = branch_id

        results = await self.appointment_requests_ds.get_appointment_requests(
            search=search,
            status=status,
            limit=limit,
            offset=offset,
            **extra_kwargs,
        )
        return [
            AppointmentRequestInDb.model_validate(result) for result in results
        ]

    async def get_appointment_request_by_id(
        self, appointment_request_id: str, session: Any = None
    ) -> AppointmentRequestInDb | None:
        result = (
            await self.appointment_requests_ds.get_appointment_request_by_id(
                appointment_request_id, session=session
            )
            if session is not None
            else await self.appointment_requests_ds.get_appointment_request_by_id(
                appointment_request_id
            )
        )

        if result is None:
            return None

        return AppointmentRequestInDb.model_validate(result)

    async def search_appointment_requests(
        self, query: str
    ) -> list[AppointmentRequestInDb]:
        results = (
            await self.appointment_requests_ds.search_appointment_requests(
                query
            )
        )
        return [
            AppointmentRequestInDb.model_validate(result) for result in results
        ]

    async def update_appointment_request_by_id(
        self,
        appointment_request_id: str,
        appointment_request: UpdateAppointmentRequest,
        session: Any = None,
    ) -> AppointmentRequestInDb | None:
        data = appointment_request.model_dump(exclude_unset=True)

        existing_appointment_request = (
            await self.get_appointment_request_by_id(
                appointment_request_id, session=session
            )
        )
        if existing_appointment_request is None:
            return None

        await self.branch_resolver.assert_document_branch(
            existing_appointment_request.branchId
        )

        if not data:
            return existing_appointment_request

        if "branchId" in appointment_request.model_fields_set:
            data["branchId"] = await self.branch_resolver.resolve(
                appointment_request.branchId
            )

        merged = {**existing_appointment_request.model_dump(), **data}
        data["searchPrefixes"] = self._build_search_prefixes(merged)
        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = (
            await self.appointment_requests_ds.update_appointment_request_by_id(
                appointment_request_id, data, session=session
            )
            if session is not None
            else await self.appointment_requests_ds.update_appointment_request_by_id(
                appointment_request_id, data
            )
        )
        if result is None:
            return None

        return AppointmentRequestInDb.model_validate(result)

    async def _get_pending_appointment_request(
        self, appointment_request_id: str, session: Any
    ) -> AppointmentRequestInDb:
        appointment_request = await self.get_appointment_request_by_id(
            appointment_request_id, session=session
        )
        if appointment_request is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")

        await self.branch_resolver.assert_document_branch(
            appointment_request.branchId
        )

        decision = AppointmentRequestPolicy(
            appointment_request.status
        ).can_approve()
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "REQUEST_NOT_PENDING", decision.reason
            )

        return appointment_request

    async def mark_approved(
        self,
        appointment_request_id: str,
        *,
        resolved_appointment_id: str,
        resolved_client_id: str,
        resolved_by_user_id: str,
        resolved_at: int | None = None,
        session: Any = None,
    ) -> AppointmentRequestInDb:
        await self._get_pending_appointment_request(
            appointment_request_id, session
        )

        now = resolved_at or TimeTools.get_now_in_milliseconds()
        data = {
            "status": "approved",
            "resolvedAppointmentId": resolved_appointment_id,
            "resolvedClientId": resolved_client_id,
            "resolvedByUserId": resolved_by_user_id,
            "resolvedAt": now,
            "updatedAt": now,
        }

        result = (
            await self.appointment_requests_ds.update_appointment_request_by_id(
                appointment_request_id, data, session=session
            )
            if session is not None
            else await self.appointment_requests_ds.update_appointment_request_by_id(
                appointment_request_id, data
            )
        )
        if result is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")

        return AppointmentRequestInDb.model_validate(result)

    async def mark_rejected(
        self,
        appointment_request_id: str,
        *,
        rejection_reason: str,
        resolved_by_user_id: str,
        resolved_at: int | None = None,
        session: Any = None,
    ) -> AppointmentRequestInDb:
        appointment_request = await self.get_appointment_request_by_id(
            appointment_request_id, session=session
        )
        if appointment_request is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")

        await self.branch_resolver.assert_document_branch(
            appointment_request.branchId
        )

        decision = AppointmentRequestPolicy(
            appointment_request.status
        ).can_reject()
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "REQUEST_NOT_PENDING", decision.reason
            )

        now = resolved_at or TimeTools.get_now_in_milliseconds()
        data = {
            "status": "rejected",
            "rejectionReason": rejection_reason,
            "resolvedByUserId": resolved_by_user_id,
            "resolvedAt": now,
            "updatedAt": now,
        }

        result = (
            await self.appointment_requests_ds.update_appointment_request_by_id(
                appointment_request_id, data, session=session
            )
            if session is not None
            else await self.appointment_requests_ds.update_appointment_request_by_id(
                appointment_request_id, data
            )
        )
        if result is None:
            raise NotFoundException("APPOINTMENT_REQUEST_NOT_FOUND")

        return AppointmentRequestInDb.model_validate(result)

    async def delete_appointment_request_by_id(
        self, appointment_request_id: str
    ) -> AppointmentRequestInDb | None:
        existing = await self.get_appointment_request_by_id(
            appointment_request_id
        )
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)

        result = (
            await self.appointment_requests_ds.delete_appointment_request_by_id(
                appointment_request_id
            )
        )

        if result is None:
            return None

        return AppointmentRequestInDb.model_validate(result)
