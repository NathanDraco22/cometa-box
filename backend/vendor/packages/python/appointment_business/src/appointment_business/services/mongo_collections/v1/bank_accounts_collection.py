from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class BankAccountsCollection(BaseMongoCollection):
    collection_name = "BankAccounts"

    @staticmethod
    def _build_filters(only_active: bool = False) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}
        if only_active:
            query["isActive"] = True
        return query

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
                    name="ux_bank_accounts_id",
                ),
                IndexModel(
                    [("isDeleted", 1), ("isActive", 1), ("accountName", 1)],
                    name="ix_bank_accounts_active_account",
                ),
                IndexModel(
                    [("searchPrefixes", "text")],
                    weights=desired_text_weights,
                    name=text_index_name,
                ),
            ]
        )

    async def create_bank_account(
        self, bank_account: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(bank_account, session=session)

    async def fetch_bank_accounts(
        self,
        only_active: bool = False,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query = self._build_filters(only_active=only_active)

        cursor = collection.find(query).sort("accountName", 1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_bank_account_by_id(
        self, bank_account_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": bank_account_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def update_bank_account_by_id(
        self,
        bank_account_id: str,
        bank_account: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {"id": bank_account_id, "isDeleted": {"$ne": True}},
            {"$set": bank_account},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def soft_delete_bank_account_by_id(
        self,
        bank_account_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        now = TimeTools.get_now_in_milliseconds()

        return await collection.find_one_and_update(
            {"id": bank_account_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "isActive": False,
                    "deletedAt": deleted_at,
                    "updatedAt": now,
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session,
        )
