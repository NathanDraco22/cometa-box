import hashlib
import hmac
import secrets


class ApiKeyManager:
    """Generación, hashing SHA-256, verificación en tiempo constante y enmascarado de API Keys."""

    @staticmethod
    def generate_token(
        prefix: str = "onk",
        env: str = "live",
        num_bytes: int = 32,
    ) -> str:
        random_str = secrets.token_urlsafe(num_bytes)
        return f"{prefix}_{env}_{random_str}"

    @staticmethod
    def hash_key(raw_key: str) -> str:
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    @staticmethod
    def verify_key(raw_key: str, expected_hash: str) -> bool:
        return hmac.compare_digest(ApiKeyManager.hash_key(raw_key), expected_hash)

    @staticmethod
    def mask_key(raw_key: str) -> str:
        if len(raw_key) <= 16:
            return raw_key
        return f"{raw_key[:12]}...{raw_key[-4:]}"
