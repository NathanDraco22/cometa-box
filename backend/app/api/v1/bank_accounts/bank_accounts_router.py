from fastapi import APIRouter, Depends, Query

from appointment_business.repos.v1.bank_accounts import (
    BankAccountInDb,
    CreateBankAccount,
    UpdateBankAccount,
)
from middleware.depends import get_current_user, require_admin_user
from responses.v1.list_response import ListResponse

from .bank_accounts_controller import bank_accounts_controller

bank_accounts_router = APIRouter(tags=["bankAccountsV1"])


@bank_accounts_router.post(
    "", dependencies=[Depends(require_admin_user)]
)
async def create_bank_account(body: CreateBankAccount) -> BankAccountInDb:
    return await bank_accounts_controller.create_bank_account(body)


@bank_accounts_router.get(
    "", dependencies=[Depends(get_current_user)]
)
async def get_bank_accounts(
    onlyActive: bool = False,
    limit: int | None = Query(default=50, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ListResponse[BankAccountInDb]:
    return await bank_accounts_controller.get_bank_accounts(
        only_active=onlyActive,
        limit=limit,
        offset=offset,
    )


@bank_accounts_router.get(
    "/{bank_account_id}", dependencies=[Depends(get_current_user)]
)
async def get_bank_account_by_id(
    bank_account_id: str,
) -> BankAccountInDb:
    return await bank_accounts_controller.get_bank_account_by_id(
        bank_account_id
    )


@bank_accounts_router.patch(
    "/{bank_account_id}", dependencies=[Depends(require_admin_user)]
)
async def update_bank_account_by_id(
    bank_account_id: str, body: UpdateBankAccount
) -> BankAccountInDb:
    return await bank_accounts_controller.update_bank_account_by_id(
        bank_account_id, body
    )


@bank_accounts_router.delete(
    "/{bank_account_id}", dependencies=[Depends(require_admin_user)]
)
async def delete_bank_account_by_id(
    bank_account_id: str,
) -> BankAccountInDb:
    return await bank_accounts_controller.delete_bank_account_by_id(
        bank_account_id
    )
