from collections.abc import Awaitable, Callable

from appointment_business.core.cancellations.approve_receipt_cancellation import (
    approve_receipt_cancellation_request as approve_use_case,
)
from appointment_business.core.cancellations.cancel_receipt_cancellation import (
    cancel_receipt_cancellation_request as cancel_use_case,
)
from appointment_business.core.cancellations.create_receipt_cancellation import (
    create_receipt_cancellation_request as create_use_case,
)
from appointment_business.core.cancellations.reject_receipt_cancellation import (
    reject_receipt_cancellation_request as reject_use_case,
)
from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.receipt_cancellation_requests import (
    ApproveCancellationRequestBody,
    CancellationRequestStatus,
    CreateReceiptCancellationRequest,
    PendingCountResponse,
    ReceiptCancellationRequestInDb,
    ReceiptCancellationRequestsRepository,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse

RequestUseCase = Callable[..., Awaitable[ReceiptCancellationRequestInDb]]


class ReceiptCancellationRequestsController:
    def __init__(
        self,
        requests_repo: ReceiptCancellationRequestsRepository | None = None,
        create_request_use_case: RequestUseCase = create_use_case,
        approve_request_use_case: RequestUseCase = approve_use_case,
        reject_request_use_case: RequestUseCase = reject_use_case,
        cancel_request_use_case: RequestUseCase = cancel_use_case,
    ) -> None:
        self._requests_repo = requests_repo
        self.create_request_use_case = create_request_use_case
        self.approve_request_use_case = approve_request_use_case
        self.reject_request_use_case = reject_request_use_case
        self.cancel_request_use_case = cancel_request_use_case

    @property
    def requests_repo(self) -> ReceiptCancellationRequestsRepository:
        if self._requests_repo is None:
            self._requests_repo = (
                ReceiptCancellationRequestsRepository.get_instance()
            )
        return self._requests_repo

    @requests_repo.setter
    def requests_repo(
        self, value: ReceiptCancellationRequestsRepository
    ) -> None:
        self._requests_repo = value

    async def create_receipt_cancellation_request(
        self,
        body: CreateReceiptCancellationRequest,
        current_user: UserInDb,
    ) -> ReceiptCancellationRequestInDb:
        return await self.create_request_use_case(
            body,
            current_user,
            requests_repo=self.requests_repo,
        )

    async def get_receipt_cancellation_requests(
        self,
        branch_id: str | None = None,
        status: CancellationRequestStatus | None = None,
        receipt_id: str | None = None,
        requested_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[ReceiptCancellationRequestInDb]:
        items = await self.requests_repo.get_receipt_cancellation_requests(
            branch_id=branch_id,
            status=status,
            receipt_id=receipt_id,
            requested_by=requested_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(items), data=items)

    async def get_pending_count(
        self, branch_id: str | None = None
    ) -> PendingCountResponse:
        count = await self.requests_repo.count_pending(branch_id=branch_id)
        return PendingCountResponse(count=count)

    async def get_receipt_cancellation_request_by_id(
        self, request_id: str
    ) -> ReceiptCancellationRequestInDb:
        item = await self.requests_repo.get_receipt_cancellation_request_by_id(
            request_id
        )
        if item is None:
            raise NotFoundException(
                "CANCELLATION_REQUEST_NOT_FOUND",
                f"No existe la solicitud de anulación {request_id}.",
            )
        return item

    async def approve_receipt_cancellation_request(
        self,
        request_id: str,
        body: ApproveCancellationRequestBody,
        current_user: UserInDb,
    ) -> ReceiptCancellationRequestInDb:
        return await self.approve_request_use_case(
            request_id,
            current_user,
            body.reviewNotes,
            requests_repo=self.requests_repo,
        )

    async def reject_receipt_cancellation_request(
        self,
        request_id: str,
        body: RejectCancellationRequestBody,
        current_user: UserInDb,
    ) -> ReceiptCancellationRequestInDb:
        return await self.reject_request_use_case(
            request_id,
            current_user,
            body.reviewNotes,
            requests_repo=self.requests_repo,
        )

    async def cancel_receipt_cancellation_request(
        self,
        request_id: str,
        current_user: UserInDb,
    ) -> ReceiptCancellationRequestInDb:
        return await self.cancel_request_use_case(
            request_id,
            current_user,
            requests_repo=self.requests_repo,
        )


receipt_cancellation_requests_controller = (
    ReceiptCancellationRequestsController()
)
