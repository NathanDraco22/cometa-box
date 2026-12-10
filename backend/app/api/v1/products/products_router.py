from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.products import (
    CreateProduct,
    ProductInDb,
    ProductType,
    UpdateProduct,
)
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)
from responses.v1.list_response import ListResponse

from .products_controller import products_controller
from .products_schemas import AdjustStockRequest, ProductsByIdsRequest

products_router = APIRouter(
    tags=["productsV1"],
    dependencies=[Depends(require_branch)],
)


@products_router.post(
    "", dependencies=[Depends(require_admin_user)]
)
async def create_product(body: CreateProduct) -> ProductInDb:
    return await products_controller.create_product(body)


@products_router.get(
    "", dependencies=[Depends(get_current_user)]
)
async def get_products(
    productType: ProductType | None = None,
    onlyInventory: bool | None = None,
    isActive: bool | None = None,
    categoryName: str | None = None,
    limit: int | None = Query(default=None, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[ProductInDb]:
    return await products_controller.get_products(
        product_type=productType,
        only_inventory=onlyInventory,
        is_active=isActive,
        category_name=categoryName,
        limit=limit,
        offset=offset,
    )


@products_router.get(
    "/search/{text_query}", dependencies=[Depends(get_current_user)]
)
async def search_products(
    text_query: str,
    productType: ProductType | None = None,
    onlyInventory: bool | None = None,
) -> ListResponse[ProductInDb]:
    return await products_controller.search_products(
        text_query,
        product_type=productType,
        only_inventory=onlyInventory,
    )


@products_router.post(
    "/by-ids", dependencies=[Depends(get_current_user)]
)
async def get_products_by_ids(
    body: ProductsByIdsRequest,
) -> ListResponse[ProductInDb]:
    return await products_controller.get_products_by_ids(body)


@products_router.get(
    "/{product_id}", dependencies=[Depends(get_current_user)]
)
async def get_product_by_id(product_id: str) -> ProductInDb:
    return await products_controller.get_product_by_id(product_id)


@products_router.patch(
    "/{product_id}", dependencies=[Depends(require_admin_user)]
)
async def update_product_by_id(
    product_id: str, body: UpdateProduct
) -> ProductInDb:
    return await products_controller.update_product_by_id(
        product_id, body
    )


@products_router.patch(
    "/{product_id}/stock", dependencies=[Depends(require_admin_user)]
)
async def adjust_product_stock(
    product_id: str, body: AdjustStockRequest
) -> ProductInDb:
    return await products_controller.adjust_stock(product_id, body.delta)


@products_router.delete(
    "/{product_id}", dependencies=[Depends(require_admin_user)]
)
async def delete_product_by_id(product_id: str) -> ProductInDb:
    return await products_controller.delete_product_by_id(product_id)
