from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.clients import ClientInDb, CreateClient, UpdateClient
from middleware.depends import get_current_user, require_branch
from responses.v1.list_response import ListResponse

from .clients_controller import clients_controller

clients_router = APIRouter(
    tags=["clientsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@clients_router.post("")
async def create_client(body: CreateClient) -> ClientInDb:
    return await clients_controller.create_client(body)


@clients_router.get("")
async def get_all_clients(
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[ClientInDb]:
    return await clients_controller.get_all_clients(
        search=search, limit=limit, offset=offset
    )


@clients_router.get("/{client_id}")
async def get_client_by_id(client_id: str) -> ClientInDb:
    return await clients_controller.get_client_by_id(client_id)


@clients_router.patch("/{client_id}")
async def update_client_by_id(
    client_id: str, body: UpdateClient
) -> ClientInDb:
    return await clients_controller.update_client_by_id(client_id, body)


@clients_router.delete("/{client_id}")
async def delete_client_by_id(client_id: str) -> ClientInDb:
    return await clients_controller.delete_client_by_id(client_id)
