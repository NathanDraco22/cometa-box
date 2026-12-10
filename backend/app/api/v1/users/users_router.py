from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.users import CreateUser, UpdateUser, UserInDb
from middleware.depends import require_admin_user, require_branch
from responses.v1.list_response import ListResponse

from .users_controller import users_controller

users_router = APIRouter(
    tags=["usersV1"],
    dependencies=[Depends(require_branch), Depends(require_admin_user)],
)


@users_router.post("")
async def create_user(body: CreateUser) -> UserInDb:
    return await users_controller.create_user(body)


@users_router.get("")
async def get_all_users(
    search: str | None = None,
    defaultBranchId: str | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[UserInDb]:
    return await users_controller.get_all_users(
        search=search,
        defaultBranchId=defaultBranchId,
        limit=limit,
        offset=offset,
    )


@users_router.get("/{user_id}")
async def get_user_by_id(user_id: str) -> UserInDb:
    return await users_controller.get_user_by_id(user_id)


@users_router.patch("/{user_id}")
async def update_user_by_id(
    user_id: str, body: UpdateUser
) -> UserInDb:
    return await users_controller.update_user_by_id(user_id, body)


@users_router.delete("/{user_id}")
async def delete_user_by_id(user_id: str) -> UserInDb:
    return await users_controller.delete_user_by_id(user_id)
