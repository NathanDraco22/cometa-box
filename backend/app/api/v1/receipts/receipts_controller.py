from collections.abc import Awaitable, Callable

from api.v1.invoices.invoices_schemas import CancelDocumentRequest
from appointment_business.core.exceptions import NotFoundException
from appointment_business.core.receipts import (
    cancel_receipt as cancel_receipt_use_case,
)
from appointment_business.core.receipts import (
    create_receipt as create_receipt_use_case,
)
from appointment_business.repos.v1.receipts import (
    CreateReceipt,
    ReceiptInDb,
    ReceiptPaymentMethodTotal,
    ReceiptsRepository,
    ReceiptTotals,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse

ReceiptUseCase = Callable[..., Awaitable[ReceiptInDb]]


class ReceiptsController:
    def __init__(
        self,
        receipts_repo: ReceiptsRepository,
        create_receipt_use_case: ReceiptUseCase = create_receipt_use_case,
        cancel_receipt_use_case: ReceiptUseCase = cancel_receipt_use_case,
    ) -> None:
        self.receipts_repo = receipts_repo
        self.create_receipt_use_case = create_receipt_use_case
        self.cancel_receipt_use_case = cancel_receipt_use_case

    async def create_receipt(
        self, body: CreateReceipt, current_user: UserInDb
    ) -> ReceiptInDb:
        return await self.create_receipt_use_case(
            body, current_user, receipts_repo=self.receipts_repo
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
    ) -> ListResponse[ReceiptInDb]:
        receipts = await self.receipts_repo.get_receipts(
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
        return ListResponse(count=len(receipts), data=receipts)

    async def get_receipts_by_invoice(
        self,
        invoice_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[ReceiptInDb]:
        receipts = await self.receipts_repo.get_receipts_by_invoice(
            invoice_id
        )
        page = receipts[offset : offset + limit if limit is not None else None]
        return ListResponse(count=len(page), data=page)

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
        return await self.receipts_repo.get_totals(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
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
    ) -> list[ReceiptPaymentMethodTotal]:
        return await self.receipts_repo.get_totals_by_payment_method(
            branch_id=branch_id,
            client_id=client_id,
            payment_method=payment_method,
            is_mixed_payment=is_mixed_payment,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
        )

    async def get_receipt_by_doc_number(
        self, doc_number: str
    ) -> ReceiptInDb:
        receipt = await self.receipts_repo.get_receipt_by_doc_number(
            doc_number
        )
        if receipt is None:
            raise NotFoundException("RECEIPT_NOT_FOUND")
        return receipt

    async def get_receipt_by_id(self, receipt_id: str) -> ReceiptInDb:
        receipt = await self.receipts_repo.get_receipt_by_id(receipt_id)
        if receipt is None:
            raise NotFoundException("RECEIPT_NOT_FOUND")
        return receipt

    async def cancel_receipt(
        self,
        receipt_id: str,
        body: CancelDocumentRequest,
        current_user: UserInDb,
    ) -> ReceiptInDb:
        return await self.cancel_receipt_use_case(
            receipt_id, current_user, body.reason or ""
        )


receipts_controller = ReceiptsController(
    receipts_repo=ReceiptsRepository.get_instance(),
)
