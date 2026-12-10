from appointment_business.repos.v1.product_accounts import (
    ProductAccountInDb,
    ProductAccountsRepository,
)
from responses.v1.list_response import ListResponse


class ProductAccountsController:
    def __init__(
        self, product_accounts_repo: ProductAccountsRepository
    ) -> None:
        self.product_accounts_repo = product_accounts_repo

    async def get_accounts_by_product(
        self, product_id: str
    ) -> ListResponse[ProductAccountInDb]:
        accounts = await self.product_accounts_repo.get_accounts_by_product(
            product_id
        )
        return ListResponse(count=len(accounts), data=accounts)


product_accounts_controller = ProductAccountsController(
    product_accounts_repo=ProductAccountsRepository.get_instance(),
)
