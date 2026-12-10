from collections.abc import Awaitable, Callable

from appointment_business.core.exceptions import NotFoundException
from appointment_business.core.products import (
    adjust_stock as adjust_stock_use_case,
)
from appointment_business.core.products import (
    create_product as create_product_use_case,
)
from appointment_business.core.products import (
    update_product as update_product_use_case,
)
from appointment_business.repos.v1.products import (
    CreateProduct,
    ProductInDb,
    ProductsRepository,
    UpdateProduct,
)
from responses.v1.list_response import ListResponse

from .products_schemas import ProductsByIdsRequest

ProductWriteUseCase = Callable[..., Awaitable[ProductInDb | None]]


class ProductsController:
    def __init__(
        self,
        products_repo: ProductsRepository,
        create_product_use_case: ProductWriteUseCase = create_product_use_case,
        update_product_use_case: ProductWriteUseCase = update_product_use_case,
        adjust_stock_use_case: ProductWriteUseCase = adjust_stock_use_case,
    ) -> None:
        self.products_repo = products_repo
        self.create_product_use_case = create_product_use_case
        self.update_product_use_case = update_product_use_case
        self.adjust_stock_use_case = adjust_stock_use_case

    async def create_product(self, body: CreateProduct) -> ProductInDb:
        product = await self.create_product_use_case(
            body, products_repo=self.products_repo
        )
        if product is None:
            raise NotFoundException("PRODUCT_NOT_FOUND")
        return product

    async def get_products(
        self,
        product_type: str | None = None,
        only_inventory: bool | None = None,
        is_active: bool | None = None,
        category_name: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> ListResponse[ProductInDb]:
        products = await self.products_repo.get_products(
            offset=offset,
            limit=limit,
            product_type=product_type,
            only_inventory=only_inventory,
            is_active=is_active,
            category_name=category_name,
        )
        return ListResponse(count=len(products), data=products)

    async def search_products(
        self,
        text_query: str,
        product_type: str | None = None,
        only_inventory: bool | None = None,
    ) -> ListResponse[ProductInDb]:
        products = await self.products_repo.search_products(
            text_query,
            product_type=product_type,
            only_inventory=only_inventory,
        )
        return ListResponse(count=len(products), data=products)

    async def get_products_by_ids(
        self, body: ProductsByIdsRequest
    ) -> ListResponse[ProductInDb]:
        products = await self.products_repo.get_products_by_ids(
            body.productIds
        )
        return ListResponse(count=len(products), data=products)

    async def get_product_by_id(self, product_id: str) -> ProductInDb:
        product = await self.products_repo.get_product_by_id(product_id)
        if product is None:
            raise NotFoundException("PRODUCT_NOT_FOUND")
        return product

    async def update_product_by_id(
        self, product_id: str, body: UpdateProduct
    ) -> ProductInDb:
        product = await self.update_product_use_case(
            product_id, body, products_repo=self.products_repo
        )
        if product is None:
            raise NotFoundException("PRODUCT_NOT_FOUND")
        return product

    async def adjust_stock(self, product_id: str, delta: int) -> ProductInDb:
        product = await self.adjust_stock_use_case(
            product_id, delta, products_repo=self.products_repo
        )
        if product is None:
            raise NotFoundException("PRODUCT_NOT_FOUND")
        return product

    async def delete_product_by_id(self, product_id: str) -> ProductInDb:
        product = await self.products_repo.delete_product_by_id(product_id)
        if product is None:
            raise NotFoundException("PRODUCT_NOT_FOUND")
        return product


products_controller = ProductsController(
    products_repo=ProductsRepository.get_instance(),
)
