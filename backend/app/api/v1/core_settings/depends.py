"""Activation token validation.

Two independent EdDSA tokens are used:

* ``id_token`` (``Authorization`` header): identity of the Service Manager
  call. Payload ``{sub, origin, exp}``. Expiration is mandatory.
* ``content_token`` (request body ``token``): signed tenant configuration.
  It has **no** ``exp`` claim by design, so expiration is not required.

Both are verified with the same Service Manager public key.
"""

from __future__ import annotations

import os
from typing import Any

from fastapi import HTTPException, Request, status
from onion_auth import TokenManager
from pydantic import ValidationError

from appointment_business.repos.v1.core_settings import DecodedCoreSetting

SERVICE_ORIGIN = "Service Manager"


def _public_key_path() -> str | None:
    return os.getenv("SERVICE_PUBLIC_KEY_PATH")


def _invalid_id_token(reason: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=f"ACTIVATION_ID_TOKEN_INVALID: {reason}",
    )


def _extract_authorization_token(request: Request) -> str | None:
    authorization = request.headers.get("authorization")
    if authorization is None or not authorization.strip():
        return None

    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "bearer":
        return value.strip() or None
    # Raw token without the "Bearer " prefix, as sent by the Service Manager.
    return authorization.strip()


async def validate_super_token(request: Request) -> dict[str, Any]:
    """Validate the ``id_token`` sent in ``Authorization``."""

    token = _extract_authorization_token(request)
    if token is None:
        raise _invalid_id_token("missing Authorization token.")

    payload = TokenManager.super_token_verify(
        token, public_key_path=_public_key_path()
    )
    if payload is None:
        raise _invalid_id_token("invalid signature or malformed token.")

    if payload.get("exp") is None:
        raise _invalid_id_token("the token has no expiration.")

    if payload.get("origin") != SERVICE_ORIGIN:
        raise _invalid_id_token("unexpected token origin.")

    if not payload.get("sub"):
        raise _invalid_id_token("the token has no subject.")

    return payload


def decode_content_token(
    token: str, *, expected_nickname: str
) -> DecodedCoreSetting:
    """Validate the ``content_token`` and enforce the tenant it belongs to."""

    payload = TokenManager.super_token_verify(
        token, public_key_path=_public_key_path()
    )
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "ACTIVATION_CONTENT_TOKEN_INVALID: invalid signature or "
                "malformed token."
            ),
        )

    try:
        decoded = DecodedCoreSetting.model_validate(payload)
    except ValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "ACTIVATION_CONTENT_TOKEN_INVALID: missing or invalid "
                "configuration fields."
            ),
        ) from error

    if decoded.nickname != expected_nickname:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "ACTIVATION_TENANT_MISMATCH: the content token belongs to "
                "another tenant."
            ),
        )

    return decoded
