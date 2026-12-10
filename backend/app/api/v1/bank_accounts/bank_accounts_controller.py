from appointment_business.core.exceptions import NotFoundException
from appointment_business.repos.v1.bank_accounts import (
    BankAccountInDb,
    BankAccountsRepository,
    CreateBankAccount,
    UpdateBankAccount,
)
from responses.v1.list_response import ListResponse


class BankAccountsController:
    def __init__(self, bank_accounts_repo: BankAccountsRepository) -> None:
        self.bank_accounts_repo = bank_accounts_repo

    async def create_bank_account(
        self, body: CreateBankAccount
    ) -> BankAccountInDb:
        return await self.bank_accounts_repo.create_bank_account(body)

    async def get_bank_accounts(
        self,
        only_active: bool = False,
        limit: int | None = 50,
        offset: int = 0,
    ) -> ListResponse[BankAccountInDb]:
        bank_accounts = await self.bank_accounts_repo.get_bank_accounts(
            only_active=only_active,
            limit=limit,
            offset=offset,
        )
        return ListResponse(count=len(bank_accounts), data=bank_accounts)

    async def get_bank_account_by_id(
        self, bank_account_id: str
    ) -> BankAccountInDb:
        bank_account = await self.bank_accounts_repo.get_bank_account_by_id(
            bank_account_id
        )
        if bank_account is None:
            raise NotFoundException("BANK_ACCOUNT_NOT_FOUND")
        return bank_account

    async def update_bank_account_by_id(
        self, bank_account_id: str, body: UpdateBankAccount
    ) -> BankAccountInDb:
        bank_account = await self.bank_accounts_repo.update_bank_account_by_id(
            bank_account_id, body
        )
        if bank_account is None:
            raise NotFoundException("BANK_ACCOUNT_NOT_FOUND")
        return bank_account

    async def delete_bank_account_by_id(
        self, bank_account_id: str
    ) -> BankAccountInDb:
        bank_account = await self.bank_accounts_repo.delete_bank_account_by_id(
            bank_account_id
        )
        if bank_account is None:
            raise NotFoundException("BANK_ACCOUNT_NOT_FOUND")
        return bank_account


bank_accounts_controller = BankAccountsController(
    bank_accounts_repo=BankAccountsRepository.get_instance(),
)
