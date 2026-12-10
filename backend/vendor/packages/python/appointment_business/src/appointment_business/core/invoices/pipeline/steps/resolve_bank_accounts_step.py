from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.bank_accounts import BankAccountPolicy
from appointment_business.repos.v1.common.models import (
    BankAccountSnapshot,
    MixedPaymentPart,
)

from ..base import PipelineStep
from ..context import CompleteInvoiceContext

_BANK_PAYMENT_TYPES: frozenset[str] = frozenset({"card", "transfer"})


class ResolveInvoiceBankAccountsStep(PipelineStep[CompleteInvoiceContext]):
    """Resuelve la cuenta bancaria de la factura o de cada tramo mixto.

    El cliente solo envía ``bankAccountId``; el servidor valida la cuenta y
    construye el ``bankAccountSnapshot`` inmutable que se persistirá al
    finalizar la factura.
    """

    def __init__(self, bank_accounts_repo) -> None:
        self.bank_accounts_repo = bank_accounts_repo

    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        settings = context.settings
        if invoice is None or settings is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan la factura o la configuración para resolver la "
                "cuenta bancaria.",
            )

        if not settings.useBankAccounts:
            context.invoice = self._clear(invoice)
            return

        if invoice.paymentType == "mixed":
            parts = [
                await self._resolve_part(context, part)
                for part in invoice.mixedPayments
            ]
            context.invoice = invoice.model_copy(
                update={
                    "mixedPayments": parts,
                    "bankAccountId": None,
                    "bankAccountSnapshot": None,
                }
            )
            return

        if invoice.paymentType in _BANK_PAYMENT_TYPES:
            bank_account_id, snapshot = await self._resolve(
                context, invoice.bankAccountId, invoice.paymentType
            )
            context.invoice = invoice.model_copy(
                update={
                    "bankAccountId": bank_account_id,
                    "bankAccountSnapshot": snapshot,
                    "mixedPayments": self._clear_parts(invoice.mixedPayments),
                }
            )
            return

        context.invoice = self._clear(invoice)

    async def _resolve_part(
        self,
        context: CompleteInvoiceContext,
        part: MixedPaymentPart,
    ) -> MixedPaymentPart:
        if part.method not in _BANK_PAYMENT_TYPES:
            return part.model_copy(
                update={
                    "bankAccountId": None,
                    "bankAccountSnapshot": None,
                }
            )

        bank_account_id, snapshot = await self._resolve(
            context, part.bankAccountId, part.method
        )
        return part.model_copy(
            update={
                "bankAccountId": bank_account_id,
                "bankAccountSnapshot": snapshot,
            }
        )

    async def _resolve(
        self,
        context: CompleteInvoiceContext,
        bank_account_id: str | None,
        payment_type: str,
    ) -> tuple[str, BankAccountSnapshot]:
        decision = BankAccountPolicy.validate_payment_bank_account(
            use_bank_accounts=True,
            payment_type=payment_type,
            bank_account_id=bank_account_id,
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "BANK_ACCOUNT_REQUIRED",
                decision.reason,
            )

        normalized_id = (bank_account_id or "").strip()
        snapshot = await self.bank_accounts_repo.resolve_snapshot(
            normalized_id, session=context.session
        )
        return normalized_id, snapshot

    @classmethod
    def _clear(cls, invoice):
        return invoice.model_copy(
            update={
                "bankAccountId": None,
                "bankAccountSnapshot": None,
                "mixedPayments": cls._clear_parts(invoice.mixedPayments),
            }
        )

    @staticmethod
    def _clear_parts(
        parts: list[MixedPaymentPart],
    ) -> list[MixedPaymentPart]:
        return [
            part.model_copy(
                update={
                    "bankAccountId": None,
                    "bankAccountSnapshot": None,
                }
            )
            for part in parts
        ]


__all__ = ["ResolveInvoiceBankAccountsStep"]
