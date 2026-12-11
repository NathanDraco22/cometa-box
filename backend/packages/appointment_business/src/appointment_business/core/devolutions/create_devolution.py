from collections.abc import Callable
from typing import Any

from appointment_business.repos.v1.devolutions import (
    CreateDevolution,
    DevolutionInDb,
    DevolutionsRepository,
)
from appointment_business.repos.v1.users import UserInDb

from .complete_devolution import complete_devolution
from .pipeline.base import Pipeline
from .pipeline.context import CompleteDevolutionContext


async def create_devolution(
    create: CreateDevolution,
    created_by: UserInDb,
    *,
    devolutions_repo: DevolutionsRepository | None = None,
    pipeline: Pipeline[CompleteDevolutionContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> DevolutionInDb:
    """Persist a devolution and complete it when requested.

    The repository stores the devolution with the requested status. If the
    caller asks for a completed devolution, the completion pipeline runs
    afterwards in its own transaction to validate quantities and restore stock.
    """
    devolutions_repo = devolutions_repo or DevolutionsRepository.get_instance()
    devolution = await devolutions_repo.create_devolution(create, created_by)

    if create.status != "completed":
        return devolution

    return await complete_devolution(
        devolution.id,
        created_by,
        pipeline=pipeline,
        session_factory=session_factory,
    )


__all__ = ["create_devolution"]
