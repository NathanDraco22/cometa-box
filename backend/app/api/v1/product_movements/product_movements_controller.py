from appointment_business.repos.v1.product_movements import (
    ProductMovementInDb,
    ProductMovementsRepository,
    ProductMovementSubType,
    ProductMovementType,
)
from responses.v1.list_response import ListResponse


class ProductMovementsController:
    def __init__(
        self, product_movements_repo: ProductMovementsRepository
    ) -> None:
        self.product_movements_repo = product_movements_repo

    async def get_product_movements(
        self,
        *,
        branch_id: str | None = None,
        product_id: str | None = None,
        document_id: str | None = None,
        movement_type: ProductMovementType | None = None,
        sub_type: ProductMovementSubType | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> ListResponse[ProductMovementInDb]:
        movements = await self.product_movements_repo.get_product_movements(
            branch_id=branch_id,
            product_id=product_id,
            document_id=document_id,
            movement_type=movement_type,
            sub_type=sub_type,
            start_date=start_date,
            end_date=end_date,
            offset=offset,
            limit=limit,
        )
        return ListResponse(count=len(movements), data=movements)

    async def get_product_movements_by_product(
        self,
        product_id: str,
        *,
        branch_id: str | None = None,
        movement_type: ProductMovementType | None = None,
        sub_type: ProductMovementSubType | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> ListResponse[ProductMovementInDb]:
        movements = await self.product_movements_repo.get_product_movements(
            branch_id=branch_id,
            product_id=product_id,
            movement_type=movement_type,
            sub_type=sub_type,
            start_date=start_date,
            end_date=end_date,
            offset=offset,
            limit=limit,
        )
        return ListResponse(count=len(movements), data=movements)


product_movements_controller = ProductMovementsController(
    product_movements_repo=ProductMovementsRepository.get_instance(),
)
