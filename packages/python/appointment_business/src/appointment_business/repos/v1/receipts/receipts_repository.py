from typing import Any

from onion_auth import CounterManager

from appointment_business.core.branches import BranchResolver
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.bank_accounts import BankAccountPolicy
from appointment_business.core.policies.branches import BranchPolicy
from appointment_business.core.policies.invoices import InvoicePolicy
from appointment_business.core.policies.receipts import ReceiptPaymentPolicy
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.bank_accounts import BankAccountsRepository
from appointment_business.repos.v1.clients import ClientsRepository
from appointment_business.repos.v1.common.models import (
    BankAccountSnapshot,
    ClientInfo,
    UserInfo,
)
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.repos.v1.invoices import InvoicesRepository
from appointment_business.repos.v1.users.models.user_model import UserInDb
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.receipts_datasource import ReceiptsDataSource
from .models.receipt_model import (
    CreateReceipt,
    ReceiptInDb,
)
from .models.receipt_totals import (
    ReceiptPaymentMethodTotal,
    ReceiptTotals,
)


class ReceiptsRepository:
    _instance: "ReceiptsRepository|None" = None

    def __init__(
        self,
        receipts_ds: ReceiptsDataSource,
        counters_repo: CountersRepository | None = None,
        clients_repo: ClientsRepository | None = None,
        invoices_repo: InvoicesRepository | None = None,
        app_settings_repo: AppSettingsRepository | None = None,
        bank_accounts_repo: BankAccountsRepository | None = None,
        branch_resolver: BranchResolver | None = None,
    ):
        self.receipts_ds = receipts_ds
        self.counters_repo = (
            counters_repo
            if counters_repo is not None
            else CountersRepository.get_instance()
        )
        self.clients_repo = (
            clients_repo
            if clients_repo is not None
            else ClientsRepository.get_instance()
        )
        self.invoices_repo = (
            invoices_repo
            if invoices_repo is not None
            else InvoicesRepository.get_instance()
        )
        self.app_settings_repo = (
            app_settings_repo
            if app_settings_repo is not None
            else AppSettingsRepository.get_instance()
        )
        self.bank_accounts_repo = (
            bank_accounts_repo
            if bank_accounts_repo is not None
            else BankAccountsRepository.get_instance()
        )
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    async def _validate_branch_query(self, branch_id: str | None) -> None:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)

    async def resolve_branch(self, create: CreateReceipt) -> CreateReceipt:
        requested = (
            create.branchId if "branchId" in create.model_fields_set else None
        )
        branch_id = await self.branch_resolver.resolve(requested)
        return create.model_copy(update={"branchId": branch_id})

    @classmethod
    def get_instance(cls) -> "ReceiptsRepository":
        if cls._instance is None:
            cls._instance = cls(ReceiptsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(receipt: Any) -> list[str]:
        if isinstance(receipt, ReceiptInDb):
            doc_number = receipt.docNumber
            client_info: Any = receipt.clientInfo
        else:
            doc_number = receipt.get("docNumber")
            client_info = receipt.get("clientInfo") or {}

        if isinstance(client_info, ClientInfo):
            full_name = client_info.fullName
            phone = client_info.phone
        else:
            full_name = client_info.get("fullName")
            phone = client_info.get("phone")

        return SearchTools.generate_prefixes(
            doc_number,
            full_name,
            phone,
        )

    @staticmethod
    def _user_info(user: UserInDb) -> UserInfo:
        return UserInfo(
            id=user.id,
            username=user.username,
            fullName=user.fullName,
        )

    @staticmethod
    def _client_info(client: Any) -> ClientInfo:
        return ClientInfo(
            id=client.id,
            fullName=client.fullName,
            phone=client.phone,
            email=client.email,
        )

    async def resolve_client_info(self, client_id: str) -> ClientInfo:
        client = await self.clients_repo.get_client_by_id(client_id)
        if client is None:
            raise BusinessRuleException(
                "CLIENT_NOT_FOUND",
                f"No existe el cliente {client_id}.",
            )
        return self._client_info(client)

    async def load_and_validate_invoices(
        self,
        create: CreateReceipt,
        session: Any = None,
    ) -> list[Any]:
        invoices: list[Any] = []

        for applied in create.appliedInvoices:
            invoice = await self.invoices_repo.get_invoice_by_id(
                applied.invoiceId, session=session
            )
            if invoice is None:
                raise BusinessRuleException(
                    "INVOICE_NOT_FOUND",
                    f"No existe la factura {applied.invoiceId}.",
                )
            if invoice.status != "completed":
                raise BusinessRuleException(
                    "INVOICE_NOT_COMPLETED",
                    (
                        "Solo las facturas completadas pueden recibir pagos "
                        f"(factura {invoice.docNumber}: {invoice.status})."
                    ),
                )
            if invoice.paymentType != "credit":
                raise BusinessRuleException(
                    "INVOICE_NOT_ON_CREDIT",
                    (
                        "Solo las facturas con paymentType credit aceptan "
                        "abonos; las de contado se liquidan al completar."
                    ),
                )
            if invoice.clientId != create.clientId:
                raise BusinessRuleException(
                    "RECEIPT_PAYMENT_INVALID",
                    (
                        "Todas las facturas del recibo deben pertenecer al "
                        "mismo cliente."
                    ),
                )
            branch_decision = BranchPolicy.validate_branch_match(
                document_branch_id=create.branchId,
                related_branch_id=invoice.branchId,
            )
            if not branch_decision.allowed:
                raise BusinessRuleException(
                    branch_decision.code or "BRANCH_MISMATCH",
                    branch_decision.reason,
                )
            if applied.amountApplied > invoice.totalRemaining:
                raise BusinessRuleException(
                    "PAYMENT_EXCEEDS_REMAINING",
                    (
                        "El monto aplicado supera el saldo pendiente de la "
                        f"factura {invoice.docNumber} "
                        f"({invoice.totalRemaining})."
                    ),
                )

            invoices.append(invoice)

        return invoices

    async def apply_payments_to_invoices(
        self,
        create: CreateReceipt,
        invoices: list[Any],
        session: Any = None,
    ) -> None:
        now = TimeTools.get_now_in_milliseconds()

        for applied, invoice in zip(
            create.appliedInvoices, invoices, strict=True
        ):
            amount_paid = invoice.amountPaid + applied.amountApplied
            financial_status = InvoicePolicy.compute_financial_status(
                invoice.total, amount_paid
            )
            fields: dict[str, Any] = {
                "amountPaid": amount_paid,
                "financialStatus": financial_status,
                "paidAt": now if financial_status == "paid" else None,
                "updatedAt": now,
            }

            updated = await self.invoices_repo.update_invoice_fields(
                invoice.id, fields, session=session
            )
            if updated is None:
                raise BusinessRuleException(
                    "INVOICE_NOT_FOUND",
                    f"No existe la factura {invoice.id}.",
                )

    async def revert_invoice_payments(
        self,
        receipt: ReceiptInDb,
        session: Any = None,
    ) -> None:
        now = TimeTools.get_now_in_milliseconds()

        for applied in receipt.appliedInvoices:
            invoice = await self.invoices_repo.get_invoice_by_id(
                applied.invoiceId, session=session
            )
            if invoice is None:
                raise BusinessRuleException(
                    "INVOICE_NOT_FOUND",
                    f"No existe la factura {applied.invoiceId}.",
                )

            amount_paid = max(0, invoice.amountPaid - applied.amountApplied)
            financial_status = InvoicePolicy.compute_financial_status(
                invoice.total, amount_paid
            )
            fields: dict[str, Any] = {
                "amountPaid": amount_paid,
                "financialStatus": financial_status,
                "paidAt": invoice.paidAt
                if financial_status == "paid"
                else None,
                "updatedAt": now,
            }

            updated = await self.invoices_repo.update_invoice_fields(
                invoice.id, fields, session=session
            )
            if updated is None:
                raise BusinessRuleException(
                    "INVOICE_NOT_FOUND",
                    f"No existe la factura {invoice.id}.",
                )

    async def persist_receipt(
        self,
        create: CreateReceipt,
        created_by: UserInDb,
        client_info: ClientInfo | None = None,
        session: Any = None,
        *,
        bank_account_snapshot: BankAccountSnapshot | None = None,
    ) -> ReceiptInDb:
        if client_info is None:
            client_info = create.clientInfo or (
                await self.resolve_client_info(create.clientId)
            )

        doc_number = await CounterManager(self.counters_repo).next_number(
            "receipt", prefix="REC-", width=6, session=session
        )

        data = create.model_dump(exclude={"clientInfo"})
        data["clientInfo"] = client_info
        data["docNumber"] = doc_number
        data["createdBy"] = self._user_info(created_by)
        data["bankAccountSnapshot"] = (
            bank_account_snapshot.model_dump()
            if bank_account_snapshot is not None
            else None
        )

        new_receipt = ReceiptInDb(
            id=UuidTool.generate_uuid(),
            searchPrefixes=self._build_search_prefixes(data),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            **data,
        )

        await self.receipts_ds.create_receipt(
            new_receipt.model_dump(), session=session
        )

        return new_receipt

    async def resolve_direct_bank_account(
        self,
        create: CreateReceipt,
        settings: Any,
        session: Any = None,
    ) -> tuple[CreateReceipt, BankAccountSnapshot | None]:
        """Valida y resuelve la cuenta de un recibo cobrado directamente.

        El cliente solo envía ``bankAccountId``; el snapshot se construye
        aquí leyendo ``BankAccounts``. Con el flag apagado o en métodos que no
        usan banco, el id se descarta.
        """

        if (
            not settings.useBankAccounts
            or BankAccountPolicy.should_clear_bank_account(
                create.paymentMethod
            )
        ):
            return (
                create.model_copy(update={"bankAccountId": None}),
                None,
            )

        decision = BankAccountPolicy.validate_payment_bank_account(
            use_bank_accounts=True,
            payment_type=create.paymentMethod,
            bank_account_id=create.bankAccountId,
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "BANK_ACCOUNT_REQUIRED",
                decision.reason,
            )

        bank_account_id = (create.bankAccountId or "").strip()
        snapshot = await self.bank_accounts_repo.resolve_snapshot(
            bank_account_id, session=session
        )
        return (
            create.model_copy(update={"bankAccountId": bank_account_id}),
            snapshot,
        )

    @staticmethod
    def _apply_explicit_bank_account(
        create: CreateReceipt,
        bank_account_snapshot: BankAccountSnapshot | None,
    ) -> tuple[CreateReceipt, BankAccountSnapshot | None]:
        """Usa el snapshot ya resuelto por el pipeline, sin volver a consultar.

        Los tramos que no usan banco se limpian igualmente.
        """

        if BankAccountPolicy.should_clear_bank_account(create.paymentMethod):
            return (
                create.model_copy(
                    update={"bankAccountId": None}
                ),
                None,
            )

        return create, bank_account_snapshot

    async def create_receipt(
        self,
        create: CreateReceipt,
        created_by: UserInDb,
        session: Any = None,
        *,
        apply_payments: bool = True,
        bank_account_snapshot: BankAccountSnapshot | None = None,
    ) -> ReceiptInDb:
        create = await self.resolve_branch(create)
        client_info = create.clientInfo
        if client_info is None:
            client_info = await self.resolve_client_info(create.clientId)

        if not apply_payments:
            create, bank_account_snapshot = self._apply_explicit_bank_account(
                create, bank_account_snapshot
            )
            return await self.persist_receipt(
                create,
                created_by,
                client_info=client_info,
                session=session,
                bank_account_snapshot=bank_account_snapshot,
            )

        settings = await self.app_settings_repo.get_or_create_settings()
        decision = ReceiptPaymentPolicy.validate(create, settings)
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "RECEIPT_PAYMENT_INVALID",
                decision.reason,
            )

        create, bank_account_snapshot = await self.resolve_direct_bank_account(
            create, settings, session=session
        )

        invoices = await self.load_and_validate_invoices(
            create, session=session
        )

        if session is not None:
            await self.apply_payments_to_invoices(
                create, invoices, session=session
            )

        return await self.persist_receipt(
            create,
            created_by,
            client_info=client_info,
            session=session,
            bank_account_snapshot=bank_account_snapshot,
        )

    async def get_receipts(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[ReceiptInDb]:
        await self._validate_branch_query(branch_id)
        results = await self.receipts_ds.get_receipts(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )
        return [ReceiptInDb.model_validate(result) for result in results]

    async def get_receipt_by_id(
        self, receipt_id: str, session: Any = None
    ) -> ReceiptInDb | None:
        result = (
            await self.receipts_ds.get_receipt_by_id(
                receipt_id, session=session
            )
            if session is not None
            else await self.receipts_ds.get_receipt_by_id(receipt_id)
        )

        if result is None:
            return None

        return ReceiptInDb.model_validate(result)

    async def get_receipt_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> ReceiptInDb | None:
        result = (
            await self.receipts_ds.get_receipt_by_doc_number(
                doc_number, session=session
            )
            if session is not None
            else await self.receipts_ds.get_receipt_by_doc_number(doc_number)
        )

        if result is None:
            return None

        return ReceiptInDb.model_validate(result)

    @staticmethod
    def validate_receipt_cancellation(receipt: ReceiptInDb) -> None:
        if receipt.isDeleted or receipt.cancelledAt is not None:
            raise BusinessRuleException(
                "RECEIPT_ALREADY_CANCELLED",
                "El recibo ya está cancelado.",
            )
        if receipt.isMixedPayment:
            raise BusinessRuleException(
                "RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY",
                (
                    "Un recibo de pago combinado solo se cancela al cancelar "
                    "su factura origen."
                ),
            )

    async def cancel_receipt(
        self,
        receipt_id: str,
        cancelled_by: UserInDb,
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> ReceiptInDb:
        receipt = await self.get_receipt_by_id(receipt_id, session=session)
        if receipt is None:
            raise BusinessRuleException(
                "RECEIPT_NOT_FOUND",
                f"No existe el recibo {receipt_id}.",
            )

        await self.branch_resolver.assert_document_branch(receipt.branchId)

        self.validate_receipt_cancellation(receipt)

        await self.revert_invoice_payments(receipt, session=session)
        return await self.mark_receipt_cancelled(
            receipt_id,
            cancelled_by,
            reason,
            session=session,
            cancellation_request_id=cancellation_request_id,
        )

    async def mark_receipt_cancelled(
        self,
        receipt_id: str,
        cancelled_by: UserInDb,
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> ReceiptInDb:
        receipt = await self.get_receipt_by_id(receipt_id, session=session)
        if receipt is None:
            raise BusinessRuleException(
                "RECEIPT_NOT_FOUND",
                f"No existe el recibo {receipt_id}.",
            )

        await self.branch_resolver.assert_document_branch(receipt.branchId)

        result = await self.receipts_ds.cancel_receipt_by_id(
            receipt_id,
            self._user_info(cancelled_by).model_dump(),
            reason,
            session=session,
            cancellation_request_id=cancellation_request_id,
        )
        if result is None:
            raise BusinessRuleException(
                "RECEIPT_NOT_FOUND",
                f"No existe el recibo {receipt_id}.",
            )
        return ReceiptInDb.model_validate(result)

    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[ReceiptInDb]:
        results = (
            await self.receipts_ds.get_receipts_by_invoice(
                invoice_id, session=session
            )
            if session is not None
            else await self.receipts_ds.get_receipts_by_invoice(invoice_id)
        )
        return [ReceiptInDb.model_validate(result) for result in results]

    async def get_totals(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ) -> ReceiptTotals:
        await self._validate_branch_query(branch_id)
        result = await self.receipts_ds.get_totals(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )
        if isinstance(result, ReceiptTotals):
            return result
        return ReceiptTotals.model_validate(result)

    async def get_totals_by_payment_method(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ) -> list[ReceiptPaymentMethodTotal]:
        await self._validate_branch_query(branch_id)
        results = await self.receipts_ds.get_totals_by_payment_method(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )
        return [
            result
            if isinstance(result, ReceiptPaymentMethodTotal)
            else ReceiptPaymentMethodTotal.model_validate(result)
            for result in results
        ]

    async def cancel_mixed_receipts_for_invoice(
        self,
        invoice_id: str,
        cancelled_by: UserInDb,
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> int:
        invoice = await self.invoices_repo.get_invoice_by_id(
            invoice_id, session=session
        )
        if invoice is not None:
            await self.branch_resolver.assert_document_branch(
                invoice.branchId
            )

        return await self.receipts_ds.cancel_mixed_receipts_for_invoice(
            invoice_id,
            self._user_info(cancelled_by).model_dump(),
            reason,
            session=session,
            cancellation_request_id=cancellation_request_id,
        )
