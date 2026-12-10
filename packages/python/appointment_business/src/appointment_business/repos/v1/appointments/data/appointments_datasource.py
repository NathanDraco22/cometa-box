from typing import Any

from appointment_business.services.mongo_collections.v1 import AppointmentsCollection


class AppointmentsDataSource:
    async def create_appointment(
        self, appointment: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = AppointmentsCollection.get_instance()
        await collection.create_appointment(appointment, session=session)
        return appointment

    async def get_all_appointments(self) -> list[dict[str, Any]]:
        collection = AppointmentsCollection.get_instance()
        return await collection.fetch_all_appointments()

    async def get_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        collection = AppointmentsCollection.get_instance()
        return await collection.fetch_appointment_by_id(appointment_id)

    async def get_appointments_for_overlap(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        collection = AppointmentsCollection.get_instance()
        return await collection.fetch_appointments_for_overlap(
            start_ms,
            end_ms,
            assigned_user_id,
            session=session,
        )

    async def get_appointments_in_range(
        self,
        start_ms: int,
        end_ms: int,
        assigned_user_id: str | None = None,
        status: str | None = None,
        search: str | None = None,
        branch_id: str | None = None,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        collection = AppointmentsCollection.get_instance()
        return await collection.fetch_appointments_in_range(
            start_ms,
            end_ms,
            assigned_user_id=assigned_user_id,
            status=status,
            search=search,
            branch_id=branch_id,
            session=session,
        )

    async def search_appointments(self, query: str) -> list[dict[str, Any]]:
        collection = AppointmentsCollection.get_instance()
        return await collection.search_appointments(query)

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = AppointmentsCollection.get_instance()
        return await collection.update_appointment_by_id(
            appointment_id, appointment, session=session
        )

    async def delete_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        collection = AppointmentsCollection.get_instance()
        return await collection.delete_appointment_by_id(appointment_id)
