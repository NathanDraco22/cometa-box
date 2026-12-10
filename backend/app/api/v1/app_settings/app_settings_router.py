"""Singleton tenant settings router.

``AppSettings`` is one document per tenant, so it does not follow the generic
ONION CRUD shape (there is no ``{id}`` path). The tenant is enforced by the
parent ``/api/v1`` router through ``require_tenant``.
"""

from fastapi import APIRouter, Depends

from appointment_business.repos.v1.app_settings import (
    AppSettingInDb,
    UpdateAppSetting,
)
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)

from .app_settings_controller import app_settings_controller

app_settings_router = APIRouter(
    tags=["app_settingsV1"],
    dependencies=[Depends(require_branch)],
)


@app_settings_router.get(
    "", dependencies=[Depends(get_current_user)]
)
async def get_app_settings() -> AppSettingInDb:
    return await app_settings_controller.get_settings()


@app_settings_router.patch(
    "", dependencies=[Depends(require_admin_user)]
)
async def update_app_settings(body: UpdateAppSetting) -> AppSettingInDb:
    return await app_settings_controller.update_settings(body)
