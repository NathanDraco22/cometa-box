from fastapi import Depends, HTTPException, Request, status
from onion_auth import TokenManager

from appointment_business.core.tenant import current_tenant
from appointment_business.repos.v1.users import UserInDb, UsersRepository
from core.auth_factory import get_jwt_secret


def get_users_repository() -> UsersRepository:
    """Provider DI para poder sustituir el repositorio en pruebas."""
    return UsersRepository.get_instance()


def _extract_bearer_token(request: Request) -> str | None:
    authorization = request.headers.get("authorization")
    if not authorization:
        return None

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


async def get_current_user(
    request: Request,
    users_repo: UsersRepository = Depends(  # noqa: B008
        get_users_repository
    ),
) -> UserInDb:
    """Autentica un JWT de sesión y carga el usuario asociado."""
    token = _extract_bearer_token(request)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta el token Bearer de autenticación.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = TokenManager.decode_token(token, secret=get_jwt_secret())
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("type") == "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere un token de sesión, no un refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    expected_tenant = current_tenant()
    token_tenant = payload.get("tenant")
    if not token_tenant or not expected_tenant or token_tenant != expected_tenant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "TENANT_MISMATCH: the token was not issued for the "
                "current tenant."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("userId")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token no contiene un usuario válido.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await users_repo.get_user_by_id(user_id)
    if user is None or user.isDeleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario no existe o fue eliminado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.isActive:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario está inactivo.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    request.state.user_id = user.id
    request.state.user = user
    request.state.auth_type = "jwt"
    return user


async def require_admin_user(
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> UserInDb:
    """Permite únicamente usuarios con rol admin o nivel de acceso >= 100."""
    if current_user.role == "admin" or current_user.accessLevel >= 100:
        return current_user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Se requieren permisos de administrador.",
    )
