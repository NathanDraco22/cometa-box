import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/bank_account_model/bank_account_model.dart';
import '../../domain/repositories/bank_accounts_repository.dart';

part 'write_bank_accounts_state.dart';

class WriteBankAccountCubit extends Cubit<WriteBankAccountState> {
  WriteBankAccountCubit(this._repository) : super(WriteBankAccountInitial());

  final BankAccountsRepository _repository;

  Future<void> create(CreateBankAccount createBankAccount) async {
    emit(WritingBankAccount());
    try {
      final item = await _repository.createBankAccount(createBankAccount);
      emit(BankAccountCreated(item));
      emit(WriteBankAccountInitial());
    } catch (error) {
      emit(WriteBankAccountError(ApiError.fromException(error)));
    }
  }

  Future<void> update(
    String bankAccountId,
    UpdateBankAccount updateBankAccount,
  ) async {
    emit(WritingBankAccount());
    try {
      final item = await _repository.updateBankAccountById(
        bankAccountId,
        updateBankAccount,
      );
      emit(BankAccountUpdated(item));
      emit(WriteBankAccountInitial());
    } catch (error) {
      emit(WriteBankAccountError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String bankAccountId) async {
    emit(WritingBankAccount());
    try {
      final item = await _repository.deleteBankAccountById(bankAccountId);
      emit(BankAccountDeleted(item));
      emit(WriteBankAccountInitial());
    } catch (error) {
      emit(WriteBankAccountError(ApiError.fromException(error)));
    }
  }
}
