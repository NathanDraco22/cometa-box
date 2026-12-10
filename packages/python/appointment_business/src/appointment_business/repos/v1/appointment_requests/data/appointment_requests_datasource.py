from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    AppointmentRequestsCollection,
)


class AppointmentRequestsDataSource:
    async def create_appointment_request(
        self, appointment_request: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = AppointmentRequestsCollection.get_instance()
        await collection.create_appointment_request(
            appointment_request, session=session
        )
        return appointment_request

    async def get_all_appointment_requests(self) -> list[dict[str, Any]]:
        collection = AppointmentRequestsCollection.get_instance()
        return await collection.fetch_all_appointment_requests()

    async def get_appointment_requests(
        self,
        search: str | None = None,
        status: str | None = None,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = AppointmentRequestsCollection.get_instance()
        return await collection.fetch_appointment_requests(
            search=search,
            status=status,
            branch_id=branch_id,
            limit=limit,
            offset=offset,
        )

    async def get_appointment_request_by_id(
        self, appointment_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = AppointmentRequestsCollection.get_instance()
        return await collection.fetch_appointment_request_by_id(
            appointment_request_id, session=session
        )

    async def search_appointment_requests(
        self, query: str
    ) -> list[dict[str, Any]]:
        collection = AppointmentRequestsCollection.get_instance()
        return await collection.search_appointment_requests(query)

    async def update_appointment_request_by_id(
        self,
        appointment_request_id: str,
        appointment_request: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = AppointmentRequestsCollection.get_instance()
        return await collection.update_appointment_request_by_id(
            appointment_request_id, appointment_request, session=session
        )

    async def delete_appointment_request_by_id(
        self, appointment_request_id: str
    ) -> dict[str, Any] | None:
        collection = AppointmentRequestsCollection.get_instance()
        return await collection.delete_appointment_request_by_id(
            appointment_request_id
        )
