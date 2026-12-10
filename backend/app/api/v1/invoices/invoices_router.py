from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.common import PaymentType
from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    FinancialStatus,
    InvoiceInDb,
    InvoicePaymentTypeTotal,
    InvoiceStatus,
    InvoiceTotals,
    ProductSalesSummary,
    ProductSalesTotal,
    UpdateInvoice,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import get_current_user, require_branch
from responses.v1.list_response import ListResponse

from .invoices_controller import invoices_controller
from .invoices_schemas import CancelDocumentRequest

invoices_router = APIRouter(
    tags=["invoicesV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@invoices_router.post("")
async def create_invoice(
    body: CreateInvoice,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceInDb:
    return await invoices_controller.create_invoice(body, current_user)


@invoices_router.get("")
async def get_invoices(
    branchId: str | None = Query(default=None),
    status: InvoiceStatus | None = None,
    financialStatus: FinancialStatus | None = None,
    clientId: str | None = None,
    appointmentId: str | None = None,
    paymentType: PaymentType | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    byPaidAt: bool = False,
    excludeCancelled: bool = False,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[InvoiceInDb]:
    return await invoices_controller.get_invoices(
        branch_id=branchId,
        status=status,
        financial_status=financialStatus,
        client_id=clientId,
        appointment_id=appointmentId,
        payment_type=paymentType,
        start_date=startDate,
        end_date=endDate,
        by_paid_at=byPaidAt,
        exclude_cancelled=excludeCancelled,
        limit=limit,
        offset=offset,
    )


@invoices_router.get("/totals")
async def get_invoice_totals(
    branchId: str | None = Query(default=None),
    status: InvoiceStatus | None = None,
    financialStatus: FinancialStatus | None = None,
    clientId: str | None = None,
    appointmentId: str | None = None,
    paymentType: PaymentType | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    byPaidAt: bool = False,
    excludeCancelled: bool = False,
) -> InvoiceTotals:
    return await invoices_controller.get_totals(
        branch_id=branchId,
        status=status,
        financial_status=financialStatus,
        client_id=clientId,
        appointment_id=appointmentId,
        payment_type=paymentType,
        start_date=startDate,
        end_date=endDate,
        by_paid_at=byPaidAt,
        exclude_cancelled=excludeCancelled,
    )


@invoices_router.get("/totals/by-payment-type")
async def get_invoice_totals_by_payment_type(
    branchId: str | None = Query(default=None),
    status: InvoiceStatus | None = None,
    financialStatus: FinancialStatus | None = None,
    clientId: str | None = None,
    appointmentId: str | None = None,
    paymentType: PaymentType | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    byPaidAt: bool = False,
    excludeCancelled: bool = False,
) -> list[InvoicePaymentTypeTotal]:
    return await invoices_controller.get_totals_by_payment_type(
        branch_id=branchId,
        status=status,
        financial_status=financialStatus,
        client_id=clientId,
        appointment_id=appointmentId,
        payment_type=paymentType,
        start_date=startDate,
        end_date=endDate,
        by_paid_at=byPaidAt,
        exclude_cancelled=excludeCancelled,
    )


@invoices_router.get("/product-sales")
async def get_product_sales(
    branchId: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1),
) -> list[ProductSalesSummary]:
    return await invoices_controller.get_product_sales(
        limit=limit, branch_id=branchId
    )


@invoices_router.get("/by-product/{product_id}/totals")
async def get_product_sales_total(
    product_id: str,
    branchId: str | None = Query(default=None),
) -> ProductSalesTotal:
    return await invoices_controller.get_product_sales_total(
        product_id, branch_id=branchId
    )


@invoices_router.get("/by-product/{product_id}")
async def get_invoices_by_product(
    product_id: str,
    branchId: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[InvoiceInDb]:
    return await invoices_controller.get_invoices_by_product(
        product_id, branch_id=branchId, limit=limit, offset=offset
    )


@invoices_router.get("/doc/{doc_number}")
async def get_invoice_by_doc_number(doc_number: str) -> InvoiceInDb:
    return await invoices_controller.get_invoice_by_doc_number(doc_number)


@invoices_router.get("/client/{client_id}")
async def get_invoices_by_client(
    client_id: str,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[InvoiceInDb]:
    return await invoices_controller.get_invoices_by_client(
        client_id, limit=limit, offset=offset
    )


@invoices_router.get("/pending/{client_id}")
async def get_pending_invoices_by_client(
    client_id: str,
    branchId: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[InvoiceInDb]:
    return await invoices_controller.get_pending_invoices_by_client(
        client_id, branch_id=branchId, limit=limit, offset=offset
    )


@invoices_router.get("/{invoice_id}")
async def get_invoice_by_id(invoice_id: str) -> InvoiceInDb:
    return await invoices_controller.get_invoice_by_id(invoice_id)


@invoices_router.patch("/{invoice_id}")
async def update_invoice_by_id(
    invoice_id: str, body: UpdateInvoice
) -> InvoiceInDb:
    return await invoices_controller.update_invoice_by_id(invoice_id, body)


@invoices_router.post("/{invoice_id}/complete")
async def complete_invoice(
    invoice_id: str,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceInDb:
    return await invoices_controller.complete_invoice(
        invoice_id, current_user
    )


@invoices_router.post("/{invoice_id}/cancel")
async def cancel_invoice(
    invoice_id: str,
    body: CancelDocumentRequest,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> InvoiceInDb:
    return await invoices_controller.cancel_invoice(
        invoice_id, body, current_user
    )
