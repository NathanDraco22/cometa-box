from contextlib import asynccontextmanager
from copy import deepcopy
from typing import Any, Self

import pytest

from appointment_business.core.cancellations.approve_receipt_cancellation import (
    approve_receipt_cancellation_request,
)
from appointment_business.core.cancellations.cancel_receipt_cancellation import (
    cancel_receipt_cancellation_request,
)
from appointment_business.core.cancellations.create_receipt_cancellation import (
    create_receipt_cancellation_request,
)
from appointment_business.core.cancellations.reject_receipt_cancellation import (
    reject_receipt_cancellation_request,
)
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CreateCashMovement,
)
from appointment_business.repos.v1.common.models import ClientInfo, UserInfo
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.receipt_cancellation_requests import (
    CreateReceiptCancellationRequest,
    ReceiptCancellationRequestsRepository,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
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


def _user(
    user_id: str = "U1",
    *,
    role: str = "staff",
    access_level: int | None = None,
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=(
            access_level
            if access_level is not None
            else (100 if role == "admin" else 10)
        ),
        createdAt=1,
    )


def _settings(*, enabled: bool = True) -> AppSettingInDb:
    return AppSettingInDb(
        createdAt=1,
        useReceiptCancellations=enabled,
    )


def _invoice(
    invoice_id: str = "I1",
    *,
    total: int = 10000,
    amount_paid: int = 10000,
    financial_status: str = "paid",
    paid_at: int | None = 1_700_000_000_000,
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber=f"FAC-{invoice_id}",
        clientId="C1",
        clientInfo=ClientInfo(
            id="C1", fullName="Ana Pérez", phone="88888888"
        ),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        status="completed",
        financialStatus=financial_status,  # type: ignore[arg-type]
        total=total,
        amountPaid=amount_paid,
        paidAt=paid_at,
        createdAt=1,
    )


def _receipt(
    receipt_id: str = "R1",
    *,
    branch_id: str = "BRANCH_2",
    amount_applied: int = 6000,
    is_mixed_payment: bool = False,
    is_deleted: bool = False,
    cancelled_at: int | None = None,
) -> ReceiptInDb:
    return ReceiptInDb(
        id=receipt_id,
        docNumber="REC-000001",
        branchId=branch_id,
        clientId="C1",
        clientInfo=ClientInfo(
            id="C1", fullName="Ana Pérez", phone="88888888"
        ),
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="I1",
                docNumber="FAC-I1",
                amountApplied=amount_applied,
            )
        ],
        paymentMethod="cash",
        total=amount_applied,
        isMixedPayment=is_mixed_payment,
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        isDeleted=is_deleted,
        cancelledAt=cancelled_at,
        createdAt=1,
    )


class FakeCountersRepository:
    def __init__(self) -> None:
        self.seq = 0

    async def increment_counter(
        self, key: str, session: Any = None
    ) -> Any:
        from types import SimpleNamespace

        self.seq += 1
        return SimpleNamespace(value=self.seq)


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb | None = None) -> None:
        self.settings = settings or _settings()

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings


class FakeInvoicesRepository:
    def __init__(self, invoices: dict[str, InvoiceInDb]) -> None:
        self.invoices = {k: deepcopy(v) for k, v in invoices.items()}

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
        updated = invoice.model_copy(update=fields)
        self.invoices[invoice_id] = updated
        return updated


