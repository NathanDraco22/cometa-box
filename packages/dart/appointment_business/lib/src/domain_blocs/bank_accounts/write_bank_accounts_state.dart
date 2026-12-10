part of 'write_bank_accounts_cubit.dart';

sealed class WriteBankAccountState {}

final class WriteBankAccountInitial extends WriteBankAccountState {}

final class WritingBankAccount extends WriteBankAccountState {}

class WriteBankAccountSuccess extends WriteBankAccountState {
  final BankAccountInDb item;
  WriteBankAccountSuccess(this.item);
}

final class BankAccountCreated extends WriteBankAccountSuccess {
  BankAccountCreated(super.item);
}

final class BankAccountUpdated extends WriteBankAccountSuccess {
  BankAccountUpdated(super.item);
}

final class BankAccountDeleted extends WriteBankAccountSuccess {
  BankAccountDeleted(super.item);
}

final class WriteBankAccountError extends WriteBankAccountState
    with ErrorMessageMixin {
  WriteBankAccountError(this.error);

  @override
  final ApiError error;
}
