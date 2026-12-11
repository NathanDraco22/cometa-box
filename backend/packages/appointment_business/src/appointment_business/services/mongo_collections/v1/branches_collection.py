from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class BranchesCollection(BaseMongoCollection):
    collection_name = "Branches"

    async def create_indexes(self) -> None:
        collection = self._collection
        text_index_name = "TextSearchIndex"
        desired_text_weights = {"searchPrefixes": 1}

        existing_indexes = await collection.index_information()
        for idx_name, idx_info in existing_indexes.items():
            is_text_index = "weights" in idx_info or any(
                key[1] == "text" for key in idx_info.get("key", [])
            )
            if is_text_index:
                current_weights = idx_info.get("weights", {})
                if (
                    idx_name != text_index_name
                    or current_weights != desired_text_weights
                ):
                    await collection.drop_index(idx_name)

        await collection.create_indexes(
            [
                IndexModel(
                    [("id", 1)],
                    unique=True,
                    name="ux_branches_id",
                ),
                IndexModel(
                    [("name", 1)],
                    name="ix_branches_name",
                ),
                IndexModel(
                    [("isDeleted", 1)],
                    name="ix_branches_is_deleted",
                ),
                IndexModel(
                    [("searchPrefixes", "text")],
                    weights=desired_text_weights,
                    name=text_index_name,
                ),
            ]
        )

    async def create_branch(
        self, branch: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(branch, session=session)

    async def create_branch_if_absent(
        self,
        branch_id: str,
        branch: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any]:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": branch_id},
            {"$setOnInsert": branch},
            upsert=True,
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        return result if result is not None else dict(branch)

    async def fetch_all_branches(
        self, is_active: bool | None = None
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}
        if is_active is not None:
            query["isActive"] = is_active

        cursor = collection.find(query).sort("createdAt", 1)
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def fetch_branch_by_id(
        self, branch_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": branch_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def update_branch_by_id(
        self,
        branch_id: str,
        branch: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {"id": branch_id, "isDeleted": {"$ne": True}},
            {"$set": branch},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def delete_branch_by_id(
        self,
        branch_id: str,
        deleted_at: int | None = None,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        now = (
            deleted_at
            if deleted_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        return await collection.find_one_and_update(
            {"id": branch_id, "isDeleted": {"$ne": True}},
            {"$set": {"isDeleted": True, "updatedAt": now}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
