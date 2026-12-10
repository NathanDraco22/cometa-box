from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.branches import (
    BranchesRepository,
    BranchInDb,
    CreateBranch,
    UpdateBranch,
)
from responses.v1.list_response import ListResponse


class BranchesController:
    def __init__(self, branches_repo: BranchesRepository) -> None:
        self.branches_repo = branches_repo

    async def create_branch(self, body: CreateBranch) -> BranchInDb:
        return await self.branches_repo.create_branch(body)

    async def get_all_branches(
        self, is_active: bool | None = None
    ) -> ListResponse[BranchInDb]:
        branches = await self.branches_repo.get_all_branches(
            is_active=is_active
        )
        return ListResponse(count=len(branches), data=branches)

    async def get_branch_by_id(self, branch_id: str) -> BranchInDb:
        branch = await self.branches_repo.get_branch_by_id(branch_id)
        if branch is None:
            raise NotFoundException("BRANCH_NOT_FOUND")
        return branch

    async def update_branch_by_id(
        self, branch_id: str, body: UpdateBranch
    ) -> BranchInDb:
        return await self.branches_repo.update_branch_by_id(branch_id, body)

    async def delete_branch_by_id(self, branch_id: str) -> BranchInDb:
        return await self.branches_repo.delete_branch_by_id(branch_id)


branches_controller = BranchesController(
    branches_repo=BranchesRepository.get_instance(),
)
