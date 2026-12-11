import logging
from typing import Any

from fastapi import BackgroundTasks, HTTPException, status

from appointment_business.core.tenant import current_tenant
from appointment_business.core.tenant.provision_tenant import provision_tenant
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.core_settings import (
    CoreSettingsRepository,
    DecodedCoreSetting,
)

from .core_settings_schemas import (
    ActivateCoreSettingRequest,
    UpdateCoreSettingRequest,
)
from .depends import decode_content_token

logger = logging.getLogger(__name__)


class CoreSettingsController:
    """Activation and configuration updates from the external Service Manager."""

    def __init__(
        self,
        core_settings_repo: CoreSettingsRepository,
        app_settings_repo: AppSettingsRepository | None = None,
        provisioning: Any = provision_tenant,
    ) -> None:
        self.core_settings_repo = core_settings_repo
        self.app_settings_repo = (
            app_settings_repo or AppSettingsRepository.get_instance()
        )
        self.provisioning = provisioning

    @staticmethod
    def _require_tenant() -> str:
        tenant = current_tenant()
        if tenant is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="TENANT_REQUIRED: the X-Servin header is required.",
            )
        return tenant

    async def _provision(
        self, tenant: str, decoded: DecodedCoreSetting
    ) -> None:
        try:
            await self.provisioning(
                tenant,
                owner_name=decoded.ownerName,
                telegram_chat_id=decoded.telegramChatId,
            )
        except Exception as error:
            logger.exception("Tenant provisioning failed for %s", tenant)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    "CORE_SETTING_PROVISION_FAILED: the tenant could not be "
                    "provisioned; retry the activation."
                ),
            ) from error

    async def _provision_background(
        self, tenant: str, decoded: DecodedCoreSetting
    ) -> None:
        try:
            await self.provisioning(
                tenant,
                owner_name=decoded.ownerName,
                telegram_chat_id=decoded.telegramChatId,
            )
        except Exception:
            logger.exception("Background tenant provisioning failed for %s", tenant)

    async def _schedule_or_run_provision(
        self,
        tenant: str,
        decoded: DecodedCoreSetting,
        background_tasks: BackgroundTasks | None,
    ) -> None:
        if background_tasks is not None:
            background_tasks.add_task(
                self._provision_background, tenant, decoded
            )
        else:
            await self._provision(tenant, decoded)
    async def _sync_telegram(self, decoded: DecodedCoreSetting) -> None:

        if not decoded.telegramChatId:
            return
        try:
            await self.app_settings_repo.upsert_settings(
                general_chat_id=decoded.telegramChatId
            )
        except Exception as error:  # noqa: BLE001 - non-critical side effect
            logger.warning(
                "Could not update AppSettings for tenant %s: %s",
                decoded.nickname,
                error,
            )

    async def activate(
        self,
        body: ActivateCoreSettingRequest,
        id_token_payload: dict[str, Any],
        *,
        background_tasks: BackgroundTasks | None = None,
    ) -> DecodedCoreSetting:
        tenant = self._require_tenant()

        if body.nickname != tenant:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "ACTIVATION_TENANT_MISMATCH: the body nickname does not "
                    "match the X-Servin header."
                ),
            )

        decoded = decode_content_token(
            body.token, expected_nickname=tenant
        )

        servin_id = id_token_payload.get("sub")
        record = await self.core_settings_repo.upsert_core_setting(
            nickname=tenant,
            token=body.token,
            servin_id=servin_id if isinstance(servin_id, str) else None,
        )

        if record.provisionedAt is None:
            await self._schedule_or_run_provision(
                tenant, decoded, background_tasks
            )
        else:
            await self._sync_telegram(decoded)

        return decoded

    async def update(
        self,
        nickname: str,
        body: UpdateCoreSettingRequest,
        id_token_payload: dict[str, Any],
        *,
        background_tasks: BackgroundTasks | None = None,
    ) -> DecodedCoreSetting:
        tenant = self._require_tenant()

        if nickname != tenant:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "ACTIVATION_TENANT_MISMATCH: the path nickname does not "
                    "match the X-Servin header."
                ),
            )

        decoded = decode_content_token(
            body.token, expected_nickname=tenant
        )

        existing = await self.core_settings_repo.get_core_setting_by_nickname(
            tenant
        )
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "CORE_SETTING_NOT_FOUND: the tenant has not been "
                    "activated yet."
                ),
            )

        servin_id = id_token_payload.get("sub")
        updated = await self.core_settings_repo.upsert_core_setting(
            nickname=tenant,
            token=body.token,
            servin_id=servin_id if isinstance(servin_id, str) else None,
        )

        if updated.provisionedAt is None:
            await self._schedule_or_run_provision(
                tenant, decoded, background_tasks
            )
        else:
            await self._sync_telegram(decoded)

        return decoded


core_settings_controller = CoreSettingsController(
    core_settings_repo=CoreSettingsRepository.get_instance(),
)
