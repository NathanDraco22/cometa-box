"""Idempotent provisioning of a tenant database.

Activation is synchronous and must finish well under the Service Manager HTTP
timeout (5 s by default). The function is safe to retry: indexes are
idempotent, the initial admin is only created when missing, ``AppSettings`` is a
singleton and ``provisionedAt`` is just a timestamp.
"""

from __future__ import annotations

import logging
import os

from appointment_business.core.default_values import create_default_branch
from appointment_business.core.tenant import (
    INDEX_VERSION,
    mark_tenant_index_synced,
    reset_tenant,
    set_tenant,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.core_settings import CoreSettingsRepository
from appointment_business.repos.v1.users import CreateUser, UsersRepository
from appointment_business.services.mongo_service import MongoService

logger = logging.getLogger(__name__)

DEFAULT_ADMIN_PASSWORD = "12345"


async def provision_tenant(
    nickname: str,
    owner_name: str | None = None,
    telegram_chat_id: str | None = None,
    *,
    admin_password: str | None = None,
) -> None:
    """Create the minimum data every tenant needs.

    Steps (all idempotent):

    1. Set the tenant context so every repository targets ``nickname``.
    2. Create every collection index for the tenant database.
    3. Create the initial admin user if it does not exist.
    4. Create/refresh the singleton ``AppSettings`` (Telegram chat).
    5. Mark ``CoreSettings.provisionedAt``.
    """

    token = set_tenant(nickname)

    try:
        await MongoService().create_tenant_indexes(nickname)
        await create_default_branch()

        if owner_name:
            await _ensure_owner_admin(
                owner_name,
                nickname=nickname,
                admin_password=admin_password,
            )

        await AppSettingsRepository.get_instance().upsert_settings(
            general_chat_id=telegram_chat_id
        )

        core_settings_repo = CoreSettingsRepository.get_instance()
        await core_settings_repo.mark_provisioned(nickname)
        if hasattr(core_settings_repo, "mark_index_version"):
            await core_settings_repo.mark_index_version(nickname, INDEX_VERSION)
        mark_tenant_index_synced(nickname, INDEX_VERSION)
    finally:
        reset_tenant(token)


async def _ensure_owner_admin(
    owner_name: str,
    *,
    nickname: str,
    admin_password: str | None = None,
) -> None:
    users_repo = UsersRepository.get_instance()
    existing = await users_repo.get_user_by_username(owner_name)
    if existing is not None:
        return

    password = (
        admin_password
        or os.getenv("DEFAULT_ADMIN_PASSWORD")
        or DEFAULT_ADMIN_PASSWORD
    )
    await users_repo.create_user(
        CreateUser(
            username=owner_name,
            fullName=owner_name,
            password=password,
            role="admin",
            accessLevel=100,
            isActive=True,
        )
    )
    logger.info("Created initial admin for tenant %s", nickname)
