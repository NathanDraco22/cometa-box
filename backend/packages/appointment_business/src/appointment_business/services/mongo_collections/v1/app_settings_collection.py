from typing import Any

from pymongo import ReturnDocument

from appointment_business.services import BaseMongoCollection

SINGLETON_KEY = "_singleton"


class AppSettingsCollection(BaseMongoCollection):
    collection_name = "AppSettings"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_index(
            SINGLETON_KEY, unique=True, name="ux_app_settings_singleton"
        )

    async def create_app_setting(self, app_setting: dict) -> None:
        collection = self._collection
        await collection.insert_one({**app_setting, SINGLETON_KEY: "app"})

    async def fetch_all_app_settings(self) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find()

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_settings(self) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one({SINGLETON_KEY: "app"})
        return result

    async def ensure_settings(
        self, app_setting: dict
    ) -> dict[str, Any] | None:
        """Insert the singleton settings only when it does not exist yet."""

        collection = self._collection
        return await collection.find_one_and_update(
            {SINGLETON_KEY: "app"},
            {
                "$setOnInsert": {
                    **app_setting,
                    SINGLETON_KEY: "app",
                }
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

    async def update_settings(
        self, app_setting: dict
    ) -> dict[str, Any] | None:
        """Update the existing singleton settings without inserting."""

        collection = self._collection
        return await collection.find_one_and_update(
            {SINGLETON_KEY: "app"},
            {"$set": app_setting},
            return_document=ReturnDocument.AFTER,
        )

    async def upsert_settings(self, app_setting: dict) -> dict[str, Any] | None:
        """Insert or update the singleton AppSettings document of a tenant."""

        collection = self._collection
        return await collection.find_one_and_update(
            {SINGLETON_KEY: "app"},
            {
                "$set": app_setting,
                "$setOnInsert": {SINGLETON_KEY: "app"},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

    async def fetch_app_setting_by_id(
        self, app_setting_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one({"id": app_setting_id})
        return result

    async def update_app_setting_by_id(
        self,
        app_setting_id: str,
        app_setting: dict,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": app_setting_id},
            {"$set": app_setting},
            return_document=ReturnDocument.AFTER,
        )

        return result

    async def delete_app_setting_by_id(
        self, app_setting_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_delete({"id": app_setting_id})
        return result
