from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_ph = PasswordHasher()


class SysPasswordHasher:
    """Hashing y verificación de contraseñas con Argon2."""

    @staticmethod
    def hash_password(password: str) -> str:
        return _ph.hash(password)

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        try:
            _ph.verify(hashed_password, password)
            return True
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
