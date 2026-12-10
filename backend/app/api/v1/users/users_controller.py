from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.users import (
    CreateUser,
    UpdateUser,
    UserInDb,
    UsersRepository,
)
from responses.v1.list_response import ListResponse


class UsersController:
    def __init__(self, users_repo: UsersRepository) -> None:
        self.users_repo = users_repo

    async def create_user(self, body: CreateUser) -> UserInDb:
        return await self.users_repo.create_user(body)

    async def get_all_users(
        self,
        search: str | None = None,
        defaultBranchId: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[UserInDb]:
        users = await self.users_repo.get_users(
            search=search,
            default_branch_id=defaultBranchId,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(users), data=users)

    async def get_user_by_id(self, user_id: str) -> UserInDb:
        user = await self.users_repo.get_user_by_id(user_id)
        if user is None:
            raise NotFoundException("USER_NOT_FOUND")
        return user

    async def update_user_by_id(
        self, user_id: str, body: UpdateUser
    ) -> UserInDb:
        updated_user = await self.users_repo.update_user_by_id(
            user_id, body
        )
        if updated_user is None:
            raise NotFoundException("USER_NOT_FOUND")
        return updated_user

    async def delete_user_by_id(self, user_id: str) -> UserInDb:
        deleted_user = await self.users_repo.delete_user_by_id(user_id)
        if deleted_user is None:
            raise NotFoundException("USER_NOT_FOUND")
        return deleted_user


users_controller = UsersController(
    users_repo=UsersRepository.get_instance(),
)
