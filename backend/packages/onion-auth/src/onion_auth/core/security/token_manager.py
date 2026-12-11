import logging
import os
from pathlib import Path
import time
from typing import Any

import jwt

logger = logging.getLogger(__name__)

SESSION_TOKEN_TTL_SEC = 8 * 60 * 60  # 8 horas en segundos
REFRESH_TOKEN_TTL_SEC = 30 * 24 * 60 * 60  # 30 días en segundos


class TokenManager:
    """Emisión y verificación de JWT (HS256 para sesión/refresh y EdDSA para licencias)."""

    @staticmethod
    def _get_secret(secret: str | None = None) -> str:
        if secret:
            return secret
        return os.getenv(
            "JWT_SECRET", "onion_super_secret_jwt_key_default_32bytes!!"
        )

    @staticmethod
    def encode_token(
        payload: dict[str, Any], *, secret: str | None = None
    ) -> str:
        resolved_secret = TokenManager._get_secret(secret)
        return jwt.encode(payload, resolved_secret, algorithm="HS256")

    @staticmethod
    def decode_token(
        token: str, *, secret: str | None = None
    ) -> dict[str, Any] | None:
        resolved_secret = TokenManager._get_secret(secret)
        try:
            return jwt.decode(
                token,
                resolved_secret,
                algorithms=["HS256"],
            )
        except jwt.PyJWTError as e:
            logger.warning("Token decode failed: %s", e)
            return None

    @staticmethod
    def verify_token_expiration(
        token: str, *, secret: str | None = None
    ) -> bool:
        payload = TokenManager.decode_token(token, secret=secret)
        if payload is None:
            return False

        expiration = payload.get("exp")
        if expiration is None:
            return False

        now = int(time.time())
        return int(expiration) >= now

    @staticmethod
    def create_session_token(
        user_id: str,
        username: str,
        role: str,
        access_level: int = 3,
        tenant: str | None = None,
        *,
        secret: str | None = None,
        ttl_sec: int = SESSION_TOKEN_TTL_SEC,
    ) -> str:
        now = int(time.time())
        payload: dict[str, Any] = {
            "exp": now + ttl_sec,
            "iat": now,
            "type": "session",
            "userId": user_id,
            "username": username,
            "role": role,
            "accessLevel": access_level,
        }
        if tenant:
            payload["tenant"] = tenant
        return TokenManager.encode_token(payload, secret=secret)

    @staticmethod
    def create_refresh_token(
        user_id: str,
        username: str,
        role: str,
        access_level: int = 3,
        tenant: str | None = None,
        *,
        secret: str | None = None,
        ttl_sec: int = REFRESH_TOKEN_TTL_SEC,
    ) -> str:
        now = int(time.time())
        payload: dict[str, Any] = {
            "exp": now + ttl_sec,
            "iat": now,
            "type": "refresh",
            "userId": user_id,
            "username": username,
            "role": role,
            "accessLevel": access_level,
        }
        if tenant:
            payload["tenant"] = tenant
        return TokenManager.encode_token(payload, secret=secret)

    @staticmethod
    def _find_service_public_key(
        public_key_path: str | Path | None = None,
    ) -> Path | None:
        if public_key_path is not None:
            candidate = Path(public_key_path)
            if candidate.exists():
                return candidate

        env_path = os.getenv("SERVICE_PUBLIC_KEY_PATH")
        if env_path and Path(env_path).exists():
            return Path(env_path)

        current = Path(__file__).resolve().parent
        for _ in range(8):
            for candidate in (
                current / "app" / "config" / "service_public_key.pem",
                current / "config" / "service_public_key.pem",
            ):
                if candidate.exists():
                    return candidate
            if current.parent == current:
                break
            current = current.parent

        for rel in (
            Path("app/config/service_public_key.pem"),
            Path("config/service_public_key.pem"),
        ):
            if rel.exists():
                return rel.resolve()

        return None

    @staticmethod
    def super_token_verify(
        token: str, *, public_key_path: str | Path | None = None
    ) -> dict[str, Any] | None:
        key_path = TokenManager._find_service_public_key(public_key_path)
        if key_path is None or not key_path.exists():
            logger.error("service_public_key.pem could not be located")
            return None

        try:
            with open(key_path, "rb") as f:
                public_key_bytes = f.read()
            return jwt.decode(token, public_key_bytes, algorithms=["EdDSA"])
        except jwt.PyJWTError as e:
            logger.warning("Super token verify failed: %s", e)
            return None
        except Exception as e:
            logger.error("Error verifying super token: %s", e)
            return None
