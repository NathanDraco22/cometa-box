from contextlib import asynccontextmanager
from copy import deepcopy
from types import SimpleNamespace
from typing import Any, Self

import pytest

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.invoices import complete_invoice
from appointment_business.core.invoices.pipeline.build_pipeline import (
    build_complete_invoice_pipeline,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.clients.models.client_model import (
    ClientInDb,
)
from appointment_business.repos.v1.common.models import (
    BankAccountSnapshot,
    ClientInfo,
    MixedPaymentPart,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    InvoiceInDb,
    InvoicesRepository,
    UpdateInvoice,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    CreateReceipt,
    ReceiptInDb,
    ReceiptsRepository,
)
from appointment_business.repos.v1.users import UserInDb


class FakeSessionTransaction:
    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeSession:
    async def start_transaction(self) -> FakeSessionTransaction:
        return FakeSessionTransaction()


@asynccontextmanager
async def fake_session_factory():
    yield FakeSession()


def _user(user_id: str = "U1") -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        createdAt=1,
    )


def _client_info() -> ClientInfo:
    return ClientInfo(id="C1", fullName="Ana Pérez", phone="88888888")


def _user_info() -> UserInfo:
    return UserInfo(id="U1", username="user-U1", fullName="User U1")


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {
        "createdAt": 1,
        "taxRate": 0,
        "enableProductsModule": True,
        "enableBillingModule": True,
        "useMixedPayments": True,
    }
    values.update(overrides)
    return AppSettingInDb(**values)


def _snapshot(
    bank_account_id: str,
    *,
    bank_name: str = "BAC Credomatic Honduras",
    account_name: str = "BAC Ventas POS",
) -> BankAccountSnapshot:
    return BankAccountSnapshot(
        id=bank_account_id,
        bankCode="HN_BAC",
        bankName=bank_name,
        accountName=account_name,
        holderName="Inversiones Neptuno S.A.",
        accountNumber="741234567",
    )


def _sale_item(price: int = 10000) -> SaleItem:
    return SaleItem(
        product=ProductItem(
            id="P1",
            name="Consulta",
            code="SRV-1",
            productType="service",
        ),
        quantity=1,
        cost=0,
        price=price,
    )


def _invoice(
    invoice_id: str = "I1",
    *,
    payment_type: str = "cash",
    bank_account_id: str | None = None,
    mixed_payments: list[MixedPaymentPart] | None = None,
    total: int = 0,
    bank_reference: str = "",
    items: list[SaleItem] | None = None,
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber="FAC-000001",
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=_user_info(),
        saleItems=items if items is not None else [_sale_item()],
        status="draft",
        paymentType=payment_type,  # type: ignore[arg-type]
        bankReference=bank_reference,
        bankAccountId=bank_account_id,
        mixedPayments=mixed_payments or [],
        total=total,
        createdAt=1,
    )


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb) -> None:
        self.settings = settings

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings

    async def get_settings(self) -> AppSettingInDb:
        return self.settings


class FakeBankAccountsRepository:
    def __init__(
        self,
        snapshots: dict[str, BankAccountSnapshot] | None = None,
        *,
        inactive_ids: set[str] | None = None,
    ) -> None:
        self.snapshots = snapshots or {}
        self.inactive_ids = inactive_ids or set()
        self.resolve_calls: list[tuple[str, Any]] = []

    async def resolve_snapshot(
        self, bank_account_id: str, session: Any = None
    ) -> BankAccountSnapshot:
        self.resolve_calls.append((bank_account_id, session))
        if bank_account_id in self.inactive_ids:
            raise BusinessRuleException("BANK_ACCOUNT_INACTIVE")
        snapshot = self.snapshots.get(bank_account_id)
        if snapshot is None:
            raise BusinessRuleException("BANK_ACCOUNT_NOT_FOUND")
        return snapshot.model_copy()


