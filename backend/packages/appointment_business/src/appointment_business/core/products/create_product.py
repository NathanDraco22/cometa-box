from collections.abc import Callable
from typing import Any

from appointment_business.repos.v1.products import (
    CreateProduct,
    ProductInDb,
    ProductsRepository,
)

from .transaction import run_in_transaction


async def create_product(
    create: CreateProduct,
    *,
    products_repo: ProductsRepository | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> ProductInDb:
    """Create the global product and every branch account atomically."""

    repository = products_repo or ProductsRepository.get_instance()
    return await run_in_transaction(
        lambda session: repository.create_product(create, session=session),
        session_factory,
    )


__all__ = ["create_product"]
