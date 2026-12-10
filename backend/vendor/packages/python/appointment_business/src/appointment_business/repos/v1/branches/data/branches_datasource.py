from typing import Any

from appointment_business.services.mongo_collections.v1 import BranchesCollection


class BranchesDataSource:
    async def create_branch(
        self, branch: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = BranchesCollection.get_instance()
        await collection.create_branch(branch, session=session)
        return branch

    async def get_all_branches(
        self, is_active: bool | None = None
    ) -> list[dict[str, Any]]:
        collection = BranchesCollection.get_instance()
        return await collection.fetch_all_branches(is_active=is_active)

    async def get_branch_by_id(
        self, branch_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = BranchesCollection.get_instance()
        return await collection.fetch_branch_by_id(branch_id, session=session)

    async def update_branch_by_id(
        self,
        branch_id: str,
        branch: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = BranchesCollection.get_instance()
        return await collection.update_branch_by_id(
            branch_id, branch, session=session
        )

    async def delete_branch_by_id(
        self,
        branch_id: str,
        deleted_at: int | None = None,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = BranchesCollection.get_instance()
        return await collection.delete_branch_by_id(
            branch_id, deleted_at=deleted_at, session=session
        )
