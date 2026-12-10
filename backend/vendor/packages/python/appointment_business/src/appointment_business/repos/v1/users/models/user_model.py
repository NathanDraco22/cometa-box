from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)


class BaseUser(BaseModel):
    defaultBranchId: str = ORIGIN_BRANCH_ID
    username: str
    fullName: str
    email: str | None = None
    phone: str | None = None
    password: str
    role: Literal["admin", "staff"] = "staff"
    accessLevel: int = 10
    canReceiveAppointments: bool = False
    telegramChatId: str | None = None
    isActive: bool = True


class CreateUser(BaseUser):
    pass


class UpdateUser(BaseModel):
    defaultBranchId: str | None = None
    username: str | None = None
    fullName: str | None = None
    email: str | None = None
    phone: str | None = None
    password: str | None = None
    role: Literal["admin", "staff"] | None = None
    accessLevel: int | None = None
    canReceiveAppointments: bool | None = None
    telegramChatId: str | None = None
    isActive: bool | None = None


class UserInDb(BaseUser):
    id: str
    password: str = Field(exclude=True)
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
