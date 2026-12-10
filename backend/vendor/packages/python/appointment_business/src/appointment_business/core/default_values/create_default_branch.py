from __future__ import annotations

from typing import TYPE_CHECKING

from appointment_business.tools import SearchTools, TimeTools

if TYPE_CHECKING:
    from appointment_business.repos.v1.branches.models.branch_model import (
        BranchInDb,
    )

ORIGIN_BRANCH_ID = "ORIGIN_BRANCH"
ORIGIN_BRANCH_NAME = "Origen"


async def create_default_branch(branch_name: str | None = None) -> BranchInDb:
    """Siembra de forma idempotente la sucursal por defecto ``ORIGIN_BRANCH``."""

    from appointment_business.repos.v1.branches.models.branch_model import (
        BranchInDb,
    )
    from appointment_business.services.mongo_collections.v1 import (
        BranchesCollection,
    )

    resolved_name = (
        branch_name.strip()
        if branch_name and branch_name.strip()
        else ORIGIN_BRANCH_NAME
    )
    now = TimeTools.get_now_in_milliseconds()
    default_branch = BranchInDb(
        id=ORIGIN_BRANCH_ID,
        name=resolved_name,
        isActive=True,
        searchPrefixes=SearchTools.generate_prefixes(
            ORIGIN_BRANCH_ID,
            resolved_name,
        ),
        createdAt=now,
        updatedAt=None,
        isDeleted=False,
    )

    doc = await BranchesCollection.get_instance().create_branch_if_absent(
        ORIGIN_BRANCH_ID,
        default_branch.model_dump(),
    )
    return BranchInDb.model_validate(doc)


__all__ = [
    "ORIGIN_BRANCH_ID",
    "ORIGIN_BRANCH_NAME",
    "create_default_branch",
]
