from typing import Any, ClassVar

from appointment_business.tools import TimeTools

from .data.app_settings_datasource import AppSettingsDataSource
from .models.app_setting_model import (
    AppSettingInDb,
    CreateAppSetting,
    UpdateAppSetting,
)


class AppSettingsRepository:
    """Singleton application settings per tenant.

    The tenant database holds a single ``AppSettings`` document. ``upsert`` is
    idempotent: provisioning twice never creates a duplicate and never clears an
    already configured Telegram chat.
    """

    _instance: "AppSettingsRepository|None" = None
    _PRICE_LABELS_KEY: ClassVar[str] = "priceLabels"

    def __init__(self, app_settings_ds: AppSettingsDataSource):
        self.app_settings_ds = app_settings_ds

    @classmethod
    def get_instance(cls) -> "AppSettingsRepository":
        if cls._instance is None:
            cls._instance = cls(AppSettingsDataSource())
        return cls._instance

    @staticmethod
    def _flatten_update(
        data: dict[str, Any], prefix: str = ""
    ) -> dict[str, Any]:
        """Flatten nested settings into dotted paths for ``$set``.

        ``None`` values are kept so an explicit ``companyLogoUrl=None`` clears
        the stored value. The exception is ``priceLabels``: a missing nested
        price must never wipe the other labels.
        """

        flat: dict[str, Any] = {}

        for key, value in data.items():
            path = f"{prefix}{key}"

            if isinstance(value, dict):
                flat.update(
                    AppSettingsRepository._flatten_update(
                        value, prefix=f"{path}."
                    )
                )
                continue

            if value is None and (
                path == AppSettingsRepository._PRICE_LABELS_KEY
                or path.startswith(
                    f"{AppSettingsRepository._PRICE_LABELS_KEY}."
                )
            ):
                continue

            flat[path] = value

        return flat

    async def get_settings(self) -> AppSettingInDb | None:
        result = await self.app_settings_ds.get_settings()
        if result is None:
            return None
        return AppSettingInDb.model_validate(result)

    async def get_or_create_settings(self) -> AppSettingInDb:
        existing = await self.get_settings()
        if existing is not None:
            return existing
        return await self.create_app_setting(CreateAppSetting())

    async def create_app_setting(
        self, create_app_setting: CreateAppSetting
    ) -> AppSettingInDb:
        now = TimeTools.get_now_in_milliseconds()
        data = create_app_setting.model_dump()
        data["createdAt"] = now
        data["updatedAt"] = now

        result = await self.app_settings_ds.ensure_settings(data)
        if result is None:
            return AppSettingInDb.model_validate(data)
        return AppSettingInDb.model_validate(result)

    async def upsert_settings(
        self, general_chat_id: str | None = None
    ) -> AppSettingInDb:
        existing = await self.get_settings()

        if existing is None:
            return await self.create_app_setting(
                CreateAppSetting(generalChatId=general_chat_id or "")
            )

        if general_chat_id is None or general_chat_id == existing.generalChatId:
            return existing

        now = TimeTools.get_now_in_milliseconds()
        updated = await self.app_settings_ds.update_settings(
            {"generalChatId": general_chat_id, "updatedAt": now}
        )
        if updated is None:
            return existing
        return AppSettingInDb.model_validate(updated)

    async def update_settings(
        self, update: UpdateAppSetting
    ) -> AppSettingInDb:
        data = self._flatten_update(update.model_dump(exclude_unset=True))
        if not data:
            return await self.get_or_create_settings()

        data["updatedAt"] = TimeTools.get_now_in_milliseconds()
        result = await self.app_settings_ds.update_settings(data)

        if result is None:
            await self.get_or_create_settings()
            result = await self.app_settings_ds.update_settings(data)

        if result is None:
            return await self.get_or_create_settings()

        return AppSettingInDb.model_validate(result)

    async def get_all_app_settings(self) -> list[AppSettingInDb]:
        results = await self.app_settings_ds.get_all_app_settings()
        models = [AppSettingInDb.model_validate(result) for result in results]
        return models

    async def get_app_setting_by_id(
        self, app_setting_id: str
    ) -> AppSettingInDb | None:
        result = await self.app_settings_ds.get_app_setting_by_id(
            app_setting_id
        )

        if result is None:
            return None

        return AppSettingInDb.model_validate(result)

    async def update_app_setting_by_id(
        self, app_setting_id: str, app_setting: UpdateAppSetting
    ) -> AppSettingInDb | None:
        data = app_setting.model_dump(exclude_unset=True)
        if not data:
            return await self.get_app_setting_by_id(app_setting_id)

        data["updatedAt"] = TimeTools.get_now_in_milliseconds()
        result = await self.app_settings_ds.update_app_setting_by_id(
            app_setting_id, data
        )

        if result is None:
            return None

        return AppSettingInDb.model_validate(result)

    async def delete_app_setting_by_id(
        self, app_setting_id: str
    ) -> AppSettingInDb | None:
        result = await self.app_settings_ds.delete_app_setting_by_id(
            app_setting_id
        )

        if result is None:
            return None

        return AppSettingInDb.model_validate(result)
