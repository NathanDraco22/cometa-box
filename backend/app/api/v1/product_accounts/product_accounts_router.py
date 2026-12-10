from fastapi import APIRouter, Depends

from appointment_business.repos.v1.product_accounts import ProductAccountInDb
from middleware.depends import require_admin_user
from responses.v1.list_response import ListResponse

from .product_accounts_controller import product_accounts_controller

product_accounts_router = APIRouter(tags=["productAccountsV1"])


@product_accounts_router.get(
    "/product/{product_id}", dependencies=[Depends(require_admin_user)]
)
async def get_product_accounts(
    product_id: str,
) -> ListResponse[ProductAccountInDb]:
    return await product_accounts_controller.get_accounts_by_product(
        product_id
    )
