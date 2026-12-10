from pydantic import BaseModel, Field, field_validator


def _normalize_required(value: str, field_name: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} es obligatorio.")
    return normalized


class BaseBankAccount(BaseModel):
    """Datos comunes de una cuenta bancaria del tenant."""

    bankCode: str = Field(min_length=1, max_length=32)
    bankName: str = Field(min_length=1, max_length=80)
    countryCode: str = Field(default="", max_length=8)
    accountName: str = Field(min_length=1, max_length=64)
    holderName: str = Field(min_length=1, max_length=100)
    accountNumber: str = Field(default="", max_length=40)
    isActive: bool = True

    @field_validator("bankCode", mode="after")
    @classmethod
    def _strip_bank_code(cls, value: str) -> str:
        return _normalize_required(value, "bankCode")

    @field_validator("bankName", mode="after")
    @classmethod
    def _strip_bank_name(cls, value: str) -> str:
        return _normalize_required(value, "bankName")

    @field_validator("accountName", mode="after")
    @classmethod
    def _strip_account_name(cls, value: str) -> str:
        return _normalize_required(value, "accountName")

    @field_validator("holderName", mode="after")
    @classmethod
    def _strip_holder_name(cls, value: str) -> str:
        return _normalize_required(value, "holderName")

    @field_validator("countryCode", "accountNumber", mode="after")
    @classmethod
    def _strip_optional(cls, value: str) -> str:
        return value.strip()


class CreateBankAccount(BaseBankAccount):
    pass


class UpdateBankAccount(BaseModel):
    """Actualización parcial; todos los campos son opcionales."""

    bankCode: str | None = Field(default=None, min_length=1, max_length=32)
    bankName: str | None = Field(default=None, min_length=1, max_length=80)
    countryCode: str | None = Field(default=None, max_length=8)
    accountName: str | None = Field(default=None, min_length=1, max_length=64)
    holderName: str | None = Field(default=None, min_length=1, max_length=100)
    accountNumber: str | None = Field(default=None, max_length=40)
    isActive: bool | None = None

    @field_validator("bankCode", mode="after")
    @classmethod
    def _strip_bank_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required(value, "bankCode")

    @field_validator("bankName", mode="after")
    @classmethod
    def _strip_bank_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required(value, "bankName")

    @field_validator("accountName", mode="after")
    @classmethod
    def _strip_account_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required(value, "accountName")

    @field_validator("holderName", mode="after")
    @classmethod
    def _strip_holder_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required(value, "holderName")

    @field_validator("countryCode", "accountNumber", mode="after")
    @classmethod
    def _strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()


class BankAccountInDb(BaseBankAccount):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
    deletedAt: int | None = None


__all__ = [
    "BankAccountInDb",
    "BaseBankAccount",
    "CreateBankAccount",
    "UpdateBankAccount",
]
