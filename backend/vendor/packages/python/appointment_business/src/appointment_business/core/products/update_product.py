from collections.abc import Callable
from typing import Any

from appointment_business.repos.v1.products import (
    ProductInDb,
    ProductsRepository,
    UpdateProduct,
)

from .transaction import run_in_transaction


async def update_product(
    product_id: str,
    update: UpdateProduct,
    *,
    products_repo: ProductsRepository | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> ProductInDb | None:
    """Update a product and its active-branch account atomically.

    Product-only changes stay as a single-document write. Any change to
    ``account`` or ``productType`` runs through a transaction because it can
    touch the product plus one or all branch accounts.
    """

    repository = products_repo or ProductsRepository.get_instance()
    transactional_fields = {"account", "productType"}
    if not transactional_fields & update.model_fields_set:
        return await repository.update_product_by_id(product_id, update)

    return await run_in_transaction(
        lambda session: repository.update_product_by_id(
            product_id, update, session=session
        ),
        session_factory,
    )


__all__ = ["update_product"]
