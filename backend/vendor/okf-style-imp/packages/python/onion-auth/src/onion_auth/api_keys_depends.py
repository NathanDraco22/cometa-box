from collections.abc import Awaitable, Callable, Sequence

from fastapi import HTTPException, Request, status

from onion_auth.api_keys_controller import ApiKeysController
from onion_auth.models import ApiKeyPublic


def create_api_key_dependency(
    controller: ApiKeysController,
    *,
    required_scopes: Sequence[str] | None = None,
) -> Callable[[Request], Awaitable[ApiKeyPublic]]:
    """Crea una dependencia FastAPI que valida X-API-KEY / Authorization: Api-Key y scopes."""
    required_set = set(required_scopes) if required_scopes else None

    async def _require_api_key(req: Request) -> ApiKeyPublic:
        api_key_value = req.headers.get("x-api-key")

        if not api_key_value:
            auth_header = req.headers.get("authorization")
            if auth_header and auth_header.startswith("Api-Key "):
                api_key_value = auth_header.removeprefix("Api-Key ").strip()

        if not api_key_value:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Encabezado X-API-KEY faltante",
            )

        api_key = await controller.verify_and_get_key(api_key_value)
        if api_key is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Llave API inválida, inactiva o expirada",
            )

        if required_set and not required_set.issubset(set(api_key.scopes)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="La llave API no cuenta con los permisos requeridos",
            )

        req.state.api_key = api_key
        req.state.auth_type = "api_key"
        return api_key

    return _require_api_key
