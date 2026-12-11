from appointment_business.tools import TimeTools, UuidTool

from .data.core_settings_datasource import CoreSettingsDataSource
from .models.core_setting_model import (
    CoreSettingInDb,
    CreateCoreSetting,
    UpdateCoreSetting,
)


class CoreSettingsRepository:
    """Persistence for the signed license/configuration of a tenant.

    There is at most one document per tenant database. ``upsert`` is the
    activation path: activating an already configured tenant refreshes the
    token instead of failing with a duplicate error.
    """

    _instance: "CoreSettingsRepository|None" = None

    def __init__(self, core_settings_ds: CoreSettingsDataSource):
        self.core_settings_ds = core_settings_ds

    @classmethod
    def get_instance(cls) -> "CoreSettingsRepository":
        if cls._instance is None:
            cls._instance = cls(CoreSettingsDataSource())
        return cls._instance

    async def create_core_setting(
        self, create_core_setting: CreateCoreSetting
    ) -> CoreSettingInDb:
        return await self.upsert_core_setting(
            nickname=create_core_setting.nickname,
            token=create_core_setting.token,
            servin_id=create_core_setting.servinId,
        )

    async def upsert_core_setting(
        self,
        *,
        nickname: str,
        token: str,
        servin_id: str | None = None,
    ) -> CoreSettingInDb:
        now = TimeTools.get_now_in_milliseconds()
        set_fields: dict[str, object] = {
            "token": token,
            "updatedAt": now,
        }
        if servin_id is not None:
            set_fields["servinId"] = servin_id

        result = await self.core_settings_ds.upsert_core_setting(
            nickname,
            set_fields,
            set_on_insert={
                "id": UuidTool.generate_uuid(),
                "nickname": nickname,
                "provisionedAt": None,
                "createdAt": now,
            },
        )
        if result is None:
            raise RuntimeError("CoreSettings upsert returned no document")
        return CoreSettingInDb.model_validate(result)

    async def update_token(
        self, nickname: str, token: str
    ) -> CoreSettingInDb | None:
        result = await self.core_settings_ds.update_core_setting_by_nickname(
            nickname,
            {
                "token": token,
                "updatedAt": TimeTools.get_now_in_milliseconds(),
            },
        )
        if result is None:
            return None
        return CoreSettingInDb.model_validate(result)

    async def mark_provisioned(
        self,
        nickname: str,
        timestamp: int | None = None,
        *,
        index_version: int | None = None,
    ) -> CoreSettingInDb | None:
        now = timestamp or TimeTools.get_now_in_milliseconds()
        fields: dict[str, object] = {"provisionedAt": now, "updatedAt": now}
        if index_version is not None:
            fields["indexVersion"] = index_version
        result = await self.core_settings_ds.update_core_setting_by_nickname(
            nickname,
            fields,
        )
        if result is None:
            return None
        return CoreSettingInDb.model_validate(result)

    async def mark_index_version(
        self, nickname: str, index_version: int
    ) -> CoreSettingInDb | None:
        now = TimeTools.get_now_in_milliseconds()
        result = await self.core_settings_ds.update_core_setting_by_nickname(
            nickname,
            {"indexVersion": index_version, "updatedAt": now},
        )
        if result is None:
            return None
        return CoreSettingInDb.model_validate(result)

    async def get_all_core_settings(self) -> list[CoreSettingInDb]:
        results = await self.core_settings_ds.get_all_core_settings()
        models = [CoreSettingInDb.model_validate(result) for result in results]
        return models

    async def get_core_setting_by_id(
        self, core_setting_id: str
    ) -> CoreSettingInDb | None:
        result = await self.core_settings_ds.get_core_setting_by_id(
            core_setting_id
        )

        if result is None:
            return None

        return CoreSettingInDb.model_validate(result)

    async def get_core_setting_by_nickname(
        self, nickname: str
    ) -> CoreSettingInDb | None:
        result = await self.core_settings_ds.get_core_setting_by_nickname(
            nickname
        )

        if result is None:
            return None

        return CoreSettingInDb.model_validate(result)

    async def update_core_setting_by_id(
        self, core_setting_id: str, core_setting: UpdateCoreSetting
    ) -> CoreSettingInDb | None:
        data = core_setting.model_dump(exclude_unset=True)
        if not data:
            return await self.get_core_setting_by_id(core_setting_id)

        data["updatedAt"] = TimeTools.get_now_in_milliseconds()
        result = await self.core_settings_ds.update_core_setting_by_id(
            core_setting_id, data
        )

        if result is None:
            return None

        return CoreSettingInDb.model_validate(result)

    async def delete_core_setting_by_id(
        self, core_setting_id: str
    ) -> CoreSettingInDb | None:
        result = await self.core_settings_ds.delete_core_setting_by_id(
            core_setting_id
        )

        if result is None:
            return None

        return CoreSettingInDb.model_validate(result)
