from typing import Any

from pymongo import ReturnDocument

from appointment_business.services import BaseMongoCollection


class CoreSettingsCollection(BaseMongoCollection):
    collection_name = "CoreSettings"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index(
            "nickname", unique=True, name="ux_core_settings_nickname"
        )
        await collection.create_index("id", unique=True, name="ux_core_settings_id")

    async def create_core_setting(self, core_setting: dict) -> None:
        collection = self._collection
        await collection.insert_one(core_setting)

    async def fetch_all_core_settings(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find()

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_core_setting_by_id(
        self, core_setting_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one({"id": core_setting_id})
        return result

    async def fetch_core_setting_by_nickname(
        self, nickname: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one({"nickname": nickname})
        return result

    async def upsert_core_setting(
        self,
        nickname: str,
        core_setting: dict,
        *,
        set_on_insert: dict | None = None,
    ) -> dict[str, Any] | None:
        """Atomically insert or update the single CoreSettings document."""

        collection = self._collection
        update: dict[str, Any] = {"$set": core_setting}
        if set_on_insert:
            update["$setOnInsert"] = set_on_insert

        return await collection.find_one_and_update(
            {"nickname": nickname},
            update,
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

    async def update_core_setting_by_id(
        self,
        core_setting_id: str,
        core_setting: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": core_setting_id},
            {"$set": core_setting},
            return_document=ReturnDocument.AFTER,
        )

        return result

    async def update_core_setting_by_nickname(
        self,
        nickname: str,
        core_setting: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one_and_update(
            {"nickname": nickname},
            {"$set": core_setting},
            return_document=ReturnDocument.AFTER,
        )

    async def delete_core_setting_by_id(
        self, core_setting_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_delete({"id": core_setting_id})
        return result
