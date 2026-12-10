import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/bank_account_model/bank_account_model.dart';
import '../../domain/query_params/bank_account_query_params.dart';
import '../../domain/repositories/bank_accounts_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_bank_accounts_state.dart';

class ReadBankAccountCubit extends Cubit<ReadBankAccountState> {
  ReadBankAccountCubit(this._repository) : super(ReadBankAccountInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final BankAccountsRepository _repository;
  StreamSubscription<RepoEvent<BankAccountInDb>>? _subscription;

  Future<void> getAll({BankAccountQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadBankAccountSuccess) {
      emit(ReadBankAccountRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadBankAccountLoading());
    }
    try {
      final items = await _repository.getAllBankAccounts(params: params);
      emit(ReadBankAccountSuccess(items));
    } catch (error) {
      emit(ReadBankAccountError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String bankAccountId) async {
    emit(ReadBankAccountLoading());
    try {
      final item = await _repository.getBankAccountById(bankAccountId);
      if (item == null) {
        emit(ReadBankAccountError(ApiError(code: 'BANK_ACCOUNT_NOT_FOUND')));
      } else {
        emit(ReadBankAccountSuccess([item]));
      }
    } catch (error) {
      emit(ReadBankAccountError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<BankAccountInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markBankAccountCreated(item);
      case RepoItemUpdated(:final item):
        markBankAccountUpdated(item);
      case RepoItemDeleted(:final item):
        markBankAccountDeleted(item);
    }
  }

  void markBankAccountCreated(BankAccountInDb item) {
    final currentState = state;
    if (currentState is ReadBankAccountSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(
        ReadBankAccountSuccess(
          items,
          newItems: newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: currentState.deletedItems,
        ),
      );
    }
  }

  void markBankAccountUpdated(BankAccountInDb item) {
    final currentState = state;
    if (currentState is ReadBankAccountSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadBankAccountSuccess(
          items,
          newItems: currentState.newItems,
          updatedItems: updatedItems,
          deletedItems: currentState.deletedItems,
        ),
      );
    }
  }

  void markBankAccountDeleted(BankAccountInDb item) {
    final currentState = state;
    if (currentState is ReadBankAccountSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadBankAccountSuccess(
          currentState.items,
          newItems: currentState.newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: deletedItems,
        ),
      );
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
