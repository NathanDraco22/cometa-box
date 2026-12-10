from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementTotals,
    CashMovementType,
    CreateCashMovement,
    UpdateCashMovement,
)
from appointment_business.repos.v1.users import UserInDb
from middleware.depends import get_current_user, require_branch
from responses.v1.list_response import ListResponse

from .cash_movements_controller import cash_movements_controller

cash_movements_router = APIRouter(
    tags=["cashMovementsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@cash_movements_router.post("")
async def create_cash_movement(
    body: CreateCashMovement,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> CashMovementInDb:
    return await cash_movements_controller.create_cash_movement(
        body, current_user
    )


@cash_movements_router.get("")
async def get_cash_movements(
    branchId: str | None = Query(default=None),
    type: CashMovementType | None = None,
    createdBy: str | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    limit: int = Query(default=50, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[CashMovementInDb]:
    return await cash_movements_controller.get_cash_movements(
        branch_id=branchId,
        movement_type=type,
        created_by=createdBy,
        start_date=startDate,
        end_date=endDate,
        limit=limit,
        offset=offset,
    )


@cash_movements_router.get("/totals")
async def get_cash_movement_totals(
    branchId: str | None = Query(default=None),
    type: CashMovementType | None = None,
    createdBy: str | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
) -> CashMovementTotals:
    return await cash_movements_controller.get_totals(
        branch_id=branchId,
        movement_type=type,
        created_by=createdBy,
        start_date=startDate,
        end_date=endDate,
    )


@cash_movements_router.get("/doc/{doc_number}")
async def get_cash_movement_by_doc_number(
    doc_number: str,
) -> CashMovementInDb:
    return await cash_movements_controller.get_cash_movement_by_doc_number(
        doc_number
    )


@cash_movements_router.get("/{movement_id}")
async def get_cash_movement_by_id(movement_id: str) -> CashMovementInDb:
    return await cash_movements_controller.get_cash_movement_by_id(
        movement_id
    )


@cash_movements_router.patch("/{movement_id}")
async def update_cash_movement(
    movement_id: str,
    body: UpdateCashMovement,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> CashMovementInDb:
    return await cash_movements_controller.update_cash_movement(
        movement_id, body, current_user
    )


@cash_movements_router.delete("/{movement_id}")
async def delete_cash_movement(
    movement_id: str,
    current_user: UserInDb = Depends(get_current_user),  # noqa: B008
) -> CashMovementInDb:
    return await cash_movements_controller.delete_cash_movement(
        movement_id, current_user
    )
