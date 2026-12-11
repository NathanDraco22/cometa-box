"""Multi-tenant request dependency.

The tenant (Servin) is identified by ``X-Servin`` (alias ``X-Tenant-Nickname``)
and its value **is** the MongoDB database name. There is no control database
and no silent fallback in HTTP: a missing or malformed header is a 400.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator

from fastapi import HTTPException, Request, status

from appointment_business.core.tenant import (
    ensure_tenant_indexes,
    reset_tenant,
    set_tenant,
)
from appointment_business.services.mongo_service import MongoService
from core.services_initializer import is_mongo_initialized

TENANT_HEADER = "X-Servin"
TENANT_ALIAS_HEADER = "X-Tenant-Nickname"
BRANCH_HEADERS = ("x-branch", "x-branch-id")

# 2-63 characters: starts with a letter/digit, then letters, digits, _ or -.
TENANT_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{1,62}$")
BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,62}$")

# Names that could collide with infrastructure or routing concepts.
RESERVED_TENANTS = frozenset({"admin", "local", "config"})


def validate_tenant_nickname(nickname: str) -> bool:
    return bool(TENANT_PATTERN.fullmatch(nickname)) and (
        nickname not in RESERVED_TENANTS
    )


def _extract_tenant(request: Request) -> str | None:
    raw = request.headers.get(TENANT_HEADER) or request.headers.get(
        TENANT_ALIAS_HEADER
    )
    if raw is None:
        return None
    nickname = raw.strip()
    return nickname or None


def _extract_branch(request: Request) -> str:
    for header in BRANCH_HEADERS:
        value = request.headers.get(header)
        if value and value.strip():
            return value.strip()
    return ""


async def require_tenant(request: Request) -> AsyncIterator[None]:
    """Resolve and validate the tenant for every ``/api/v1`` request.

    Sets ``appointmentCtx`` for the duration of the request and always resets
    it afterwards, so concurrent requests never leak tenant state.
    """

    nickname = _extract_tenant(request)
    if nickname is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"TENANT_REQUIRED: the {TENANT_HEADER} header is required.",
        )

    if not validate_tenant_nickname(nickname):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "TENANT_INVALID: tenant slugs must match "
                "^[a-z0-9][a-z0-9_-]{1,62}$ and must not be reserved."
            ),
        )

    branch_id = _extract_branch(request)
    token = set_tenant(nickname, branch_id)
    request.state.tenant = nickname
    request.state.branch_id = branch_id
    try:
        if (
            is_mongo_initialized()
            and MongoService().client is not None
            and not request.url.path.startswith("/api/v1/core-settings")
        ):
            await ensure_tenant_indexes(nickname)
        yield
    finally:
        reset_tenant(token)


async def require_branch(request: Request) -> str:
    """Validate that ``X-Branch`` (or ``X-Branch-Id``) is present and valid."""

    branch_id = _extract_branch(request)
    if not branch_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="BRANCH_REQUIRED: the X-Branch header is required.",
        )

    if not BRANCH_PATTERN.fullmatch(branch_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "BRANCH_INVALID: branch ids must match "
                "^[A-Za-z0-9][A-Za-z0-9_-]{1,62}$."
            ),
        )

    return branch_id
