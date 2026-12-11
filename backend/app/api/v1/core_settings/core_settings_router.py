from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends

from appointment_business.repos.v1.core_settings import DecodedCoreSetting

from .core_settings_controller import core_settings_controller
from .core_settings_schemas import (
    ActivateCoreSettingRequest,
    UpdateCoreSettingRequest,
)
from .depends import validate_super_token

# The tenant (X-Servin) is enforced by the parent /api/v1 router.
core_settings_router = APIRouter(tags=["core_settingsV1"])


@core_settings_router.post("")
async def activate_core_setting(
    body: ActivateCoreSettingRequest,
    background_tasks: BackgroundTasks,
    id_token_payload: dict[str, Any] = Depends(validate_super_token),  # noqa: B008
) -> DecodedCoreSetting:
    return await core_settings_controller.activate(
        body, id_token_payload, background_tasks=background_tasks
    )


@core_settings_router.patch("/{nickname}")
async def update_core_setting(
    nickname: str,
    body: UpdateCoreSettingRequest,
    background_tasks: BackgroundTasks,
    id_token_payload: dict[str, Any] = Depends(  # noqa: B008
        validate_super_token
    ),
) -> DecodedCoreSetting:
    return await core_settings_controller.update(
        nickname, body, id_token_payload, background_tasks=background_tasks
    )
