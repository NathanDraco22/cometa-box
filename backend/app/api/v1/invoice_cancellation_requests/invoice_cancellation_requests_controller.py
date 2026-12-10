from collections.abc import Awaitable, Callable

from pydantic import BaseModel

from appointment_business.core.cancellations.approve_invoice_cancellation import (
    approve_invoice_cancellation as approve_invoice_cancellation_use_case,
)
from appointment_business.core.cancellations.cancel_invoice_cancellation import (
    cancel_invoice_cancellation as cancel_invoice_cancellation_use_case,
)
from appointment_business.core.cancellations.create_invoice_cancellation import (
    create_invoice_cancellation as create_invoice_cancellation_use_case,
)
from appointment_business.core.cancellations.reject_invoice_cancellation import (
    reject_invoice_cancellation as reject_invoice_cancellation_use_case,
)
from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.invoice_cancellation_requests import (
    ApproveCancellationRequestBody,
    CreateInvoiceCancellationRequest,
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse

CancellationUseCase = Callable[..., Awaitable[InvoiceCancellationRequestInDb]]


class PendingCountResponse(BaseModel):
    count: int


class InvoiceCancellationRequestsController:
    def __init__(
        self,
        requests_repo: InvoiceCancellationRequestsRepository,
        create_use_case: CancellationUseCase = create_invoice_cancellation_use_case,
        approve_use_case: CancellationUseCase = (
            approve_invoice_cancellation_use_case
        ),
        reject_use_case: CancellationUseCase = reject_invoice_cancellation_use_case,
        cancel_use_case: CancellationUseCase = cancel_invoice_cancellation_use_case,
    ) -> None:
        self.requests_repo = requests_repo
        self.create_use_case = create_use_case
        self.approve_use_case = approve_use_case
        self.reject_use_case = reject_use_case
        self.cancel_use_case = cancel_use_case

    async def create_invoice_cancellation_request(
        self,
        body: CreateInvoiceCancellationRequest,
        current_user: UserInDb,
    ) -> InvoiceCancellationRequestInDb:
        return await self.create_use_case(
            body, current_user, requests_repo=self.requests_repo
        )

    async def get_invoice_cancellation_requests(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        invoice_id: str | None = None,
        requested_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[InvoiceCancellationRequestInDb]:
        requests = await self.requests_repo.get_invoice_cancellation_requests(
            branch_id=branch_id,
            status=status,
            invoice_id=invoice_id,
            requested_by=requested_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(requests), data=requests)

    async def count_pending(
        self, branch_id: str | None = None
    ) -> PendingCountResponse:
        count = await self.requests_repo.count_pending(branch_id=branch_id)
        return PendingCountResponse(count=count)

    async def get_invoice_cancellation_request_by_id(
        self, request_id: str
    ) -> InvoiceCancellationRequestInDb:
        request_doc = (
            await self.requests_repo.get_invoice_cancellation_request_by_id(
                request_id
            )
        )
        if request_doc is None:
            raise NotFoundException("CANCELLATION_REQUEST_NOT_FOUND")
        return request_doc

    async def approve_invoice_cancellation_request(
        self,
        request_id: str,
        body: ApproveCancellationRequestBody,
        current_user: UserInDb,
    ) -> InvoiceCancellationRequestInDb:
        return await self.approve_use_case(
            request_id,
            current_user,
            body,
            requests_repo=self.requests_repo,
        )

    async def reject_invoice_cancellation_request(
        self,
        request_id: str,
        body: RejectCancellationRequestBody,
        current_user: UserInDb,
    ) -> InvoiceCancellationRequestInDb:
        return await self.reject_use_case(
            request_id,
            current_user,
            body,
            requests_repo=self.requests_repo,
        )

    async def cancel_invoice_cancellation_request(
        self,
        request_id: str,
        current_user: UserInDb,
    ) -> InvoiceCancellationRequestInDb:
        return await self.cancel_use_case(
            request_id,
            current_user,
            requests_repo=self.requests_repo,
        )


invoice_cancellation_requests_controller = (
    InvoiceCancellationRequestsController(
        requests_repo=InvoiceCancellationRequestsRepository.get_instance(),
    )
)
