from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from appointment_business.core.policies.common import PolicyDecision

BANK_ACCOUNT_PAYMENT_TYPES: frozenset[str] = frozenset({"card", "transfer"})


def _normalized(value: str | None) -> str:
    return value.strip().lower() if value else ""


class BankAccountPolicy:
    """Reglas puras de cuentas bancarias y métodos de pago."""

    @staticmethod
    def requires_bank_account(
        use_bank_accounts: bool,
        payment_type: str,
    ) -> bool:
        """Solo tarjeta y transferencia exigen cuenta cuando el flag está activo."""

        return (
            use_bank_accounts
            and _normalized(payment_type) in BANK_ACCOUNT_PAYMENT_TYPES
        )

    @staticmethod
    def should_clear_bank_account(payment_type: str) -> bool:
        """Métodos que no usan banco deben descartar ``bankAccountId``."""

        return _normalized(payment_type) not in BANK_ACCOUNT_PAYMENT_TYPES

    @classmethod
    def validate_payment_bank_account(
        cls,
        *,
        use_bank_accounts: bool,
        payment_type: str,
        bank_account_id: str | None,
    ) -> PolicyDecision:
        if not cls.requires_bank_account(use_bank_accounts, payment_type):
            return PolicyDecision.allow()

        if not _normalized(bank_account_id):
            return PolicyDecision.deny(
                code="BANK_ACCOUNT_REQUIRED",
                reason=(
                    "Debe seleccionar una cuenta bancaria para pagos por "
                    "transferencia o tarjeta."
                ),
            )

        return PolicyDecision.allow()

    @staticmethod
    def _part_value(part: Any, *names: str) -> Any:
        if isinstance(part, Mapping):
            for name in names:
                if name in part:
                    return part[name]
            return None

        for name in names:
            if hasattr(part, name):
                return getattr(part, name)
        return None

    @classmethod
    def validate_mixed_payment_bank_accounts(
        cls,
        *,
        use_bank_accounts: bool,
        parts: Iterable[Any],
    ) -> PolicyDecision:
        for part in parts:
            payment_type = cls._part_value(
                part,
                "paymentType",
                "payment_type",
                "method",
            )
            bank_account_id = cls._part_value(
                part,
                "bankAccountId",
                "bank_account_id",
            )
            decision = cls.validate_payment_bank_account(
                use_bank_accounts=use_bank_accounts,
                payment_type=str(payment_type or ""),
                bank_account_id=(
                    str(bank_account_id) if bank_account_id is not None else None
                ),
            )
            if not decision.allowed:
                return decision

        return PolicyDecision.allow()

    @staticmethod
    def validate_bank_account_fields(
        *,
        bank_code: str | None,
        bank_name: str | None,
        account_name: str | None,
        holder_name: str | None,
    ) -> PolicyDecision:
        required_fields = {
            "bankCode": bank_code,
            "bankName": bank_name,
            "accountName": account_name,
            "holderName": holder_name,
        }

        for field_name, value in required_fields.items():
            if value is None or not value.strip():
                return PolicyDecision.deny(
                    code="BANK_ACCOUNT_INVALID",
                    reason=f"El campo {field_name} es obligatorio.",
                )

        return PolicyDecision.allow()


__all__ = ["BANK_ACCOUNT_PAYMENT_TYPES", "BankAccountPolicy"]
