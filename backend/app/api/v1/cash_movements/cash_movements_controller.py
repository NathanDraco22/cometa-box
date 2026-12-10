from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementsRepository,
    CashMovementTotals,
    CreateCashMovement,
    UpdateCashMovement,
)
from appointment_business.repos.v1.users import UserInDb
from responses.v1.list_response import ListResponse


class CashMovementsController:
    def __init__(self, cash_movements_repo: CashMovementsRepository) -> None:
        self.cash_movements_repo = cash_movements_repo

    async def create_cash_movement(
        self, body: CreateCashMovement, current_user: UserInDb
    ) -> CashMovementInDb:
        return await self.cash_movements_repo.create_cash_movement(
            body, current_user
        )

    async def get_cash_movements(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> ListResponse[CashMovementInDb]:
        movements = await self.cash_movements_repo.get_cash_movements(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(movements), data=movements)

    async def get_totals(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> CashMovementTotals:
        return await self.cash_movements_repo.get_totals(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
        )

    async def get_cash_movement_by_doc_number(
        self, doc_number: str
    ) -> CashMovementInDb:
        movement = (
            await self.cash_movements_repo.get_cash_movement_by_doc_number(
                doc_number
            )
        )
        if movement is None:
            raise NotFoundException("CASH_MOVEMENT_NOT_FOUND")
        return movement

    async def get_cash_movement_by_id(
        self, movement_id: str
    ) -> CashMovementInDb:
        movement = await self.cash_movements_repo.get_cash_movement_by_id(
            movement_id
        )
        if movement is None:
            raise NotFoundException("CASH_MOVEMENT_NOT_FOUND")
        return movement

    async def update_cash_movement(
        self,
        movement_id: str,
        body: UpdateCashMovement,
        current_user: UserInDb,
    ) -> CashMovementInDb:
        movement = await self.cash_movements_repo.update_cash_movement(
            movement_id, body, current_user
        )
        if movement is None:
            raise NotFoundException("CASH_MOVEMENT_NOT_FOUND")
        return movement

    async def delete_cash_movement(
        self, movement_id: str, current_user: UserInDb
    ) -> CashMovementInDb:
        movement = await self.cash_movements_repo.delete_cash_movement(
            movement_id, current_user
        )
        if movement is None:
            raise NotFoundException("CASH_MOVEMENT_NOT_FOUND")
        return movement


cash_movements_controller = CashMovementsController(
    cash_movements_repo=CashMovementsRepository.get_instance(),
)
