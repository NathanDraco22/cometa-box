from typing import Any

from onion_auth import CounterManager, SysPasswordHasher

from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.tools import SearchTools, TimeTools

from .data.users_datasource import UsersDataSource
from .models.user_model import CreateUser, UpdateUser, UserInDb


class UsersRepository:
    _instance: "UsersRepository|None" = None

    def __init__(self, users_ds: UsersDataSource):
        self.users_ds = users_ds

    @classmethod
    def get_instance(cls) -> "UsersRepository":
        if cls._instance is None:
            cls._instance = cls(UsersDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(user: dict) -> list[str]:
        return SearchTools.generate_prefixes(
            user.get("fullName"),
            user.get("username"),
            user.get("email"),
            user.get("phone"),
        )

    def _counter_manager(self) -> CounterManager:
        return CounterManager(CountersRepository.get_instance())

    async def create_user(self, create_user: CreateUser) -> UserInDb:
        user_data = create_user.model_dump()
        user_data["password"] = SysPasswordHasher.hash_password(create_user.password)

        new_user = UserInDb(
            id=await self._counter_manager().next_user_id(),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            searchPrefixes=self._build_search_prefixes(user_data),
            **user_data,
        )

        data = new_user.model_dump()
        # ``password`` is excluded from serialization, so persist it explicitly.
        data["password"] = new_user.password

        await self.users_ds.create_user(data)
        return new_user

    async def get_all_users(self) -> list[UserInDb]:
        results = await self.users_ds.get_all_users()
        return [UserInDb.model_validate(result) for result in results]

    async def get_users(
        self,
        search: str | None = None,
        default_branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[UserInDb]:
        users = (
            await self.search_users(search) if search else await self.get_all_users()
        )

        if default_branch_id is not None:
            users = [
                user
                for user in users
                if user.defaultBranchId == default_branch_id
            ]

        if offset:
            users = users[offset:]
        if limit is not None:
            users = users[:limit]
        return users

    async def get_user_by_id(
        self, user_id: str, session: Any = None
    ) -> UserInDb | None:
        result = (
            await self.users_ds.get_user_by_id(user_id, session=session)
            if session is not None
            else await self.users_ds.get_user_by_id(user_id)
        )

        if result is None:
            return None

        return UserInDb.model_validate(result)

    async def get_user_by_username(self, username: str) -> UserInDb | None:
        result = await self.users_ds.get_user_by_username(username)

        if result is None:
            return None

        return UserInDb.model_validate(result)

    async def get_user_by_email(self, email: str) -> UserInDb | None:
        result = await self.users_ds.get_user_by_email(email)

        if result is None:
            return None

        return UserInDb.model_validate(result)

    async def get_user_by_phone(self, phone: str) -> UserInDb | None:
        result = await self.users_ds.get_user_by_phone(phone)

        if result is None:
            return None

        return UserInDb.model_validate(result)

    async def search_users(self, query: str) -> list[UserInDb]:
        results = await self.users_ds.search_users(query)
        return [UserInDb.model_validate(result) for result in results]

    async def update_user_by_id(
        self, user_id: str, user: UpdateUser
    ) -> UserInDb | None:
        data = user.model_dump(exclude_unset=True)

        if "password" in data:
            if data["password"] is None:
                data.pop("password")
            else:
                data["password"] = SysPasswordHasher.hash_password(data["password"])

        if not data:
            return await self.get_user_by_id(user_id)

        existing_user = await self.get_user_by_id(user_id)
        if existing_user is None:
            return None

        merged = {**existing_user.model_dump(), **data}
        data["searchPrefixes"] = self._build_search_prefixes(merged)
        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = await self.users_ds.update_user_by_id(user_id, data)

        if result is None:
            return None

        return UserInDb.model_validate(result)

    async def delete_user_by_id(self, user_id: str) -> UserInDb | None:
        result = await self.users_ds.delete_user_by_id(user_id)

        if result is None:
            return None

        return UserInDb.model_validate(result)
