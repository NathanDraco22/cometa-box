from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.clients import (
    ClientInDb,
    ClientsRepository,
    CreateClient,
    UpdateClient,
)
from responses.v1.list_response import ListResponse


class ClientsController:
    def __init__(self, clients_repo: ClientsRepository) -> None:
        self.clients_repo = clients_repo

    async def create_client(self, body: CreateClient) -> ClientInDb:
        return await self.clients_repo.create_client(body)

    async def get_all_clients(
        self,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[ClientInDb]:
        clients = await self.clients_repo.get_clients(
            search=search, limit=limit, offset=offset
        )
        return ListResponse(count=len(clients), data=clients)

    async def get_client_by_id(self, client_id: str) -> ClientInDb:
        client = await self.clients_repo.get_client_by_id(client_id)
        if client is None:
            raise NotFoundException("CLIENT_NOT_FOUND")
        return client

    async def update_client_by_id(
        self, client_id: str, body: UpdateClient
    ) -> ClientInDb:
        updated_client = await self.clients_repo.update_client_by_id(
            client_id, body
        )
        if updated_client is None:
            raise NotFoundException("CLIENT_NOT_FOUND")
        return updated_client

    async def delete_client_by_id(self, client_id: str) -> ClientInDb:
        deleted_client = await self.clients_repo.delete_client_by_id(
            client_id
        )
        if deleted_client is None:
            raise NotFoundException("CLIENT_NOT_FOUND")
        return deleted_client


clients_controller = ClientsController(
    clients_repo=ClientsRepository.get_instance(),
)
