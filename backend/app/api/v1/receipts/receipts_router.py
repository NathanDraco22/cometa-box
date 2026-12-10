from fastapi import APIRouter, Depends, Query

from api.v1.invoices.invoices_schemas import CancelDocumentRequest
from appointment_business.repos.v1.common import PaymentMethod
from appointment_business.repos.v1.receipts import (
    CreateReceipt,
    ReceiptInDb,
    ReceiptPaymentMethodTotal,
    ReceiptTotals,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)
from responses.v1.list_response import ListResponse

from .receipts_controller import receipts_controller

receipts_router = APIRouter(
    tags=["receiptsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@receipts_router.post("")
async def create_receipt(
    body: CreateReceipt,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ReceiptInDb:
    return await receipts_controller.create_receipt(body, current_user)


@receipts_router.get("")
async def get_receipts(
    branchId: str | None = Query(default=None),
    clientId: str | None = None,
    paymentMethod: PaymentMethod | None = None,
    isMixedPayment: bool | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    excludeCancelled: bool = False,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[ReceiptInDb]:
    return await receipts_controller.get_receipts(
        branch_id=branchId,
        client_id=clientId,
        payment_method=paymentMethod,
        is_mixed_payment=isMixedPayment,
        start_date=startDate,
        end_date=endDate,
        exclude_cancelled=excludeCancelled,
        limit=limit,
        offset=offset,
    )


@receipts_router.get("/invoice/{invoice_id}")
async def get_receipts_by_invoice(
    invoice_id: str,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[ReceiptInDb]:
    return await receipts_controller.get_receipts_by_invoice(
        invoice_id, limit=limit, offset=offset
    )


@receipts_router.get("/totals")
async def get_receipt_totals(
    branchId: str | None = Query(default=None),
    clientId: str | None = None,
    paymentMethod: PaymentMethod | None = None,
    isMixedPayment: bool | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    excludeCancelled: bool = False,
) -> ReceiptTotals:
    return await receipts_controller.get_totals(
        branch_id=branchId,
        client_id=clientId,
        payment_method=paymentMethod,
        is_mixed_payment=isMixedPayment,
        start_date=startDate,
        end_date=endDate,
        exclude_cancelled=excludeCancelled,
    )


@receipts_router.get("/totals/by-payment-method")
async def get_receipt_totals_by_payment_method(
    branchId: str | None = Query(default=None),
    clientId: str | None = None,
    paymentMethod: PaymentMethod | None = None,
    isMixedPayment: bool | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    excludeCancelled: bool = False,
) -> list[ReceiptPaymentMethodTotal]:
    return await receipts_controller.get_totals_by_payment_method(
        branch_id=branchId,
        client_id=clientId,
        payment_method=paymentMethod,
        is_mixed_payment=isMixedPayment,
        start_date=startDate,
        end_date=endDate,
        exclude_cancelled=excludeCancelled,
    )


@receipts_router.get("/doc/{doc_number}")
async def get_receipt_by_doc_number(doc_number: str) -> ReceiptInDb:
    return await receipts_controller.get_receipt_by_doc_number(doc_number)


@receipts_router.get("/{receipt_id}")
async def get_receipt_by_id(receipt_id: str) -> ReceiptInDb:
    return await receipts_controller.get_receipt_by_id(receipt_id)


@receipts_router.post(
    "/{receipt_id}/cancel", dependencies=[Depends(require_admin_user)]
)
async def cancel_receipt(
    receipt_id: str,
    body: CancelDocumentRequest,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> ReceiptInDb:
    return await receipts_controller.cancel_receipt(
        receipt_id, body, current_user
    )
