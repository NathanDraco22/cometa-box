from collections.abc import Callable
from typing import Any

from appointment_business.repos.v1.products import (
    ProductInDb,
    ProductsRepository,
)

from .transaction import run_in_transaction


async def adjust_stock(
    product_id: str,
    delta: int,
    *,
    products_repo: ProductsRepository | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> ProductInDb | None:
    """Adjust stock and register its movement in the same transaction."""

    repository = products_repo or ProductsRepository.get_instance()
    return await run_in_transaction(
        lambda session: repository.adjust_stock(
            product_id, delta, session=session
        ),
        session_factory,
    )


__all__ = ["adjust_stock"]
