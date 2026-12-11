from fastapi import APIRouter

from onion_auth.controller import AuthController
from onion_auth.models import (
    CheckUserRequest,
    CheckUserResponse,
    LoginAttempt,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    ServinStatusResponse,
)


def create_auth_router(
    controller: AuthController,
    *,
    tag: str = "authsV1",
    prefix: str = "",
    include_servin_status: bool = True,
) -> APIRouter:
    """Crea un APIRouter de FastAPI conectado al AuthController inyectado."""
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.post("/login")
    async def login(body: LoginAttempt) -> LoginResponse:
        return await controller.login(body)

    @router.post("/refresh-token")
    async def refresh_token(body: RefreshTokenRequest) -> RefreshTokenResponse:
        return await controller.refresh_token(body)

    @router.post("/check-user")
    async def check_user(body: CheckUserRequest) -> CheckUserResponse:
        return await controller.check_user(body)

    if include_servin_status:

        @router.get("/servin-status")
        async def get_servin_status() -> ServinStatusResponse:
            return await controller.get_servin_status()

    return router
