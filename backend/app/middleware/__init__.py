"""HTTP dependencies (middleware layer)."""

from .depends import (
    get_current_user,
    get_users_repository,
    require_admin_user,
    require_public_request_access,
    require_tenant,
    validate_tenant_nickname,
)

__all__ = [
    "get_current_user",
    "get_users_repository",
    "require_admin_user",
    "require_public_request_access",
    "require_tenant",
    "validate_tenant_nickname",
]
