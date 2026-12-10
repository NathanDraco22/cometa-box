from fastapi import APIRouter, Depends

from appointment_business.repos.v1.branches import (
    BranchInDb,
    CreateBranch,
    UpdateBranch,
)
from middleware.depends import (
    get_current_user,
    require_admin_user,
    require_branch,
)
from responses.v1.list_response import ListResponse

from .branches_controller import branches_controller

branches_router = APIRouter(tags=["branchesV1"])


@branches_router.get(
    "",
    dependencies=[Depends(get_current_user)],
)
async def get_all_branches(
    isActive: bool | None = None,
) -> ListResponse[BranchInDb]:
    return await branches_controller.get_all_branches(is_active=isActive)


@branches_router.get(
    "/{branch_id}",
    dependencies=[Depends(require_branch), Depends(get_current_user)],
)
async def get_branch_by_id(branch_id: str) -> BranchInDb:
    return await branches_controller.get_branch_by_id(branch_id)


@branches_router.post(
    "",
    dependencies=[Depends(require_branch), Depends(require_admin_user)],
)
async def create_branch(body: CreateBranch) -> BranchInDb:
    return await branches_controller.create_branch(body)


@branches_router.patch(
    "/{branch_id}",
    dependencies=[Depends(require_branch), Depends(require_admin_user)],
)
async def update_branch_by_id(
    branch_id: str, body: UpdateBranch
) -> BranchInDb:
    return await branches_controller.update_branch_by_id(branch_id, body)


@branches_router.delete(
    "/{branch_id}",
    dependencies=[Depends(require_branch), Depends(require_admin_user)],
)
async def delete_branch_by_id(branch_id: str) -> BranchInDb:
    return await branches_controller.delete_branch_by_id(branch_id)
