from contextlib import asynccontextmanager
from copy import deepcopy
from types import SimpleNamespace
from typing import Any, Self

import pytest
from pydantic import ValidationError

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.receipts import ReceiptPaymentPolicy
from appointment_business.core.receipts import cancel_receipt, create_receipt
from appointment_business.core.receipts.pipeline.build_pipeline import (
    build_cancel_receipt_pipeline,
    build_create_receipt_pipeline,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CreateCashMovement,
)
from appointment_business.repos.v1.clients.models.client_model import (
    ClientInDb,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    PaymentDetail,
    UserInfo,
)
from appointment_business.repos.v1.invoices import InvoiceInDb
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


def _client() -> ClientInDb:
    return ClientInDb(
        id="C1",
        fullName="Ana Pérez",
        phone="88888888",
        email="ana@example.com",
        createdAt=1,
    )


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {
        "createdAt": 1,
        "enableBillingModule": True,
        "currency": "NIO",
        "secondaryCurrency": "USD",
    }
    values.update(overrides)
    return AppSettingInDb(**values)


def _invoice(
    invoice_id: str = "I1",
    *,
    total: int = 10000,
    amount_paid: int = 0,
    status: str = "completed",
    client_id: str = "C1",
    financial_status: str = "pending",
    paid_at: int | None = None,
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber=f"FAC-{invoice_id}",
        clientId=client_id,
        clientInfo=ClientInfo(
            id=client_id, fullName="Ana Pérez", phone="88888888"
        ),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        status=status,  # type: ignore[arg-type]
        financialStatus=financial_status,  # type: ignore[arg-type]
        paymentType="credit",
        total=total,
        amountPaid=amount_paid,
        paidAt=paid_at,
        createdAt=1,
    )


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb | None = None) -> None:
        self.settings = settings or _settings()

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings


class FakeClientsRepository:
    def __init__(self, client: ClientInDb | None = None) -> None:
        self.client = client or _client()

    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        if self.client.id != client_id:
            return None
        return self.client


class FakeCountersRepository:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}
        self.keys: list[str] = []

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> SimpleNamespace:
        self.keys.append(counter_name)
        self.values[counter_name] = self.values.get(counter_name, 0) + 1
        return SimpleNamespace(value=self.values[counter_name])


class FakeInvoicesRepository:
    def __init__(self, invoices: list[InvoiceInDb] | None = None) -> None:
        self.invoices: dict[str, InvoiceInDb] = {
            invoice.id: invoice for invoice in invoices or []
        }
        self.updates: list[tuple[str, dict[str, Any]]] = []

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

        self.updates.append((invoice_id, deepcopy(fields)))
        updated = InvoiceInDb.model_validate(
            {**invoice.model_dump(), **deepcopy(fields)}
        )
        self.invoices[invoice_id] = updated
        return updated


class FakeReceiptsDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.created: list[dict[str, Any]] = []

    async def create_receipt(
        self, receipt: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(receipt))
        self.documents[receipt["id"]] = deepcopy(receipt)
        return receipt

    async def get_receipt_by_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(receipt_id)
        return deepcopy(document) if document is not None else None

    async def get_receipt_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        for document in self.documents.values():
            if document.get("docNumber") == doc_number:
                return deepcopy(document)
        return None

    async def get_receipts(
        self,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        results = []
        for document in self.documents.values():
            if document.get("isDeleted"):
                continue
            if client_id is not None and document.get("clientId") != client_id:
                continue
            if (
                payment_method is not None
                and document.get("paymentMethod") != payment_method
            ):
                continue
            if (
                is_mixed_payment is not None
                and document.get("isMixedPayment") != is_mixed_payment
            ):
                continue
            if exclude_cancelled and document.get("cancelledAt") is not None:
                continue
            if start_date is not None and document.get("createdAt", 0) < start_date:
                continue
            if end_date is not None and document.get("createdAt", 0) > end_date:
                continue
            results.append(deepcopy(document))

        results.sort(key=lambda document: document.get("createdAt", 0), reverse=True)
        return results[offset : offset + limit if limit is not None else None]

    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        return [
            deepcopy(document)
            for document in self.documents.values()
            if not document.get("isDeleted")
            and any(
                applied.get("invoiceId") == invoice_id
                for applied in document.get("appliedInvoices", [])
            )
        ]

    async def update_receipt_by_id(
        self,
        receipt_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(receipt_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        return deepcopy(document)

    async def cancel_receipt_by_id(
        self,
        receipt_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(receipt_id)
        if document is None or document.get("isDeleted"):
            return None
        now = 10_000
        document.update(
            {
                "isDeleted": True,
                "deletedAt": now,
                "cancelledAt": now,
                "cancelledBy": cancelled_by,
                "cancellationReason": reason,
                "updatedAt": now,
            }
        )
        return deepcopy(document)

    async def get_totals(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ):
        from appointment_business.repos.v1.receipts import ReceiptTotals

        receipts = await self.get_receipts(
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )
        return ReceiptTotals(
            count=len(receipts),
            total=sum(receipt["total"] for receipt in receipts),
        )

    async def get_totals_by_payment_method(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ):
        from appointment_business.repos.v1.receipts import (
            ReceiptPaymentMethodTotal,
        )

        receipts = await self.get_receipts(
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )
        grouped: dict[str, ReceiptPaymentMethodTotal] = {}
        for receipt in receipts:
            method = receipt["paymentMethod"]
            current = grouped.get(method)
            if current is None:
                grouped[method] = ReceiptPaymentMethodTotal(
                    paymentMethod=method, count=1, total=receipt["total"]
                )
            else:
                grouped[method] = ReceiptPaymentMethodTotal(
                    paymentMethod=method,
                    count=current.count + 1,
                    total=current.total + receipt["total"],
                )
        return sorted(grouped.values(), key=lambda item: item.paymentMethod)

    async def cancel_mixed_receipts_for_invoice(
        self,
        invoice_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> int:
        return 0


class FakeCashMovementsRepository:
    def __init__(self) -> None:
        self.created: list[CreateCashMovement] = []

    async def create_cash_movement(
        self,
        create: CreateCashMovement,
        created_by: UserInDb,
        session: Any = None,
    ) -> CashMovementInDb:
        self.created.append(create)
        return CashMovementInDb(
            id=f"MOV-{len(self.created)}",
            docNumber=f"MOV-{len(self.created):06d}",
            createdBy=UserInfo(
                id=created_by.id,
                username=created_by.username,
                fullName=created_by.fullName,
            ),
            createdAt=1,
            **create.model_dump(),
        )


def _repository(
    invoices: list[InvoiceInDb] | None = None,
    *,
    receipts_ds: FakeReceiptsDataSource | None = None,
    settings: AppSettingInDb | None = None,
    client: ClientInDb | None = None,
) -> tuple[ReceiptsRepository, FakeReceiptsDataSource, FakeInvoicesRepository]:
    datasource = receipts_ds or FakeReceiptsDataSource()
    invoices_repo = FakeInvoicesRepository(invoices)
    repository = ReceiptsRepository(
        datasource,  # type: ignore[arg-type]
        FakeCountersRepository(),  # type: ignore[arg-type]
        FakeClientsRepository(client),  # type: ignore[arg-type]
        invoices_repo,  # type: ignore[arg-type]
        FakeAppSettingsRepository(settings),  # type: ignore[arg-type]
    )
    return repository, datasource, invoices_repo


def _create(
    invoice_id: str = "I1",
    amount: int = 1000,
    *,
    payment_method: str = "cash",
    bank_reference: str = "",
    total: int | None = None,
    client_info: ClientInfo | None = None,
) -> CreateReceipt:
    return CreateReceipt(
        clientId="C1",
        clientInfo=client_info,
        appliedInvoices=[
            AppliedInvoice(
                invoiceId=invoice_id,
                docNumber=f"FAC-{invoice_id}",
                amountApplied=amount,
            )
        ],
        paymentMethod=payment_method,  # type: ignore[arg-type]
        bankReference=bank_reference,
        total=amount if total is None else total,
    )


def test_receipt_payment_policy_valid_and_sum_mismatch() -> None:
    valid = ReceiptPaymentPolicy.validate(_create(amount=1000), _settings())
    assert valid.allowed is True

    mismatch = ReceiptPaymentPolicy.validate(
        _create(amount=1000, total=900), _settings()
    )
    assert mismatch.allowed is False
    assert mismatch.code == "RECEIPT_PAYMENT_INVALID"

    empty = CreateReceipt(
        clientId="C1", paymentMethod="cash", total=1000
    )
    assert (
        ReceiptPaymentPolicy.validate(empty, _settings()).code
        == "RECEIPT_PAYMENT_INVALID"
    )

    multi = CreateReceipt(
        clientId="C1",
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="I1", docNumber="FAC-I1", amountApplied=500
            ),
            AppliedInvoice(
                invoiceId="I2", docNumber="FAC-I2", amountApplied=500
            ),
        ],
        paymentMethod="cash",
        total=1000,
    )
    assert (
        ReceiptPaymentPolicy.validate(multi, _settings()).code
        == "RECEIPT_PAYMENT_INVALID"
    )


def test_receipt_payment_policy_requires_bank_reference() -> None:
    denied = ReceiptPaymentPolicy.validate(
        _create(payment_method="card", bank_reference=" "), _settings()
    )
    assert denied.allowed is False
    assert denied.code == "RECEIPT_PAYMENT_INVALID"

    allowed = ReceiptPaymentPolicy.validate(
        _create(payment_method="transfer", bank_reference="REF-1"),
        _settings(),
    )
    assert allowed.allowed is True


def test_receipt_payment_policy_cash_detail_and_secondary_currency() -> None:
    settings = _settings(
        secondaryCurrency="USD",
        exchangeRate=36.5,
        allowSecondaryCurrencyPayment=True,
    )
    receipt = _create(amount=1000)
    receipt.paymentDetail = PaymentDetail(
        paidCurrency="USD",
        tenderedAmount=100,
        exchangeRate=36.5,
        changeAmount=2650,
    )
    assert ReceiptPaymentPolicy.validate(receipt, settings).allowed is True

    receipt.paymentDetail = PaymentDetail(
        paidCurrency="USD",
        tenderedAmount=100,
        exchangeRate=36.5,
        changeAmount=100,
    )
    wrong_change = ReceiptPaymentPolicy.validate(receipt, settings)
    assert wrong_change.allowed is False
    assert wrong_change.code == "RECEIPT_PAYMENT_INVALID"

    receipt.paymentDetail = PaymentDetail(
        paidCurrency="USD",
        tenderedAmount=100,
        exchangeRate=36.5,
        changeAmount=2650,
    )
    disabled_secondary = ReceiptPaymentPolicy.validate(
        receipt,
        _settings(
            secondaryCurrency="USD",
            exchangeRate=36.5,
            allowSecondaryCurrencyPayment=False,
        ),
    )
    assert disabled_secondary.allowed is False


def test_receipt_payment_policy_billing_disabled() -> None:
    decision = ReceiptPaymentPolicy.validate(
        _create(), _settings(enableBillingModule=False)
    )
    assert decision.allowed is False
    assert decision.code == "BILLING_MODULE_DISABLED"


@pytest.mark.asyncio
async def test_create_receipt_applies_payment_and_resolves_client() -> None:
    invoices = [_invoice("I1", total=10000, amount_paid=0)]
    repository, datasource, invoices_repo = _repository(invoices)
    create = CreateReceipt(
        clientId="C1",
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="I1", docNumber="FAC-I1", amountApplied=4000
            ),
        ],
        paymentMethod="cash",
        total=4000,
    )

    receipt = await repository.create_receipt(
        create, _user(), session=FakeSession()
    )

    assert receipt.docNumber == "REC-000001"
    assert receipt.clientInfo is not None
    assert receipt.clientInfo.fullName == "Ana Pérez"
    assert receipt.searchPrefixes
    assert invoices_repo.invoices["I1"].amountPaid == 4000
    assert invoices_repo.invoices["I1"].financialStatus == "partiallyPaid"
    assert invoices_repo.invoices["I1"].paidAt is None
    assert datasource.created[0]["docNumber"] == "REC-000001"


@pytest.mark.asyncio
async def test_create_receipt_rejects_invalid_invoices() -> None:
    repository, _, _ = _repository(
        [_invoice("I1", status="draft", total=10000)]
    )
    with pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(_create("I1", 1000), _user())
    assert error.value.code == "INVOICE_NOT_COMPLETED"

    repository, _, _ = _repository(
        [_invoice("I1", total=10000, client_id="C2")]
    )
    with pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(_create("I1", 1000), _user())
    assert error.value.code == "RECEIPT_PAYMENT_INVALID"

    repository, _, _ = _repository(
        [_invoice("I1", total=1000, amount_paid=500)]
    )
    with pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(_create("I1", 600), _user())
    assert error.value.code == "PAYMENT_EXCEEDS_REMAINING"

    repository, _, _ = _repository([])
    with pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(_create("MISSING", 1000), _user())
    assert error.value.code == "INVOICE_NOT_FOUND"


@pytest.mark.asyncio
async def test_create_receipt_orchestrator_updates_payments() -> None:
    repository, datasource, invoices_repo = _repository(
        [_invoice("I1", total=10000, amount_paid=0)]
    )
    pipeline = build_create_receipt_pipeline(
        receipts_repo=repository,  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
    )

    result = await create_receipt(
        _create("I1", 2500),
        _user(),
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )

    assert result.docNumber == "REC-000001"
    assert invoices_repo.invoices["I1"].amountPaid == 2500
    assert invoices_repo.invoices["I1"].financialStatus == "partiallyPaid"
    assert len(datasource.created) == 1


@pytest.mark.asyncio
async def test_create_receipt_on_cash_invoice_is_denied() -> None:
    invoice = _invoice("I1", total=10000, amount_paid=0).model_copy(
        update={"paymentType": "cash"}
    )
    repository, _, _ = _repository([invoice])

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(
            _create("I1", 1000), _user(), session=FakeSession()
        )

    assert error.value.code == "INVOICE_NOT_ON_CREDIT"


@pytest.mark.asyncio
async def test_cancel_receipt_reverts_payments_and_marks_deleted() -> None:
    invoice = _invoice(
        "I1",
        total=10000,
        amount_paid=0,
        financial_status="pending",
    )
    repository, _, invoices_repo = _repository([invoice])
    receipt = await repository.create_receipt(
        _create("I1", 6000), _user(), session=FakeSession()
    )
    assert invoices_repo.invoices["I1"].amountPaid == 6000

    cash_repo = FakeCashMovementsRepository()
    pipeline = build_cancel_receipt_pipeline(
        receipts_repo=repository,  # type: ignore[arg-type]
        cash_movements_repo=cash_repo,  # type: ignore[arg-type]
    )
    cancelled = await cancel_receipt(
        receipt.id,
        _user("U-CANCEL"),
        "Error de cobro",
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )

    assert cancelled.isDeleted is True
    assert cancelled.cancelledAt is not None
    assert cancelled.cancelledBy is not None
    assert cancelled.cancelledBy.id == "U-CANCEL"
    assert cancelled.cancellationReason == "Error de cobro"
    assert invoices_repo.invoices["I1"].amountPaid == 0
    assert invoices_repo.invoices["I1"].financialStatus == "pending"
    assert invoices_repo.invoices["I1"].paidAt is None
    assert len(cash_repo.created) == 1
    assert cash_repo.created[0].type == "out"
    assert cash_repo.created[0].amount == 6000
    assert "Anulación de recibo" in cash_repo.created[0].reason


@pytest.mark.asyncio
async def test_cancel_receipt_rejects_mixed_and_already_cancelled() -> None:
    mixed = _invoice("I1", total=1000, amount_paid=0)
    repository, datasource, _ = _repository([mixed])
    receipt = await repository.create_receipt(
        CreateReceipt(
            clientId="C1",
            appliedInvoices=[
                AppliedInvoice(
                    invoiceId="I1", docNumber="FAC-I1", amountApplied=1000
                )
            ],
            paymentMethod="cash",
            total=1000,
            isMixedPayment=True,
        ),
        _user(),
        session=FakeSession(),
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.cancel_receipt(
            receipt.id, _user(), "Motivo", session=FakeSession()
        )
    assert error.value.code == "RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY"

    datasource.documents[receipt.id]["isDeleted"] = False
    datasource.documents[receipt.id]["isMixedPayment"] = False
    datasource.documents[receipt.id]["cancelledAt"] = 123
    with pytest.raises(BusinessRuleException) as error:
        await repository.cancel_receipt(
            receipt.id, _user(), "Motivo", session=FakeSession()
        )
    assert error.value.code == "RECEIPT_ALREADY_CANCELLED"


@pytest.mark.asyncio
async def test_receipt_totals_and_group_by_payment_method() -> None:
    repository, datasource, _ = _repository()
    base = {
        "clientId": "C1",
        "clientInfo": ClientInfo(
            id="C1", fullName="Ana Pérez", phone="88888888"
        ).model_dump(),
        "appliedInvoices": [],
        "createdBy": {
            "id": "U1",
            "username": "user-U1",
            "fullName": "User U1",
        },
        "bankReference": "",
        "paymentDetail": None,
        "isMixedPayment": False,
        "searchPrefixes": [],
        "createdAt": 1,
        "updatedAt": None,
        "isDeleted": False,
    }
    documents = [
        {
            **base,
            "id": "R1",
            "docNumber": "REC-000001",
            "paymentMethod": "cash",
            "total": 1000,
            "createdAt": 10,
        },
        {
            **base,
            "id": "R2",
            "docNumber": "REC-000002",
            "paymentMethod": "cash",
            "total": 2000,
            "createdAt": 20,
        },
        {
            **base,
            "id": "R3",
            "docNumber": "REC-000003",
            "paymentMethod": "card",
            "total": 500,
            "createdAt": 30,
        },
        {
            **base,
            "id": "R4",
            "docNumber": "REC-000004",
            "paymentMethod": "cash",
            "total": 999,
            "createdAt": 40,
            "isDeleted": True,
        },
    ]
    datasource.documents = {document["id"]: document for document in documents}

    totals = await repository.get_totals(client_id="C1")
    assert totals.count == 3
    assert totals.total == 3500

    grouped = await repository.get_totals_by_payment_method(client_id="C1")
    assert [(item.paymentMethod, item.count, item.total) for item in grouped] == [
        ("card", 1, 500),
        ("cash", 2, 3000),
    ]


@pytest.mark.asyncio
async def test_create_mixed_receipt_does_not_reapply_payments() -> None:
    invoice = _invoice(
        "I1", total=1000, amount_paid=1000, financial_status="paid"
    )
    repository, datasource, invoices_repo = _repository([invoice])

    receipt = await repository.create_receipt(
        CreateReceipt(
            clientId="C1",
            appliedInvoices=[
                AppliedInvoice(
                    invoiceId="I1", docNumber="FAC-I1", amountApplied=1000
                )
            ],
            paymentMethod="cash",
            total=1000,
            isMixedPayment=True,
        ),
        _user(),
        session=FakeSession(),
        apply_payments=False,
    )

    assert receipt.isMixedPayment is True
    assert invoices_repo.invoices["I1"].amountPaid == 1000
    assert len(datasource.created) == 1


def test_receipt_in_db_requires_client_info() -> None:
    with pytest.raises(ValidationError):
        ReceiptInDb(
            id="R1",
            docNumber="REC-000001",
            clientId="C1",
            clientInfo=None,  # type: ignore[arg-type]
            appliedInvoices=[],
            paymentMethod="cash",
            total=1000,
            createdBy=UserInfo(id="U1", username="u", fullName="U"),
            createdAt=1,
        )
