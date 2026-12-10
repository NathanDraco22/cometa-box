from fastapi import Depends, HTTPException, Request, status
from onion_auth import ApiKeyPublic, ApiKeysController

from appointment_business.repos.v1.users import UserInDb, UsersRepository
from core.auth_factory import get_api_keys_controller
from middleware.depends.auth_depends import (
    get_current_user,
    get_users_repository,
)

REQUESTS_CREATE_SCOPE = "requests:create"


def _extract_api_key(request: Request) -> str | None:
    api_key = request.headers.get("x-api-key")
    if api_key and api_key.strip():
        return api_key.strip()

    authorization = request.headers.get("authorization")
    if not authorization:
        return None

    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "api-key" and value.strip():
        return value.strip()
    return None


async def require_public_request_access(
    request: Request,
    api_keys_controller: ApiKeysController = Depends(  # noqa: B008
        get_api_keys_controller
    ),
    users_repo: UsersRepository = Depends(  # noqa: B008
        get_users_repository
    ),
) -> ApiKeyPublic | UserInDb:
    """Autoriza el endpoint público de solicitudes.

    Acepta una API Key con scope ``requests:create`` (``X-API-KEY`` o
    ``Authorization: Api-Key ...``). Si no hay API Key, acepta un JWT de
    sesión como respaldo a través de :func:`get_current_user`.
    """
    raw_api_key = _extract_api_key(request)

    if raw_api_key is not None:
        api_key = await api_keys_controller.verify_and_get_key(raw_api_key)
        if api_key is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Llave API inválida, inactiva o expirada.",
            )
        if REQUESTS_CREATE_SCOPE not in api_key.scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "La llave API no cuenta con el scope "
                    f"'{REQUESTS_CREATE_SCOPE}'."
                ),
            )

        request.state.api_key = api_key
        request.state.auth_type = "api_key"
        request.state.user_id = api_key.createdBy
        return api_key

    return await get_current_user(request, users_repo)
