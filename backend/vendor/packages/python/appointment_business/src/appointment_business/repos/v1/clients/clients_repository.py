from typing import Any

from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.clients_datasource import ClientsDataSource
from .models.client_model import ClientInDb, CreateClient, UpdateClient


class ClientsRepository:
    _instance: "ClientsRepository|None" = None

    def __init__(self, clients_ds: ClientsDataSource):
        self.clients_ds = clients_ds

    @classmethod
    def get_instance(cls) -> "ClientsRepository":
        if cls._instance is None:
            cls._instance = cls(ClientsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(client: dict) -> list[str]:
        return SearchTools.generate_prefixes(
            client.get("fullName"),
            client.get("phone"),
            client.get("email"),
        )

    async def create_client(
        self, create_client: CreateClient, session: Any = None
    ) -> ClientInDb:
        data = create_client.model_dump()
        new_client = ClientInDb(
            id=UuidTool.generate_uuid(),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            searchPrefixes=self._build_search_prefixes(data),
            **data,
        )

        if session is None:
            await self.clients_ds.create_client(new_client.model_dump())
        else:
            await self.clients_ds.create_client(
                new_client.model_dump(), session=session
            )
        return new_client

    async def get_all_clients(self) -> list[ClientInDb]:
        results = await self.clients_ds.get_all_clients()
        return [ClientInDb.model_validate(result) for result in results]

    async def get_clients(
        self,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[ClientInDb]:
        clients = (
            await self.search_clients(search)
            if search
            else await self.get_all_clients()
        )

        if offset:
            clients = clients[offset:]
        if limit is not None:
            clients = clients[:limit]
        return clients

    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        result = await self.clients_ds.get_client_by_id(client_id)

        if result is None:
            return None

        return ClientInDb.model_validate(result)

    async def get_client_by_phone(
        self, phone: str, session: Any = None
    ) -> ClientInDb | None:
        result = (
            await self.clients_ds.get_client_by_phone(phone, session=session)
            if session is not None
            else await self.clients_ds.get_client_by_phone(phone)
        )

        if result is None:
            return None

        return ClientInDb.model_validate(result)

    async def search_clients(self, query: str) -> list[ClientInDb]:
        results = await self.clients_ds.search_clients(query)
        return [ClientInDb.model_validate(result) for result in results]

    async def update_client_by_id(
        self, client_id: str, client: UpdateClient
    ) -> ClientInDb | None:
        data = client.model_dump(exclude_unset=True)

        if not data:
            return await self.get_client_by_id(client_id)

        existing_client = await self.get_client_by_id(client_id)
        if existing_client is None:
            return None

        merged = {**existing_client.model_dump(), **data}
        data["searchPrefixes"] = self._build_search_prefixes(merged)
        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = await self.clients_ds.update_client_by_id(client_id, data)

        if result is None:
            return None

        return ClientInDb.model_validate(result)

    async def delete_client_by_id(self, client_id: str) -> ClientInDb | None:
        result = await self.clients_ds.delete_client_by_id(client_id)

        if result is None:
            return None

        return ClientInDb.model_validate(result)