class FakeReceiptsDataSource:
    def __init__(self, receipts: dict[str, ReceiptInDb]) -> None:
        self.receipts = {
            k: v.model_dump() for k, v in receipts.items()
        }

    async def get_receipt_by_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        doc = self.receipts.get(receipt_id)
        if doc is None or doc.get("isDeleted"):
            return None
        return deepcopy(doc)

    async def cancel_receipt_by_id(
        self,
        receipt_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> dict[str, Any] | None:
        doc = self.receipts.get(receipt_id)
        if doc is None or doc.get("isDeleted"):
            return None
        doc["isDeleted"] = True
        doc["deletedAt"] = 2_000
        doc["cancelledAt"] = 2_000
        doc["cancelledBy"] = cancelled_by
        doc["cancellationReason"] = reason
        doc["cancellationRequestId"] = cancellation_request_id
        return deepcopy(doc)


class FakeRequestsDataSource:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    async def create_receipt_cancellation_request(
        self,
        receipt_cancellation_request: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any]:
        self.items[receipt_cancellation_request["id"]] = deepcopy(
            receipt_cancellation_request
        )
        return receipt_cancellation_request

    async def get_pending_by_receipt_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        for doc in self.items.values():
            if (
                doc.get("receiptId") == receipt_id
                and doc.get("status") == "pending"
                and not doc.get("isDeleted")
            ):
                return deepcopy(doc)
        return None

    async def get_receipt_cancellation_request_by_id(
        self, request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        doc = self.items.get(request_id)
        if doc is None or doc.get("isDeleted"):
            return None
        return deepcopy(doc)

    async def update_receipt_cancellation_request_by_id(
        self,
        request_id: str,
        updates: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        doc = self.items.get(request_id)
        if doc is None or doc.get("isDeleted"):
            return None
        doc.update(updates)
        return deepcopy(doc)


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


def _make_repos(
    *,
    enabled: bool = True,
    receipt: ReceiptInDb | None = None,
    invoice: InvoiceInDb | None = None,
) -> tuple[
    ReceiptsRepository,
    ReceiptCancellationRequestsRepository,
    FakeAppSettingsRepository,
    FakeInvoicesRepository,
    FakeReceiptsDataSource,
]:
    inv = invoice or _invoice()
    rec = receipt or _receipt()
    invoices_repo = FakeInvoicesRepository({inv.id: inv})
    receipts_ds = FakeReceiptsDataSource({rec.id: rec})
    counters_repo = FakeCountersRepository()
    receipts_repo = ReceiptsRepository(
        receipts_ds,  # type: ignore[arg-type]
        counters_repo=counters_repo,  # type: ignore[arg-type]
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
    )
    requests_repo = ReceiptCancellationRequestsRepository(
        FakeRequestsDataSource(),  # type: ignore[arg-type]
        counters_repo=counters_repo,  # type: ignore[arg-type]
    )
    settings_repo = FakeAppSettingsRepository(_settings(enabled=enabled))
    return (
        receipts_repo,
        requests_repo,
        settings_repo,
        invoices_repo,
        receipts_ds,
    )


def test_cancellation_request_policy_rules() -> None:
    assert CancellationRequestPolicy.can_create_receipt_request(
        enabled=True,
        is_deleted=False,
        is_mixed_payment=False,
        has_pending_request=False,
    ).allowed

    assert (
        CancellationRequestPolicy.can_create_receipt_request(
            enabled=False,
            is_deleted=False,
            is_mixed_payment=False,
            has_pending_request=False,
        ).code
        == "RECEIPT_CANCELLATIONS_DISABLED"
    )
    assert (
        CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=True,
            is_mixed_payment=False,
            has_pending_request=False,
        ).code
        == "RECEIPT_ALREADY_CANCELLED"
    )
    assert (
        CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=False,
            is_mixed_payment=True,
            has_pending_request=False,
        ).code
        == "RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY"
    )
    assert (
        CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=False,
            is_mixed_payment=False,
            has_pending_request=True,
        ).code
        == "CANCELLATION_REQUEST_ALREADY_PENDING"
    )


@pytest.mark.asyncio
async def test_create_receipt_cancellation_request_success() -> None:
    receipts_repo, requests_repo, settings_repo, _, _ = _make_repos()
    staff = _user("U1", role="staff")

    created = await create_receipt_cancellation_request(
        CreateReceiptCancellationRequest(
            receiptId="R1",
            reason="Error en método de pago",
        ),
        staff,
        receipts_repo=receipts_repo,
        requests_repo=requests_repo,
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
    )

    assert created.docNumber == "ANR-000001"
    assert created.branchId == "BRANCH_2"
    assert created.status == "pending"
    assert created.receiptId == "R1"
    assert created.requestedBy.id == "U1"


@pytest.mark.asyncio
async def test_create_receipt_cancellation_request_errors() -> None:
    receipts_repo, requests_repo, settings_repo, _, _ = _make_repos(
        enabled=False
    )
    staff = _user("U1", role="staff")

    with pytest.raises(NotFoundException) as missing_exc:
        await create_receipt_cancellation_request(
            CreateReceiptCancellationRequest(
                receiptId="MISSING",
                reason="No existe",
            ),
            staff,
            receipts_repo=receipts_repo,
            requests_repo=requests_repo,
            app_settings_repo=settings_repo,  # type: ignore[arg-type]
        )
    assert missing_exc.value.code == "RECEIPT_NOT_FOUND"

    with pytest.raises(BusinessRuleException) as disabled_exc:
        await create_receipt_cancellation_request(
            CreateReceiptCancellationRequest(
                receiptId="R1",
                reason="Módulo apagado",
            ),
            staff,
            receipts_repo=receipts_repo,
            requests_repo=requests_repo,
            app_settings_repo=settings_repo,  # type: ignore[arg-type]
        )
    assert disabled_exc.value.code == "RECEIPT_CANCELLATIONS_DISABLED"

    receipts_repo, requests_repo, settings_repo, _, _ = _make_repos(
        receipt=_receipt(is_mixed_payment=True)
    )
    with pytest.raises(BusinessRuleException) as mixed_exc:
        await create_receipt_cancellation_request(
            CreateReceiptCancellationRequest(
                receiptId="R1",
                reason="Pago mixto",
            ),
            staff,
            receipts_repo=receipts_repo,
            requests_repo=requests_repo,
            app_settings_repo=settings_repo,  # type: ignore[arg-type]
        )
    assert mixed_exc.value.code == "RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY"

    receipts_repo, requests_repo, settings_repo, _, _ = _make_repos()
    await create_receipt_cancellation_request(
        CreateReceiptCancellationRequest(
            receiptId="R1",
            reason="Primera solicitud",
        ),
        staff,
        receipts_repo=receipts_repo,
        requests_repo=requests_repo,
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
    )
    with pytest.raises(BusinessRuleException) as dup_exc:
        await create_receipt_cancellation_request(
            CreateReceiptCancellationRequest(
                receiptId="R1",
                reason="Segunda solicitud",
            ),
            staff,
            receipts_repo=receipts_repo,
            requests_repo=requests_repo,
            app_settings_repo=settings_repo,  # type: ignore[arg-type]
        )
    assert dup_exc.value.code == "CANCELLATION_REQUEST_ALREADY_PENDING"


