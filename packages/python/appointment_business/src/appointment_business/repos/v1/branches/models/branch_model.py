from pydantic import BaseModel, Field


class BaseBranch(BaseModel):
    name: str = Field(min_length=1)
    idCard: str = ""
    address: str = ""
    email: str = ""
    phone: str = ""
    description: str = ""
    imageUrl: str | None = None
    isActive: bool = True


class CreateBranch(BaseBranch):
    pass


class UpdateBranch(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    idCard: str | None = None
    address: str | None = None
    email: str | None = None
    phone: str | None = None
    description: str | None = None
    imageUrl: str | None = None
    isActive: bool | None = None


class BranchInDb(BaseBranch):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
