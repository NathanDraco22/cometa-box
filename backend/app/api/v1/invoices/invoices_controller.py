from collections.abc import Awaitable, Callable

from appointment_business.core.exceptions import NotFoundException
from appointment_business.core.invoices import (
    cancel_invoice as cancel_invoice_use_case,
)
from appointment_business.core.invoices import (
    complete_invoice as complete_invoice_use_case,
)
from appointment_business.core.invoices import (
    create_invoice as create_invoice_use_case,
)
from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    InvoiceInDb,
    InvoicePaymentTypeTotal,
    InvoicesRepository,
    InvoiceTotals,
    ProductSalesSummary,
    ProductSalesTotal,
    UpdateInvoice,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse

from .invoices_schemas import CancelDocumentRequest

InvoiceUseCase = Callable[..., Awaitable[InvoiceInDb]]


class InvoicesController:
    def __init__(
        self,
        invoices_repo: InvoicesRepository,
        create_invoice_use_case: InvoiceUseCase = create_invoice_use_case,
        complete_invoice_use_case: InvoiceUseCase = complete_invoice_use_case,
        cancel_invoice_use_case: InvoiceUseCase = cancel_invoice_use_case,
    ) -> None:
        self.invoices_repo = invoices_repo
        self.create_invoice_use_case = create_invoice_use_case
        self.complete_invoice_use_case = complete_invoice_use_case
        self.cancel_invoice_use_case = cancel_invoice_use_case

    async def create_invoice(
        self, body: CreateInvoice, current_user: UserInDb
    ) -> InvoiceInDb:
        return await self.create_invoice_use_case(
            body, current_user, invoices_repo=self.invoices_repo
        )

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
    ) -> ListResponse[InvoiceInDb]:
        invoices = await self.invoices_repo.get_invoices(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(invoices), data=invoices)

    async def get_totals(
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
    ) -> InvoiceTotals:
        return await self.invoices_repo.get_totals(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )

    async def get_totals_by_payment_type(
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
    ) -> list[InvoicePaymentTypeTotal]:
        return await self.invoices_repo.get_totals_by_payment_type(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )

    async def get_product_sales(
        self, limit: int = 50, branch_id: str | None = None
    ) -> list[ProductSalesSummary]:
        return await self.invoices_repo.get_product_sales(
            limit=limit, branch_id=branch_id
        )

    async def get_invoices_by_product(
        self,
        product_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[InvoiceInDb]:
        invoices = await self.invoices_repo.get_invoices_by_product(
            product_id, branch_id=branch_id, limit=limit, offset=offset
        )
        return ListResponse(count=len(invoices), data=invoices)

    async def get_product_sales_total(
        self, product_id: str, branch_id: str | None = None
    ) -> ProductSalesTotal:
        return await self.invoices_repo.get_product_sales_total(
            product_id, branch_id=branch_id
        )

    async def get_invoice_by_id(self, invoice_id: str) -> InvoiceInDb:
        invoice = await self.invoices_repo.get_invoice_by_id(invoice_id)
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")
        return invoice

    async def get_invoice_by_doc_number(
        self, doc_number: str
    ) -> InvoiceInDb:
        invoice = await self.invoices_repo.get_invoice_by_doc_number(
            doc_number
        )
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")
        return invoice

    async def get_invoices_by_client(
        self,
        client_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[InvoiceInDb]:
        invoices = await self.invoices_repo.get_invoices_by_client(
            client_id, limit=limit, offset=offset
        )
        return ListResponse(count=len(invoices), data=invoices)

    async def get_pending_invoices_by_client(
        self,
        client_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[InvoiceInDb]:
        invoices = await self.invoices_repo.get_pending_invoices_by_client(
            client_id, branch_id=branch_id, limit=limit, offset=offset
        )
        return ListResponse(count=len(invoices), data=invoices)

    async def update_invoice_by_id(
        self, invoice_id: str, body: UpdateInvoice
    ) -> InvoiceInDb:
        invoice = await self.invoices_repo.update_invoice_by_id(
            invoice_id, body
        )
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")
        return invoice

    async def complete_invoice(
        self, invoice_id: str, current_user: UserInDb
    ) -> InvoiceInDb:
        return await self.complete_invoice_use_case(invoice_id, current_user)

    async def cancel_invoice(
        self,
        invoice_id: str,
        body: CancelDocumentRequest,
        current_user: UserInDb,
    ) -> InvoiceInDb:
        return await self.cancel_invoice_use_case(
            invoice_id, current_user, body.reason
        )


invoices_controller = InvoicesController(
    invoices_repo=InvoicesRepository.get_instance(),
)
