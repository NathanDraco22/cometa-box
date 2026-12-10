from appointment_business.repos.v1.app_settings import (
    AppSettingInDb,
    AppSettingsRepository,
    UpdateAppSetting,
)


class AppSettingsController:
    def __init__(self, app_settings_repo: AppSettingsRepository) -> None:
        self.app_settings_repo = app_settings_repo

    async def get_settings(self) -> AppSettingInDb:
        return await self.app_settings_repo.get_or_create_settings()

    async def update_settings(self, body: UpdateAppSetting) -> AppSettingInDb:
        return await self.app_settings_repo.update_settings(body)


app_settings_controller = AppSettingsController(
    app_settings_repo=AppSettingsRepository.get_instance(),
)