@pytest.mark.asyncio
async def test_approve_receipt_cancellation_reverts_invoice_and_marks_receipt() -> None:
    (
        receipts_repo,
        requests_repo,
        settings_repo,
        invoices_repo,
        receipts_ds,
    ) = _make_repos(
        invoice=_invoice(
            total=10000,
            amount_paid=10000,
            financial_status="paid",
            paid_at=1_700_000_000_000,
        ),
        receipt=_receipt(amount_applied=6000),
    )
    staff = _user("U1", role="staff")
    admin = _user("A1", role="admin")
    cash_repo = FakeCashMovementsRepository()

    created = await create_receipt_cancellation_request(
        CreateReceiptCancellationRequest(
            receiptId="R1",
            reason="Cobro duplicado",
        ),
        staff,
        receipts_repo=receipts_repo,
        requests_repo=requests_repo,
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
    )

    with pytest.raises(BusinessRuleException) as forbidden_exc:
        await approve_receipt_cancellation_request(
            created.id,
            staff,
            "No autorizado",
            requests_repo=requests_repo,
            receipts_repo=receipts_repo,
            cash_movements_repo=cash_repo,  # type: ignore[arg-type]
            session_factory=fake_session_factory,
        )
    assert forbidden_exc.value.code == "CANCELLATION_REVIEW_FORBIDDEN"

    approved = await approve_receipt_cancellation_request(
        created.id,
        admin,
        "Aprobado por admin",
        requests_repo=requests_repo,
        receipts_repo=receipts_repo,
        cash_movements_repo=cash_repo,  # type: ignore[arg-type]
        session_factory=fake_session_factory,
    )

    assert approved.status == "approved"
    assert approved.reviewedBy is not None
    assert approved.reviewedBy.id == "A1"
    assert approved.reviewNotes == "Aprobado por admin"

    updated_invoice = invoices_repo.invoices["I1"]
    assert updated_invoice.amountPaid == 4000
    assert updated_invoice.financialStatus == "partiallyPaid"
    assert updated_invoice.paidAt is None

    cancelled_receipt = receipts_ds.receipts["R1"]
    assert cancelled_receipt["isDeleted"] is True
    assert cancelled_receipt["cancellationRequestId"] == created.id

    assert len(cash_repo.created) == 1
    assert cash_repo.created[0].type == "out"
    assert cash_repo.created[0].amount == 6000
    assert "Anulación de recibo" in cash_repo.created[0].reason


@pytest.mark.asyncio
async def test_reject_and_cancel_receipt_cancellation_request() -> None:
    receipts_repo, requests_repo, settings_repo, _, _ = _make_repos()
    staff = _user("U1", role="staff")
    other_staff = _user("U2", role="staff")
    admin = _user("A1", role="admin")

    req1 = await create_receipt_cancellation_request(
        CreateReceiptCancellationRequest(
            receiptId="R1",
            reason="Motivo 1",
        ),
        staff,
        receipts_repo=receipts_repo,
        requests_repo=requests_repo,
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
    )

    with pytest.raises(BusinessRuleException) as cancel_forbidden:
        await cancel_receipt_cancellation_request(
            req1.id,
            other_staff,
            requests_repo=requests_repo,
        )
    assert cancel_forbidden.value.code == "CANCELLATION_CANCEL_FORBIDDEN"

    cancelled = await cancel_receipt_cancellation_request(
        req1.id,
        staff,
        requests_repo=requests_repo,
    )
    assert cancelled.status == "cancelled"

    with pytest.raises(BusinessRuleException) as not_pending:
        await reject_receipt_cancellation_request(
            req1.id,
            admin,
            "Ya cancelada",
            requests_repo=requests_repo,
        )
    assert not_pending.value.code == "CANCELLATION_REQUEST_NOT_PENDING"

    req2 = await create_receipt_cancellation_request(
        CreateReceiptCancellationRequest(
            receiptId="R1",
            reason="Motivo 2",
        ),
        staff,
        receipts_repo=receipts_repo,
        requests_repo=requests_repo,
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
    )
    rejected = await reject_receipt_cancellation_request(
        req2.id,
        admin,
        "No procede anulación",
        requests_repo=requests_repo,
    )
    assert rejected.status == "rejected"
    assert rejected.reviewNotes == "No procede anulación"
