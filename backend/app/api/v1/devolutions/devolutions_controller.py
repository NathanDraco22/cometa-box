from collections.abc import Awaitable, Callable

from api.v1.invoices.invoices_schemas import CancelDocumentRequest
from appointment_business.core.devolutions import (
    cancel_devolution as cancel_devolution_use_case,
)
from appointment_business.core.devolutions import (
    complete_devolution as complete_devolution_use_case,
)
from appointment_business.core.devolutions import (
    create_devolution as create_devolution_use_case,
)
from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.devolutions import (
    CreateDevolution,
    DevolutionInDb,
    DevolutionsRepository,
    UpdateDevolution,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse

DevolutionUseCase = Callable[..., Awaitable[DevolutionInDb]]


class DevolutionsController:
    def __init__(
        self,
        devolutions_repo: DevolutionsRepository,
        create_devolution_use_case: DevolutionUseCase = create_devolution_use_case,
        complete_devolution_use_case: DevolutionUseCase = (
            complete_devolution_use_case
        ),
        cancel_devolution_use_case: DevolutionUseCase = (
            cancel_devolution_use_case
        ),
    ) -> None:
        self.devolutions_repo = devolutions_repo
        self.create_devolution_use_case = create_devolution_use_case
        self.complete_devolution_use_case = complete_devolution_use_case
        self.cancel_devolution_use_case = cancel_devolution_use_case

    async def create_devolution(
        self, body: CreateDevolution, current_user: UserInDb
    ) -> DevolutionInDb:
        return await self.create_devolution_use_case(
            body, current_user, devolutions_repo=self.devolutions_repo
        )

    async def get_devolutions(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        original_invoice_id: str | None = None,
        status: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[DevolutionInDb]:
        devolutions = await self.devolutions_repo.get_devolutions(
            branch_id=branch_id,
            client_id=client_id,
            original_invoice_id=original_invoice_id,
            status=status,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(devolutions), data=devolutions)

    async def get_devolutions_by_invoice(
        self,
        invoice_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[DevolutionInDb]:
        devolutions = await self.devolutions_repo.get_devolutions_by_invoice(
            invoice_id
        )
        page = devolutions[
            offset : offset + limit if limit is not None else None
        ]
        return ListResponse(count=len(page), data=page)

    async def get_devolution_by_doc_number(
        self, doc_number: str
    ) -> DevolutionInDb:
        devolution = await self.devolutions_repo.get_devolution_by_doc_number(
            doc_number
        )
        if devolution is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")
        return devolution

    async def get_devolution_by_id(self, devolution_id: str) -> DevolutionInDb:
        devolution = await self.devolutions_repo.get_devolution_by_id(
            devolution_id
        )
        if devolution is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")
        return devolution

    async def update_devolution(
        self, devolution_id: str, body: UpdateDevolution
    ) -> DevolutionInDb:
        return await self.devolutions_repo.update_devolution(
            devolution_id, body
        )

    async def complete_devolution(
        self, devolution_id: str, current_user: UserInDb
    ) -> DevolutionInDb:
        return await self.complete_devolution_use_case(
            devolution_id, current_user
        )

    async def cancel_devolution(
        self,
        devolution_id: str,
        body: CancelDocumentRequest,
        current_user: UserInDb,
    ) -> DevolutionInDb:
        return await self.cancel_devolution_use_case(
            devolution_id, current_user, body.reason
        )


devolutions_controller = DevolutionsController(
    devolutions_repo=DevolutionsRepository.get_instance(),
)
