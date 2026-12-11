from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from onion_auth.core.counter import CounterManager
from onion_auth.core.security import SysPasswordHasher, TokenManager
from onion_auth.models import (
    CheckUserRequest,
    CheckUserResponse,
    DecodedCoreSetting,
    LoginAttempt,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    ServinStatusResponse,
)
from onion_auth.protocols import (
    CoreSettingsRepositoryProtocol,
    TenantResolver,
    UsersRepositoryProtocol,
)


class AuthController:
    """Controlador de autenticación reusable basado en protocolos e IDs de CounterManager."""

    def __init__(
        self,
        users_repo: UsersRepositoryProtocol,
        *,
        core_settings_repo: CoreSettingsRepositoryProtocol | None = None,
        counter_manager: CounterManager | None = None,
        tenant_resolver: TenantResolver | None = None,
        jwt_secret: str | None = None,
        service_public_key_path: str | Path | None = None,
    ) -> None:
        self.users_repo = users_repo
        self.core_settings_repo = core_settings_repo
        self.counter_manager = counter_manager
        self.tenant_resolver = tenant_resolver
        self.jwt_secret = jwt_secret
        self.service_public_key_path = service_public_key_path

    def _current_tenant(self) -> str | None:
        if self.tenant_resolver is None:
            return None
        tenant = self.tenant_resolver()
        return tenant or None

    async def generate_user_id(
        self,
        *,
        prefix: str = "",
        width: int = 4,
        session: Any = None,
    ) -> str:
        """Genera un ID secuencial ('0001', '0002', ...) usando CounterManager."""
        if self.counter_manager is None:
            raise RuntimeError(
                "CounterManager must be provided to generate sequential user IDs"
            )
        return await self.counter_manager.next_user_id(
            prefix=prefix,
            width=width,
            tenant_id=self._current_tenant(),
            session=session,
        )

    async def login(self, body: LoginAttempt) -> LoginResponse:
        user = None

        if body.id:
            user = await self.users_repo.get_user_by_id(body.id)
        if user is None and body.username:
            user = await self.users_repo.get_user_by_username(body.username)
        if user is None and body.email:
            user = await self.users_repo.get_user_by_email(body.email)
        if user is None and body.phone:
            user = await self.users_repo.get_user_by_phone(body.phone)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        if not SysPasswordHasher.verify_password(body.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        if not user.isActive or user.isDeleted:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario inactivo o eliminado",
            )

        tenant = self._current_tenant()

        session_token = TokenManager.create_session_token(
            user_id=user.id,
            username=user.username,
            role=user.role,
            access_level=user.accessLevel,
            tenant=tenant,
            secret=self.jwt_secret,
        )

        refresh_token = TokenManager.create_refresh_token(
            user_id=user.id,
            username=user.username,
            role=user.role,
            access_level=user.accessLevel,
            tenant=tenant,
            secret=self.jwt_secret,
        )

        user_data = user.model_dump(exclude={"password"})

        return LoginResponse(
            user=user_data,
            token=session_token,
            refreshToken=refresh_token,
        )

    async def refresh_token(
        self, body: RefreshTokenRequest
    ) -> RefreshTokenResponse:
        payload = TokenManager.decode_token(
            body.refreshToken, secret=self.jwt_secret
        )
        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )

        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )

        if not TokenManager.verify_token_expiration(
            body.refreshToken, secret=self.jwt_secret
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expired",
            )

        current_tenant = self._current_tenant()
        token_tenant = payload.get("tenant")
        if token_tenant and current_tenant and token_tenant != current_tenant:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token does not match current tenant",
            )

        user_id = payload["userId"]

        existing_user = await self.users_repo.get_user_by_id(user_id)
        if (
            existing_user is None
            or not existing_user.isActive
            or existing_user.isDeleted
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User no longer exists or is inactive",
            )

        session_token = TokenManager.create_session_token(
            user_id=existing_user.id,
            username=existing_user.username,
            role=existing_user.role,
            access_level=existing_user.accessLevel,
            tenant=current_tenant,
            secret=self.jwt_secret,
        )

        new_refresh_token = TokenManager.create_refresh_token(
            user_id=existing_user.id,
            username=existing_user.username,
            role=existing_user.role,
            access_level=existing_user.accessLevel,
            tenant=current_tenant,
            secret=self.jwt_secret,
        )

        return RefreshTokenResponse(
            token=session_token,
            refreshToken=new_refresh_token,
        )

    async def check_user(
        self, body: CheckUserRequest
    ) -> CheckUserResponse:
        payload = TokenManager.decode_token(body.token, secret=self.jwt_secret)
        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )

        if not TokenManager.verify_token_expiration(
            body.token, secret=self.jwt_secret
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expired",
            )

        current_tenant = self._current_tenant()
        token_tenant = payload.get("tenant")
        if token_tenant and current_tenant and token_tenant != current_tenant:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token does not match current tenant",
            )

        user = await self.users_repo.get_user_by_id(payload["userId"])
        if user is None or user.isDeleted:
            return CheckUserResponse(status="deleted")

        if not user.isActive:
            return CheckUserResponse(status="unactive")

        return CheckUserResponse(status="active")

    async def get_servin_status(self) -> ServinStatusResponse:
        if self.core_settings_repo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Servin not configured",
            )

        core_settings = await self.core_settings_repo.get_all_core_settings()
        if len(core_settings) < 1:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Servin not configured",
            )

        current_core_setting = core_settings[0]
        decoded_settings = TokenManager.super_token_verify(
            current_core_setting.token,
            public_key_path=self.service_public_key_path,
        )

        if decoded_settings is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid Servin token",
            )

        settings = DecodedCoreSetting.model_validate(decoded_settings)

        return ServinStatusResponse(
            nickname=settings.nickname,
            isActive=settings.isActive,
            isMultiBranch=settings.isMultiBranch,
            isUsingExpirationDate=settings.isUsingExpirationDate,
        )
