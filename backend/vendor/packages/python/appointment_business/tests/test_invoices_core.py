from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.invoices import (
    InvoicePaymentPolicy,
    InvoicePolicy,
    InvoiceTotalsPolicy,
    MixedPaymentPolicy,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.appointments.models.appointment_model import (
    CreateAppointment,
    UpdateAppointment,
)
from appointment_business.repos.v1.clients.models.client_model import (
    ClientInDb,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    MixedPaymentPart,
    PaymentDetail,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    InvoicesRepository,
    UpdateInvoice,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    CreateReceipt,
    ReceiptsRepository,
)
from appointment_business.repos.v1.users.models.user_model import UserInDb


def _product(
    product_type: str = "item", has_iva: bool = False
) -> ProductItem:
    return ProductItem(
        id="P1",
        name="Crema Facial",
        code="CR-1",
        productType=product_type,
        hasIva=has_iva,
    )


def _item(
    quantity: int = 1,
    price: int = 1000,
    cost: int = 200,
    *,
    has_iva: bool = False,
    product_type: str = "item",
    discount_type: str | None = None,
    discount_value: int = 0,
) -> SaleItem:
    return SaleItem(
        product=_product(product_type, has_iva),
        quantity=quantity,
        price=price,
        cost=cost,
        discountType=discount_type,
        discountValue=discount_value,
    )


def _part(method: str, amount: int) -> MixedPaymentPart:
    return MixedPaymentPart(method=method, amount=amount)  # type: ignore[arg-type]


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {"generalChatId": "", "createdAt": 1}
    values.update(overrides)
    return AppSettingInDb(**values)


def _client() -> ClientInDb:
    return ClientInDb(
        id="C1",
        fullName="Ana Pérez",
        phone="88888888",
        email="ana@example.com",
        createdAt=1,
    )


def _user() -> UserInDb:
    return UserInDb(
        id="U1",
        username="admin",
        fullName="Admin Uno",
        password="secret",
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


class FakeInvoicesDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.created: list[dict[str, Any]] = []
        self.updates: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.by_client_calls: list[dict[str, Any]] = []
        self.pending_calls: list[dict[str, Any]] = []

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
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def get_invoice_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        for document in self.documents.values():
            if document.get("docNumber") == doc_number:
                return deepcopy(document)
        return None

    async def get_invoices(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        self.list_calls.append(
            {
                "status": status,
                "financial_status": financial_status,
                "client_id": client_id,
                "appointment_id": appointment_id,
                "payment_type": payment_type,
                "start_date": start_date,
                "end_date": end_date,
                "by_paid_at": by_paid_at,
                "exclude_cancelled": exclude_cancelled,
                "limit": limit,
                "offset": offset,
            }
        )
        return [
            deepcopy(document)
            for document in self.documents.values()
            if not document.get("isDeleted")
        ]

    async def get_invoices_by_client(
        self,
        client_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        self.by_client_calls.append(
            {"client_id": client_id, "limit": limit, "offset": offset}
        )
        return [
            deepcopy(document)
            for document in self.documents.values()
            if document.get("clientId") == client_id
            and not document.get("isDeleted")
        ]

    async def get_pending_invoices_by_client(
        self,
        client_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        self.pending_calls.append(
            {"client_id": client_id, "limit": limit, "offset": offset}
        )
        return [
            deepcopy(document)
            for document in self.documents.values()
            if document.get("clientId") == client_id
            and document.get("status") == "completed"
            and document.get("financialStatus")
            in {"pending", "partiallyPaid"}
            and not document.get("isDeleted")
        ]

    async def update_invoice_by_id(
        self,
        invoice_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(invoice_id)
        if document is None or document.get("isDeleted"):
            return None
        self.updates.append(deepcopy(data))
        document.update(deepcopy(data))
        return deepcopy(document)


class FakeReceiptsDataSource:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.by_invoice_calls: list[str] = []
        self.cancel_calls: list[dict[str, Any]] = []

    async def create_receipt(
        self, receipt: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(receipt))
        return receipt

    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        self.by_invoice_calls.append(invoice_id)
        return []

    async def cancel_mixed_receipts_for_invoice(
        self,
        invoice_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> int:
        self.cancel_calls.append(
            {
                "invoice_id": invoice_id,
                "cancelled_by": cancelled_by,
                "reason": reason,
            }
        )
        return 1


def _invoice_repository(
    datasource: FakeInvoicesDataSource | None = None,
    *,
    settings: AppSettingInDb | None = None,
    client: ClientInDb | None = None,
) -> tuple[InvoicesRepository, FakeInvoicesDataSource, FakeCountersRepository]:
    ds = datasource or FakeInvoicesDataSource()
    counters = FakeCountersRepository()
    repository = InvoicesRepository(
        ds,  # type: ignore[arg-type]
        FakeClientsRepository(client),  # type: ignore[arg-type]
        counters,  # type: ignore[arg-type]
        FakeAppSettingsRepository(settings),  # type: ignore[arg-type]
    )
    return repository, ds, counters


def _invoice_document(
    invoice_id: str = "I1", status: str = "draft", **overrides: Any
) -> dict[str, Any]:
    document = {
        "id": invoice_id,
        "docNumber": "FAC-000001",
        "clientId": "C1",
        "clientInfo": ClientInfo(
            id="C1", fullName="Ana Pérez", phone="88888888"
        ).model_dump(),
        "createdBy": UserInfo(
            id="U1", username="admin", fullName="Admin Uno"
        ).model_dump(),
        "appointmentId": None,
        "saleItems": [],
        "description": "",
        "status": status,
        "financialStatus": "pending",
        "paymentType": "cash",
        "bankReference": "",
        "paymentDetail": None,
        "mixedPayments": [],
        "discountType": None,
        "discountValue": 0,
        "itemDiscounts": 0,
        "invoiceDiscount": 0,
        "subTotal": 0,
        "totalIva": 0,
        "totalCost": 0,
        "total": 10000,
        "amountPaid": 0,
        "paidAt": None,
        "completedAt": None,
        "cancelledAt": None,
        "cancellationReason": None,
        "completedBy": None,
        "cancelledBy": None,
        "searchPrefixes": [],
        "createdAt": 1,
        "updatedAt": None,
        "isDeleted": False,
    }
    document.update(overrides)
    return document


def test_common_models_serialization_and_defaults() -> None:
    product = ProductItem(id="P1", name="Crema")
    assert product.productType == "item"
    assert product.hasIva is False
    assert product.unitName == "unidad"
    assert product.tags == []

    item = SaleItem(product=product, quantity=2, cost=100, price=1000)
    assert item.subTotal == 0
    assert item.total == 0
    assert item.iva == 0
    assert item.totalDiscount == 0
    assert item.invoiceItemIndex is None

    with pytest.raises(ValidationError):
        SaleItem(product=product, quantity=0, cost=100, price=1000)

    detail = PaymentDetail(
        paidCurrency="NIO", tenderedAmount=5000, exchangeRate=36.5
    )
    assert detail.changeAmount == 0

    part = MixedPaymentPart(method="cash", amount=1000)
    assert part.bankReference == ""
    assert part.paymentDetail is None

    client = ClientInfo(id="C1", fullName="Ana", phone="888")
    assert client.email is None
    user = UserInfo(id="U1", username="admin", fullName="Admin")
    assert user.username == "admin"


def test_invoice_model_properties_and_create_status_rules() -> None:
    invoice = CreateInvoice(clientId="C1", status="completed")
    assert invoice.status == "completed"
    assert invoice.financialStatus == "pending"
    assert invoice.total == 0

    with pytest.raises(ValidationError):
        CreateInvoice(clientId="C1", status="cancelled")  # type: ignore[arg-type]

    from appointment_business.repos.v1.invoices import InvoiceInDb

    document = InvoiceInDb.model_validate(
        _invoice_document(
            status="completed",
            itemDiscounts=500,
            invoiceDiscount=250,
            total=10000,
            amountPaid=4000,
        )
    )
    assert document.totalDiscount == 750
    assert document.totalRemaining == 6000


def test_invoice_totals_policy_line_calculations() -> None:
    plain = InvoiceTotalsPolicy.normalize_sale_items([_item(3, 1000)], 15)
    assert plain[0].subTotal == 3000
    assert plain[0].totalDiscount == 0
    assert plain[0].iva == 0
    assert plain[0].total == 3000

    percentage = InvoiceTotalsPolicy.normalize_sale_items(
        [_item(1, 10000, has_iva=True, discount_type="percentage",
               discount_value=10)],
        15,
    )[0]
    assert percentage.subTotal == 10000
    assert percentage.totalDiscount == 1000
    assert percentage.iva == 1350
    assert percentage.total == 10350

    amount = InvoiceTotalsPolicy.normalize_sale_items(
        [_item(1, 10000, discount_type="amount", discount_value=1500)],
        15,
    )[0]
    assert amount.totalDiscount == 1500
    assert amount.total == 8500

    rounding = InvoiceTotalsPolicy.normalize_sale_items(
        [_item(1, 999, has_iva=True, discount_type="percentage",
               discount_value=10)],
        15,
    )[0]
    assert rounding.totalDiscount == 100
    assert rounding.iva == 135
    assert rounding.total == 1034


def test_invoice_totals_policy_global_discounts() -> None:
    items = InvoiceTotalsPolicy.normalize_sale_items(
        [_item(1, 10000), _item(2, 5000)], 15
    )
    percentage = InvoiceTotalsPolicy.calculate_invoice_totals(
        items, "percentage", 10
    )
    assert percentage.sub_total == 20000
    assert percentage.item_discounts == 0
    assert percentage.invoice_discount == 2000
    assert percentage.total_iva == 0
    assert percentage.total_cost == 600
    assert percentage.total == 18000

    amount = InvoiceTotalsPolicy.calculate_invoice_totals(
        items, "amount", 5000
    )
    assert amount.invoice_discount == 5000
    assert amount.total == 15000

    over_amount = InvoiceTotalsPolicy.calculate_invoice_totals(
        items, "amount", 999999
    )
    assert over_amount.invoice_discount == 20000
    assert over_amount.total == 0


def test_invoice_policy_transitions() -> None:
    draft = InvoicePolicy("draft", "pending", 10000, 0, 1)
    assert draft.can_edit().allowed is True
    assert draft.can_complete().allowed is True
    assert draft.can_cancel().allowed is True

    empty = InvoicePolicy("draft", "pending", 0, 0, 0)
    empty_decision = empty.can_complete()
    assert empty_decision.allowed is False
    assert empty_decision.code == "INVOICE_EMPTY_ITEMS"

    completed = InvoicePolicy("completed", "pending", 10000, 0, 1)
    edit_decision = completed.can_edit()
    assert edit_decision.allowed is False
    assert edit_decision.code == "INVOICE_NOT_DRAFT"
    complete_decision = completed.can_complete()
    assert complete_decision.allowed is False
    assert complete_decision.code == "INVOICE_NOT_DRAFT"

    cancelled = InvoicePolicy("cancelled", "pending", 10000, 0, 1)
    cancel_decision = cancelled.can_cancel()
    assert cancel_decision.allowed is False
    assert cancel_decision.code == "INVOICE_ALREADY_CANCELLED"


def test_invoice_policy_payment_rules_and_financial_status() -> None:
    partial = InvoicePolicy("completed", "partiallyPaid", 10000, 2000, 1)
    assert partial.can_receive_payment(1000).allowed is True
    assert partial.can_receive_payment(8000).allowed is True

    exceeds = partial.can_receive_payment(8001)
    assert exceeds.allowed is False
    assert exceeds.code == "PAYMENT_EXCEEDS_REMAINING"

    assert partial.can_receive_payment(0).allowed is False

    paid = InvoicePolicy("completed", "paid", 10000, 10000, 1)
    paid_decision = paid.can_receive_payment(1)
    assert paid_decision.allowed is False
    assert paid_decision.code == "INVOICE_ALREADY_PAID"

    draft = InvoicePolicy("draft", "pending", 10000, 0, 1)
    not_completed = draft.can_receive_payment(100)
    assert not_completed.allowed is False
    assert not_completed.code == "INVOICE_NOT_COMPLETED"

    assert InvoicePolicy.compute_financial_status(0, 0) == "paid"
    assert InvoicePolicy.compute_financial_status(10000, 0) == "pending"
    assert (
        InvoicePolicy.compute_financial_status(10000, 5000)
        == "partiallyPaid"
    )
    assert InvoicePolicy.compute_financial_status(10000, 10000) == "paid"

    assert InvoicePolicy.should_affect_stock(_item(product_type="item"))
    assert not InvoicePolicy.should_affect_stock(_item(product_type="service"))


def test_mixed_payment_policy_rules() -> None:
    non_mixed = MixedPaymentPolicy.evaluate(
        "cash", 10000, [_part("cash", 10000)]
    )
    assert non_mixed.allowed is False
    assert non_mixed.code == "MIXED_PAYMENT_INVALID"

    assert MixedPaymentPolicy.evaluate("cash", 10000, []).allowed is True

    single = MixedPaymentPolicy.evaluate("mixed", 10000, [_part("cash", 10000)])
    assert single.allowed is False
    assert single.code == "MIXED_PAYMENT_INVALID"

    duplicated = MixedPaymentPolicy.evaluate(
        "mixed", 10000, [_part("cash", 5000), _part("cash", 6000)]
    )
    assert duplicated.allowed is False
    assert duplicated.code == "MIXED_PAYMENT_INVALID"

    insufficient = MixedPaymentPolicy.evaluate(
        "mixed", 10000, [_part("cash", 3000), _part("card", 3000)]
    )
    assert insufficient.allowed is False
    assert insufficient.code == "MIXED_PAYMENT_INVALID"

    excess_without_cash = MixedPaymentPolicy.evaluate(
        "mixed", 10000, [_part("card", 6000), _part("transfer", 6000)]
    )
    assert excess_without_cash.allowed is False
    assert excess_without_cash.code == "MIXED_PAYMENT_INVALID"

    excess_covers_cash = MixedPaymentPolicy.evaluate(
        "mixed", 10000, [_part("cash", 2000), _part("card", 10000)]
    )
    assert excess_covers_cash.allowed is False

    valid = MixedPaymentPolicy.evaluate(
        "mixed", 10000, [_part("cash", 7000), _part("card", 5000)]
    )
    assert valid.allowed is True
    assert valid.change_amount == 2000
    assert valid.applied_amounts == [5000, 5000]

    exact = MixedPaymentPolicy.evaluate(
        "mixed", 10000, [_part("cash", 6000), _part("card", 4000)]
    )
    assert exact.allowed is True
    assert exact.change_amount == 0
    assert exact.applied_amounts == [6000, 4000]


def test_invoice_payment_policy_validation() -> None:
    disabled = _settings(enableBillingModule=False)
    denied = InvoicePaymentPolicy.validate("cash", "", None, disabled, 1000)
    assert denied.allowed is False
    assert denied.code == "BILLING_MODULE_DISABLED"

    settings = _settings(currency="NIO", secondaryCurrency="USD")
    no_reference = InvoicePaymentPolicy.validate(
        "card", "  ", None, settings, 1000
    )
    assert no_reference.allowed is False
    assert no_reference.code == "INVOICE_PAYMENT_INVALID"

    with_reference = InvoicePaymentPolicy.validate(
        "card", "REF-1", None, settings, 1000
    )
    assert with_reference.allowed is True

    cash = InvoicePaymentPolicy.validate(
        "cash",
        "",
        PaymentDetail(
            paidCurrency="NIO",
            tenderedAmount=5000,
            exchangeRate=36.5,
            changeAmount=4000,
        ),
        settings,
        1000,
    )
    assert cash.allowed is True

    wrong_change = InvoicePaymentPolicy.validate(
        "cash",
        "",
        PaymentDetail(
            paidCurrency="NIO",
            tenderedAmount=5000,
            exchangeRate=36.5,
            changeAmount=1000,
        ),
        settings,
        1000,
    )
    assert wrong_change.allowed is False
    assert wrong_change.code == "INVOICE_PAYMENT_INVALID"

    not_secondary_allowed = InvoicePaymentPolicy.validate(
        "cash",
        "",
        PaymentDetail(
            paidCurrency="USD",
            tenderedAmount=1000,
            exchangeRate=36.5,
            changeAmount=0,
        ),
        settings,
        30000,
    )
    assert not_secondary_allowed.allowed is False

    secondary_settings = _settings(
        currency="NIO",
        secondaryCurrency="USD",
        exchangeRate=36.5,
        allowSecondaryCurrencyPayment=True,
    )
    secondary = InvoicePaymentPolicy.validate(
        "cash",
        "",
        PaymentDetail(
            paidCurrency="USD",
            tenderedAmount=1000,
            exchangeRate=36.5,
            changeAmount=6500,
        ),
        secondary_settings,
        30000,
    )
    assert secondary.allowed is True

    wrong_currency = InvoicePaymentPolicy.validate(
        "cash",
        "",
        PaymentDetail(
            paidCurrency="EUR",
            tenderedAmount=1000,
            exchangeRate=1.0,
            changeAmount=0,
        ),
        secondary_settings,
        1000,
    )
    assert wrong_currency.allowed is False


@pytest.mark.asyncio
async def test_create_invoice_builds_document_and_prefixes() -> None:
    settings = _settings(taxRate=15)
    repository, datasource, counters = _invoice_repository(settings=settings)

    invoice = await repository.create_invoice(
        CreateInvoice(
            clientId="C1",
            saleItems=[_item(2, 10000)],
            discountType="percentage",
            discountValue=10,
        ),
        _user(),
    )

    assert invoice.docNumber == "FAC-000001"
    assert invoice.status == "draft"
    assert invoice.financialStatus == "pending"
    assert invoice.amountPaid == 0
    assert invoice.clientInfo.fullName == "Ana Pérez"
    assert invoice.createdBy.username == "admin"
    assert invoice.subTotal == 20000
    assert invoice.invoiceDiscount == 2000
    assert invoice.total == 18000
    assert invoice.totalCost == 400
    assert "fac-000001" in invoice.searchPrefixes
    assert "ana" in invoice.searchPrefixes
    assert "888" in invoice.searchPrefixes
    assert counters.keys == ["invoice"]
    assert datasource.created[0]["status"] == "draft"

    loaded = await repository.get_invoice_by_id(invoice.id)
    assert loaded is not None
    assert loaded.docNumber == "FAC-000001"

    by_doc = await repository.get_invoice_by_doc_number("FAC-000001")
    assert by_doc is not None
    assert by_doc.id == invoice.id


@pytest.mark.asyncio
async def test_create_invoice_unknown_client_raises() -> None:
    repository, datasource, _ = _invoice_repository()

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_invoice(
            CreateInvoice(clientId="MISSING"), _user()
        )

    assert error.value.code == "CLIENT_NOT_FOUND"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_update_draft_recomputes_totals() -> None:
    document = _invoice_document(
        saleItems=[_item(1, 10000).model_dump()],
        subTotal=10000,
        total=10000,
        totalCost=200,
    )
    repository, datasource, _ = _invoice_repository(
        FakeInvoicesDataSource([document])
    )

    updated = await repository.update_invoice_by_id(
        "I1",
        UpdateInvoice(
            saleItems=[_item(2, 5000, has_iva=True)],
            discountType="amount",
            discountValue=1000,
        ),
    )

    assert updated is not None
    assert updated.subTotal == 10000
    assert updated.saleItems[0].iva == 1500
    assert updated.saleItems[0].total == 11500
    assert updated.invoiceDiscount == 1000
    assert updated.total == 10500
    assert updated.updatedAt is not None
    assert datasource.updates[0]["saleItems"][0]["iva"] == 1500


@pytest.mark.asyncio
async def test_update_non_draft_is_denied() -> None:
    repository, datasource, _ = _invoice_repository(
        FakeInvoicesDataSource([_invoice_document(status="completed")])
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.update_invoice_by_id(
            "I1", UpdateInvoice(description="Cambio")
        )

    assert error.value.code == "INVOICE_NOT_DRAFT"
    assert datasource.updates == []


@pytest.mark.asyncio
async def test_list_and_pending_filters_are_forwarded() -> None:
    repository, datasource, _ = _invoice_repository(
        FakeInvoicesDataSource([_invoice_document()])
    )

    await repository.get_invoices(
        status="completed",
        financial_status="pending",
        client_id="C1",
        appointment_id="A1",
        payment_type="cash",
        start_date=10,
        end_date=20,
        by_paid_at=True,
        exclude_cancelled=True,
        limit=5,
        offset=2,
    )
    await repository.get_invoices_by_client("C1", limit=3, offset=1)
    await repository.get_pending_invoices_by_client("C1", limit=4, offset=0)

    assert datasource.list_calls == [
        {
            "status": "completed",
            "financial_status": "pending",
            "client_id": "C1",
            "appointment_id": "A1",
            "payment_type": "cash",
            "start_date": 10,
            "end_date": 20,
            "by_paid_at": True,
            "exclude_cancelled": True,
            "limit": 5,
            "offset": 2,
        }
    ]
    assert datasource.by_client_calls == [
        {"client_id": "C1", "limit": 3, "offset": 1}
    ]
    assert datasource.pending_calls == [
        {"client_id": "C1", "limit": 4, "offset": 0}
    ]


@pytest.mark.asyncio
async def test_update_invoice_fields_for_pipelines() -> None:
    repository, datasource, _ = _invoice_repository(
        FakeInvoicesDataSource([_invoice_document()])
    )

    updated = await repository.update_invoice_fields(
        "I1", {"status": "completed", "total": 12000}
    )

    assert updated is not None
    assert updated.status == "completed"
    assert datasource.updates[-1] == {"status": "completed", "total": 12000}


@pytest.mark.asyncio
async def test_create_receipt_builds_doc_number_and_prefixes() -> None:
    datasource = FakeReceiptsDataSource()
    counters = FakeCountersRepository()
    invoices_repo = InvoicesRepository(
        FakeInvoicesDataSource(
            [_invoice_document(status="completed", paymentType="credit")]
        ),  # type: ignore[arg-type]
        FakeClientsRepository(),  # type: ignore[arg-type]
        FakeCountersRepository(),  # type: ignore[arg-type]
        FakeAppSettingsRepository(),  # type: ignore[arg-type]
    )
    repository = ReceiptsRepository(
        datasource,  # type: ignore[arg-type]
        counters,  # type: ignore[arg-type]
        FakeClientsRepository(),  # type: ignore[arg-type]
        invoices_repo,  # type: ignore[arg-type]
        FakeAppSettingsRepository(),  # type: ignore[arg-type]
    )

    receipt = await repository.create_receipt(
        CreateReceipt(
            clientId="C1",
            clientInfo=ClientInfo(
                id="C1", fullName="Ana Pérez", phone="88888888"
            ),
            appliedInvoices=[
                AppliedInvoice(
                    invoiceId="I1", docNumber="FAC-000001", amountApplied=5000
                )
            ],
            paymentMethod="cash",
            total=5000,
        ),
        _user(),
    )

    assert receipt.docNumber == "REC-000001"
    assert receipt.createdBy.username == "admin"
    assert "rec-000001" in receipt.searchPrefixes
    assert "ana" in receipt.searchPrefixes
    assert "888" in receipt.searchPrefixes
    assert counters.keys == ["receipt"]
    assert datasource.created[0]["docNumber"] == "REC-000001"


@pytest.mark.asyncio
async def test_cancel_mixed_receipts_for_invoice() -> None:
    class MissingInvoicesRepository:
        async def get_invoice_by_id(
            self, invoice_id: str, session: Any = None
        ) -> None:
            return None

    datasource = FakeReceiptsDataSource()
    counters = FakeCountersRepository()
    repository = ReceiptsRepository(
        datasource,  # type: ignore[arg-type]
        counters,  # type: ignore[arg-type]
        invoices_repo=MissingInvoicesRepository(),  # type: ignore[arg-type]
    )

    count = await repository.cancel_mixed_receipts_for_invoice(
        "I1", _user(), "Cancelación de factura"
    )

    assert count == 1
    assert datasource.cancel_calls == [
        {
            "invoice_id": "I1",
            "cancelled_by": {
                "id": "U1",
                "username": "admin",
                "fullName": "Admin Uno",
            },
            "reason": "Cancelación de factura",
        }
    ]


def test_appointment_accepts_invoice_id() -> None:
    created = CreateAppointment(
        reason="Consulta",
        clientId="C1",
        clientName="Ana",
        clientPhone="888",
        assignedUserId="U1",
        assignedUserName="Admin",
        createdByUserId="U1",
        startAt=10,
        endAt=20,
        invoiceId="I1",
    )
    assert created.invoiceId == "I1"

    update = UpdateAppointment(invoiceId="I2")
    assert update.invoiceId == "I2"

    assert CreateAppointment(
        reason="Consulta",
        clientId="C1",
        clientName="Ana",
        clientPhone="888",
        assignedUserId="U1",
        assignedUserName="Admin",
        createdByUserId="U1",
        startAt=10,
        endAt=20,
    ).invoiceId is None
