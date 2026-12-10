part of 'read_bank_accounts_cubit.dart';

sealed class ReadBankAccountState {}

final class ReadBankAccountInitial extends ReadBankAccountState {}

final class ReadBankAccountLoading extends ReadBankAccountState {}

class ReadBankAccountSuccess extends ReadBankAccountState {
  final List<BankAccountInDb> items;
  List<BankAccountInDb> newItems;
  List<BankAccountInDb> updatedItems;
  List<BankAccountInDb> deletedItems;

  ReadBankAccountSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadBankAccountRefreshing extends ReadBankAccountSuccess {
  ReadBankAccountRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadBankAccountRefreshing.fromSuccess(
    ReadBankAccountSuccess success,
  ) => ReadBankAccountRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
  );
}

final class ReadBankAccountError extends ReadBankAccountState
    with ErrorMessageMixin {
  ReadBankAccountError(this.error);

  @override
  final ApiError error;
}
