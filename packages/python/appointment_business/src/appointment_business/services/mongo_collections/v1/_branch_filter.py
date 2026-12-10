from __future__ import annotations

from typing import Any

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)


def apply_branch_filter(
    query: dict[str, Any], branch_id: str | None
) -> None:
    """Agrega el filtro de ``branchId`` incluyendo documentos legacy para ``ORIGIN_BRANCH``."""
    if branch_id is None:
        return

    if branch_id == ORIGIN_BRANCH_ID:
        branch_clause: dict[str, Any] = {
            "$or": [
                {"branchId": ORIGIN_BRANCH_ID},
                {"branchId": {"$exists": False}},
            ]
        }
        if "$or" in query:
            query.setdefault("$and", []).append(branch_clause)
        else:
            query.update(branch_clause)
        return

    query["branchId"] = branch_id
