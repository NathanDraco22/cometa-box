from typing import Any

from appointment_business.services.mongo_collections.v1 import ClientsCollection


class ClientsDataSource:
    async def create_client(
        self, client: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = ClientsCollection.get_instance()
        await collection.create_client(client, session=session)
        return client

    async def get_all_clients(self) -> list[dict[str, Any]]:
        collection = ClientsCollection.get_instance()
        return await collection.fetch_all_clients()

    async def get_client_by_id(self, client_id: str) -> dict[str, Any] | None:
        collection = ClientsCollection.get_instance()
        return await collection.fetch_client_by_id(client_id)

    async def get_client_by_phone(
        self, phone: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ClientsCollection.get_instance()
        return await collection.fetch_client_by_phone(phone, session=session)

    async def search_clients(self, query: str) -> list[dict[str, Any]]:
        collection = ClientsCollection.get_instance()
        return await collection.search_clients(query)

    async def update_client_by_id(
        self, client_id: str, client: dict[str, Any]
    ) -> dict[str, Any] | None:
        collection = ClientsCollection.get_instance()
        return await collection.update_client_by_id(client_id, client)

    async def delete_client_by_id(self, client_id: str) -> dict[str, Any] | None:
        collection = ClientsCollection.get_instance()
        return await collection.delete_client_by_id(client_id)