class FakeInvoicesRepository:
    def __init__(self, invoices: list[InvoiceInDb] | None = None) -> None:
        self.invoices: dict[str, InvoiceInDb] = {
            invoice.id: invoice for invoice in invoices or []
        }
        self.updates: list[dict[str, Any]] = []

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        return self.invoices.get(invoice_id)

    async def update_invoice_fields(
        self,
        invoice_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> InvoiceInDb | None:
        invoice = self.invoices.get(invoice_id)
        if invoice is None:
            return None

        self.updates.append(deepcopy(fields))
        updated = InvoiceInDb.model_validate(
            {**invoice.model_dump(), **deepcopy(fields)}
        )
        self.invoices[invoice_id] = updated
        return updated


class FakeProductsRepository:
    async def get_product_by_id(
        self, product_id: str, session: Any = None
    ) -> None:
        return None

    async def apply_quantity_attempts(
        self,
        attempts: list[Any],
        branch_id: str,
        updated_at: int | None = None,
        session: Any = None,
    ) -> None:
        return None


class FakeProductMovementsRepository:
    async def create_movements_batch(
        self,
        creates: list[Any],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> list[Any]:
        return []


class FakeReceiptsRepository:
    def __init__(self) -> None:
        self.created: list[CreateReceipt] = []
        self.snapshots: list[BankAccountSnapshot | None] = []

    async def create_receipt(
        self,
        create: CreateReceipt,
        created_by: UserInDb,
        session: Any = None,
        *,
        apply_payments: bool = True,
        bank_account_snapshot: BankAccountSnapshot | None = None,
    ) -> ReceiptInDb:
        self.created.append(create)
        self.snapshots.append(bank_account_snapshot)
        return ReceiptInDb(
            id=f"R{len(self.created)}",
            docNumber=f"REC-{len(self.created):06d}",
            clientId=create.clientId,
            clientInfo=_client_info(),
            appliedInvoices=create.appliedInvoices,
            paymentMethod=create.paymentMethod,
            bankAccountId=create.bankAccountId,
            bankAccountSnapshot=bank_account_snapshot,
            total=create.total,
            isMixedPayment=create.isMixedPayment,
            createdBy=_user_info(),
            createdAt=1,
        )


class FakeAppointmentsRepository:
    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: Any,
        session: Any = None,
    ) -> None:
        return None


async def _complete(
    invoice: InvoiceInDb,
    *,
    settings: AppSettingInDb,
    bank_accounts_repo: FakeBankAccountsRepository,
) -> tuple[InvoiceInDb, FakeInvoicesRepository, FakeReceiptsRepository]:
    invoices_repo = FakeInvoicesRepository([invoice])
    receipts_repo = FakeReceiptsRepository()
    pipeline = build_complete_invoice_pipeline(
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(settings),  # type: ignore[arg-type]
        products_repo=FakeProductsRepository(),  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        appointments_repo=FakeAppointmentsRepository(),  # type: ignore[arg-type]
        product_movements_repo=FakeProductMovementsRepository(),  # type: ignore[arg-type]
        bank_accounts_repo=bank_accounts_repo,  # type: ignore[arg-type]
    )
    result = await complete_invoice(
        invoice.id,
        _user(),
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )
    return result, invoices_repo, receipts_repo


# --- Facturas: pago simple ------------------------------------------------


@pytest.mark.asyncio
async def test_complete_transfer_without_bank_account_is_required() -> None:
    bank_repo = FakeBankAccountsRepository()

    with pytest.raises(BusinessRuleException) as error:
        await _complete(
            _invoice(payment_type="transfer", bank_reference="REF-1"),
            settings=_settings(useBankAccounts=True),
            bank_accounts_repo=bank_repo,
        )

    assert error.value.code == "BANK_ACCOUNT_REQUIRED"
    assert bank_repo.resolve_calls == []


@pytest.mark.asyncio
async def test_complete_transfer_with_missing_or_inactive_account_is_denied() -> (
    None
):
    with pytest.raises(BusinessRuleException) as missing:
        await _complete(
            _invoice(
                payment_type="transfer",
                bank_reference="REF-1",
                bank_account_id="BA-MISSING",
            ),
            settings=_settings(useBankAccounts=True),
            bank_accounts_repo=FakeBankAccountsRepository(),
        )
    assert missing.value.code == "BANK_ACCOUNT_NOT_FOUND"

    with pytest.raises(BusinessRuleException) as inactive:
        await _complete(
            _invoice(
                payment_type="transfer",
                bank_reference="REF-1",
                bank_account_id="BA-INACTIVE",
            ),
            settings=_settings(useBankAccounts=True),
            bank_accounts_repo=FakeBankAccountsRepository(
                inactive_ids={"BA-INACTIVE"}
            ),
        )
    assert inactive.value.code == "BANK_ACCOUNT_INACTIVE"


@pytest.mark.asyncio
async def test_complete_transfer_with_valid_account_persists_snapshot() -> None:
    bank_repo = FakeBankAccountsRepository(
        {"BA1": _snapshot("BA1")}
    )

    result, _, _ = await _complete(
        _invoice(
            payment_type="transfer",
            bank_reference="REF-1",
            bank_account_id="BA1",
        ),
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )

    assert result.status == "completed"
    assert result.bankAccountId == "BA1"
    assert result.bankAccountSnapshot is not None
    assert result.bankAccountSnapshot.bankName == "BAC Credomatic Honduras"
    assert result.bankAccountSnapshot.accountName == "BAC Ventas POS"
    assert [call[0] for call in bank_repo.resolve_calls] == ["BA1"]


@pytest.mark.asyncio
async def test_complete_with_flag_off_ignores_bank_account() -> None:
    bank_repo = FakeBankAccountsRepository({"BA1": _snapshot("BA1")})

    result, _, _ = await _complete(
        _invoice(
            payment_type="transfer",
            bank_reference="REF-1",
            bank_account_id="BA1",
        ),
        settings=_settings(useBankAccounts=False),
        bank_accounts_repo=bank_repo,
    )

    assert result.status == "completed"
    assert result.bankAccountId is None
    assert result.bankAccountSnapshot is None
    assert bank_repo.resolve_calls == []


@pytest.mark.asyncio
async def test_complete_transfer_without_account_works_when_flag_off() -> None:
    result, _, _ = await _complete(
        _invoice(payment_type="transfer", bank_reference="REF-1"),
        settings=_settings(useBankAccounts=False),
        bank_accounts_repo=FakeBankAccountsRepository(),
    )

    assert result.status == "completed"
    assert result.bankAccountId is None
    assert result.bankAccountSnapshot is None


@pytest.mark.asyncio
async def test_complete_cash_ignores_sent_bank_account() -> None:
    bank_repo = FakeBankAccountsRepository({"BA1": _snapshot("BA1")})

    result, _, _ = await _complete(
        _invoice(payment_type="cash", bank_account_id="BA1"),
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )

    assert result.status == "completed"
    assert result.bankAccountId is None
    assert result.bankAccountSnapshot is None
    assert bank_repo.resolve_calls == []


# --- Facturas: pago mixto ------------------------------------------------


@pytest.mark.asyncio
async def test_complete_mixed_resolves_each_part_and_creates_receipts() -> None:
    bank_repo = FakeBankAccountsRepository(
        {
            "BA-CARD": _snapshot("BA-CARD", account_name="Tarjetas"),
            "BA-TRANSFER": _snapshot("BA-TRANSFER", account_name="Transferencias"),
        }
    )
    invoice = _invoice(
        payment_type="mixed",
        mixed_payments=[
            MixedPaymentPart(method="cash", amount=4000),
            MixedPaymentPart(
                method="card",
                amount=3000,
                bankReference="REF-CARD",
                bankAccountId="BA-CARD",
            ),
            MixedPaymentPart(
                method="transfer",
                amount=3000,
                bankReference="REF-TRANSFER",
                bankAccountId="BA-TRANSFER",
            ),
        ],
    )

    result, _, receipts_repo = await _complete(
        invoice,
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )

    assert result.status == "completed"
    assert result.bankAccountId is None
    assert result.bankAccountSnapshot is None
    assert [
        (
            part.method,
            part.bankAccountId,
            part.bankAccountSnapshot.id
            if part.bankAccountSnapshot is not None
            else None,
        )
        for part in result.mixedPayments
    ] == [
        ("cash", None, None),
        ("card", "BA-CARD", "BA-CARD"),
        ("transfer", "BA-TRANSFER", "BA-TRANSFER"),
    ]

    assert [receipt.paymentMethod for receipt in receipts_repo.created] == [
        "cash",
        "card",
        "transfer",
    ]
    assert [
        receipt.bankAccountId for receipt in receipts_repo.created
    ] == [None, "BA-CARD", "BA-TRANSFER"]
    assert [
        snapshot.id if snapshot is not None else None
        for snapshot in receipts_repo.snapshots
    ] == [None, "BA-CARD", "BA-TRANSFER"]
    assert receipts_repo.snapshots[1] is not None
    assert receipts_repo.snapshots[1].accountName == "Tarjetas"


@pytest.mark.asyncio
async def test_complete_mixed_part_without_account_is_required() -> None:
    invoice = _invoice(
        payment_type="mixed",
        mixed_payments=[
            MixedPaymentPart(method="cash", amount=5000),
            MixedPaymentPart(
                method="card", amount=5000, bankReference="REF-CARD"
            ),
        ],
    )

    with pytest.raises(BusinessRuleException) as error:
        await _complete(
            invoice,
            settings=_settings(useBankAccounts=True),
            bank_accounts_repo=FakeBankAccountsRepository(),
        )

    assert error.value.code == "BANK_ACCOUNT_REQUIRED"


# --- Snapshot histórico ---------------------------------------------------


@pytest.mark.asyncio
async def test_bank_account_changes_do_not_alter_historic_snapshot() -> None:
    snapshot = _snapshot("BA1")
    bank_repo = FakeBankAccountsRepository({"BA1": snapshot})

    result, invoices_repo, _ = await _complete(
        _invoice(
            payment_type="transfer",
            bank_reference="REF-1",
            bank_account_id="BA1",
        ),
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )
    original = result.bankAccountSnapshot
    assert original is not None

    # La cuenta se renombra y desactiva después de la transacción.
    bank_repo.snapshots["BA1"] = _snapshot(
        "BA1",
        bank_name="Banco Renombrado",
        account_name="Cuenta Nueva",
    )
    bank_repo.inactive_ids.add("BA1")

    stored = await invoices_repo.get_invoice_by_id(result.id)
    assert stored is not None
    assert stored.bankAccountSnapshot is not None
    assert stored.bankAccountSnapshot.bankName == "BAC Credomatic Honduras"
    assert stored.bankAccountSnapshot.accountName == "BAC Ventas POS"


# --- Sanitización del repositorio de facturas ----------------------------


class FakeClientsRepository:
    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        if client_id != "C1":
            return None
        return ClientInDb(
            id="C1",
            fullName="Ana Pérez",
            phone="88888888",
            email="ana@example.com",
            createdAt=1,
        )


class FakeCountersRepository:
    def __init__(self) -> None:
        self.value = 0

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> SimpleNamespace:
        self.value += 1
        return SimpleNamespace(value=self.value)


class FakeInvoicesDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents = {
            document["id"]: deepcopy(document) for document in documents or []
        }
        self.created: list[dict[str, Any]] = []
        self.updates: list[dict[str, Any]] = []

    async def create_invoice(
        self, invoice: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(invoice))
        self.documents[invoice["id"]] = deepcopy(invoice)
        return invoice

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(invoice_id)
        return deepcopy(document) if document is not None else None

    async def update_invoice_by_id(
        self,
        invoice_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(invoice_id)
        if document is None:
            return None
        self.updates.append(deepcopy(data))
        document.update(deepcopy(data))
        return deepcopy(document)


def _invoice_repository(
    datasource: FakeInvoicesDataSource | None = None,
    *,
    settings: AppSettingInDb | None = None,
) -> tuple[InvoicesRepository, FakeInvoicesDataSource]:
    ds = datasource or FakeInvoicesDataSource()
    repository = InvoicesRepository(
        ds,  # type: ignore[arg-type]
        FakeClientsRepository(),  # type: ignore[arg-type]
        FakeCountersRepository(),  # type: ignore[arg-type]
        FakeAppSettingsRepository(settings or _settings()),  # type: ignore[arg-type]
    )
    return repository, ds


def _invoice_document(invoice_id: str = "I1") -> dict[str, Any]:
    return {
        "id": invoice_id,
        "docNumber": "FAC-000001",
        "clientId": "C1",
        "clientInfo": _client_info().model_dump(),
        "createdBy": _user_info().model_dump(),
        "saleItems": [_sale_item().model_dump()],
        "status": "draft",
        "paymentType": "transfer",
        "bankReference": "REF-1",
        "bankAccountId": "OLD",
        "bankAccountSnapshot": _snapshot("OLD").model_dump(),
        "mixedPayments": [],
        "total": 10000,
        "createdAt": 1,
        "isDeleted": False,
    }


@pytest.mark.asyncio
async def test_create_invoice_strips_client_supplied_snapshots() -> None:
    repository, datasource = _invoice_repository()
    part = MixedPaymentPart(
        method="card",
        amount=10000,
        bankReference="REF-1",
        bankAccountId="BA1",
        bankAccountSnapshot=_snapshot("CLIENT-FAKE"),
    )

    created = await repository.create_invoice(
        CreateInvoice(
            clientId="C1",
            paymentType="mixed",
            mixedPayments=[part],
            bankAccountId="BA1",
        ),
        _user(),
    )

    assert created.bankAccountId == "BA1"
    assert created.bankAccountSnapshot is None
    stored_part = datasource.created[0]["mixedPayments"][0]
    assert stored_part["bankAccountId"] == "BA1"
    assert stored_part["bankAccountSnapshot"] is None


@pytest.mark.asyncio
async def test_update_invoice_strips_and_invalidates_snapshots() -> None:
    repository, datasource = _invoice_repository(
        FakeInvoicesDataSource([_invoice_document()])
    )
    part = MixedPaymentPart(
        method="card",
        amount=10000,
        bankReference="REF-1",
        bankAccountId="BA1",
        bankAccountSnapshot=_snapshot("CLIENT-FAKE"),
    )

    updated = await repository.update_invoice_by_id(
        "I1",
        UpdateInvoice(
            paymentType="mixed",
            mixedPayments=[part],
            bankAccountId="BA1",
        ),
    )

    assert updated is not None
    assert updated.bankAccountSnapshot is None
    assert datasource.updates[-1]["bankAccountSnapshot"] is None
    assert datasource.updates[-1]["mixedPayments"][0][
        "bankAccountSnapshot"
    ] is None


# --- Recibos directos -----------------------------------------------------


class FakeReceiptsDataSource:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []

    async def create_receipt(
        self, receipt: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(receipt))
        return receipt


class FakeReceiptClientsRepository:
    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        return ClientInDb(
            id=client_id,
            fullName="Ana Pérez",
            phone="88888888",
            email="ana@example.com",
            createdAt=1,
        )


class FakeReceiptInvoicesRepository:
    def __init__(self, invoice: InvoiceInDb) -> None:
        self.invoices = {invoice.id: invoice}
        self.updates: list[dict[str, Any]] = []

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        return self.invoices.get(invoice_id)

    async def update_invoice_fields(
        self,
        invoice_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> InvoiceInDb | None:
        self.updates.append(deepcopy(fields))
        invoice = self.invoices[invoice_id]
        updated = invoice.model_copy(update=fields)
        self.invoices[invoice_id] = updated
        return updated


def _receipt_repository(
    *,
    settings: AppSettingInDb,
    bank_accounts_repo: FakeBankAccountsRepository,
) -> tuple[
    ReceiptsRepository,
    FakeReceiptsDataSource,
    FakeReceiptInvoicesRepository,
    FakeBankAccountsRepository,
]:
    invoice = InvoiceInDb(
        id="I1",
        docNumber="FAC-000001",
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=_user_info(),
        status="completed",
        financialStatus="pending",
        paymentType="credit",
        total=10000,
        amountPaid=0,
        createdAt=1,
    )
    datasource = FakeReceiptsDataSource()
    invoices_repo = FakeReceiptInvoicesRepository(invoice)
    repository = ReceiptsRepository(
        datasource,  # type: ignore[arg-type]
        FakeCountersRepository(),  # type: ignore[arg-type]
        FakeReceiptClientsRepository(),  # type: ignore[arg-type]
        invoices_repo,  # type: ignore[arg-type]
        FakeAppSettingsRepository(settings),  # type: ignore[arg-type]
        bank_accounts_repo,  # type: ignore[arg-type]
    )
    return repository, datasource, invoices_repo, bank_accounts_repo


def _create_receipt(
    *,
    payment_method: str = "cash",
    bank_account_id: str | None = None,
    bank_reference: str = "",
) -> CreateReceipt:
    return CreateReceipt(
        clientId="C1",
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="I1",
                docNumber="FAC-000001",
                amountApplied=1000,
            )
        ],
        paymentMethod=payment_method,  # type: ignore[arg-type]
        bankReference=bank_reference,
        bankAccountId=bank_account_id,
        total=1000,
    )


@pytest.mark.asyncio
async def test_direct_transfer_receipt_requires_bank_account_when_flag_on() -> (
    None
):
    repository, datasource, _, bank_repo = _receipt_repository(
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=FakeBankAccountsRepository(),
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(
            _create_receipt(
                payment_method="transfer", bank_reference="REF-1"
            ),
            _user(),
        )

    assert error.value.code == "BANK_ACCOUNT_REQUIRED"
    assert datasource.created == []
    assert bank_repo.resolve_calls == []


@pytest.mark.asyncio
async def test_direct_transfer_receipt_persists_snapshot_when_flag_on() -> None:
    bank_repo = FakeBankAccountsRepository({"BA1": _snapshot("BA1")})
    repository, datasource, _, _ = _receipt_repository(
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )

    receipt = await repository.create_receipt(
        _create_receipt(
            payment_method="transfer",
            bank_reference="REF-1",
            bank_account_id="BA1",
        ),
        _user(),
    )

    assert receipt.bankAccountId == "BA1"
    assert receipt.bankAccountSnapshot is not None
    assert receipt.bankAccountSnapshot.accountName == "BAC Ventas POS"
    stored = datasource.created[0]
    assert stored["bankAccountId"] == "BA1"
    assert stored["bankAccountSnapshot"]["id"] == "BA1"
    assert bank_repo.resolve_calls == [("BA1", None)]


@pytest.mark.asyncio
async def test_direct_receipt_with_flag_off_clears_bank_account() -> None:
    bank_repo = FakeBankAccountsRepository({"BA1": _snapshot("BA1")})
    repository, datasource, _, _ = _receipt_repository(
        settings=_settings(useBankAccounts=False),
        bank_accounts_repo=bank_repo,
    )

    receipt = await repository.create_receipt(
        _create_receipt(
            payment_method="transfer",
            bank_reference="REF-1",
            bank_account_id="BA1",
        ),
        _user(),
    )

    assert receipt.bankAccountId is None
    assert receipt.bankAccountSnapshot is None
    assert datasource.created[0]["bankAccountId"] is None
    assert datasource.created[0]["bankAccountSnapshot"] is None
    assert bank_repo.resolve_calls == []


@pytest.mark.asyncio
async def test_direct_cash_receipt_clears_bank_account() -> None:
    bank_repo = FakeBankAccountsRepository({"BA1": _snapshot("BA1")})
    repository, datasource, _, _ = _receipt_repository(
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )

    receipt = await repository.create_receipt(
        _create_receipt(payment_method="cash", bank_account_id="BA1"),
        _user(),
    )

    assert receipt.bankAccountId is None
    assert receipt.bankAccountSnapshot is None
    assert datasource.created[0]["bankAccountId"] is None
    assert bank_repo.resolve_calls == []


@pytest.mark.asyncio
async def test_mixed_receipt_uses_explicit_snapshot_without_lookup() -> None:
    snapshot = _snapshot("BA-CARD")
    bank_repo = FakeBankAccountsRepository()
    repository, datasource, _, _ = _receipt_repository(
        settings=_settings(useBankAccounts=True),
        bank_accounts_repo=bank_repo,
    )

    receipt = await repository.create_receipt(
        _create_receipt(
            payment_method="card",
            bank_reference="REF-1",
            bank_account_id="BA-CARD",
        ),
        _user(),
        apply_payments=False,
        bank_account_snapshot=snapshot,
    )

    assert receipt.bankAccountId == "BA-CARD"
    assert receipt.bankAccountSnapshot == snapshot
    assert datasource.created[0]["bankAccountSnapshot"]["id"] == "BA-CARD"
    assert bank_repo.resolve_calls == []
