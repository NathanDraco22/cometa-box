import '../../data/bank_accounts_data_source.dart';
import '../../domain/models/bank_account_model/bank_account_model.dart';
import '../../domain/query_params/bank_account_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class BankAccountsRepository with ReactiveRepository<BankAccountInDb> {
  final BankAccountsDataSource bankAccountsDataSource;

  BankAccountsRepository(this.bankAccountsDataSource);

  Future<BankAccountInDb> createBankAccount(
    CreateBankAccount createBankAccount,
  ) async {
    final result = await bankAccountsDataSource.createBankAccount(
      createBankAccount.toJson(),
    );
    final newBankAccount = BankAccountInDb.fromJson(result);
    notifyItemCreated(newBankAccount);
    return newBankAccount;
  }

  Future<List<BankAccountInDb>> getAllBankAccounts({
    BankAccountQueryParams? params,
  }) async {
    final results = await bankAccountsDataSource.getAllBankAccounts(
      params: params,
    );
    final response = ListResponse<BankAccountInDb>.fromJson(
      results,
      BankAccountInDb.fromJson,
    );

    return response.data;
  }

  Future<BankAccountInDb?> getBankAccountById(String bankAccountId) async {
    final result = await bankAccountsDataSource.getBankAccountById(
      bankAccountId,
    );
    if (result == null) return null;
    return BankAccountInDb.fromJson(result);
  }

  Future<BankAccountInDb> updateBankAccountById(
    String bankAccountId,
    UpdateBankAccount updateBankAccount,
  ) async {
    final result = await bankAccountsDataSource.updateBankAccountById(
      bankAccountId,
      updateBankAccount.toJson(),
    );
    final updatedBankAccount = BankAccountInDb.fromJson(result);
    notifyItemUpdated(updatedBankAccount);
    return updatedBankAccount;
  }

  Future<BankAccountInDb> deleteBankAccountById(String bankAccountId) async {
    final result = await bankAccountsDataSource.deleteBankAccountById(
      bankAccountId,
    );
    final deletedBankAccount = BankAccountInDb.fromJson(result);
    notifyItemDeleted(deletedBankAccount);
    return deletedBankAccount;
  }
}
