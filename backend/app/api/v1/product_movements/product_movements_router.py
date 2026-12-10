from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.product_movements import (
    ProductMovementInDb,
    ProductMovementSubType,
    ProductMovementType,
)
from middleware.depends import get_current_user, require_branch
from responses.v1.list_response import ListResponse

from .product_movements_controller import product_movements_controller

product_movements_router = APIRouter(
    tags=["productMovementsV1"],
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)


@product_movements_router.get("")
async def get_product_movements(
    branchId: str | None = None,
    productId: str | None = None,
    documentId: str | None = None,
    type: ProductMovementType | None = None,
    subType: ProductMovementSubType | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1),
) -> ListResponse[ProductMovementInDb]:
    return await product_movements_controller.get_product_movements(
        branch_id=branchId,
        product_id=productId,
        document_id=documentId,
        movement_type=type,
        sub_type=subType,
        start_date=startDate,
        end_date=endDate,
        offset=offset,
        limit=limit,
    )


@product_movements_router.get("/product/{product_id}")
async def get_product_movements_by_product(
    product_id: str,
    branchId: str | None = None,
    type: ProductMovementType | None = None,
    subType: ProductMovementSubType | None = None,
    startDate: int | None = None,
    endDate: int | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1),
) -> ListResponse[ProductMovementInDb]:
    return await product_movements_controller.get_product_movements_by_product(
        product_id,
        branch_id=branchId,
        movement_type=type,
        sub_type=subType,
        start_date=startDate,
        end_date=endDate,
        offset=offset,
        limit=limit,
    )
