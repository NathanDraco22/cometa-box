import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/cash_movement_model/cash_movement_model.dart';
import '../../domain/query_params/cash_movement_query_params.dart';
import '../../domain/repositories/cash_movements_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_cash_movements_state.dart';

class ReadCashMovementCubit extends Cubit<ReadCashMovementState> {
  ReadCashMovementCubit(this._repository) : super(ReadCashMovementInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final CashMovementsRepository _repository;
  StreamSubscription<RepoEvent<CashMovementInDb>>? _subscription;

  Future<void> getAll({CashMovementQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadCashMovementSuccess) {
      emit(ReadCashMovementRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadCashMovementLoading());
    }
    try {
      final items = await _repository.getAllCashMovements(params: params);
      emit(ReadCashMovementSuccess(items));
    } catch (error) {
      emit(ReadCashMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String cashMovementId) async {
    emit(ReadCashMovementLoading());
    try {
      final item = await _repository.getCashMovementById(cashMovementId);
      if (item == null) {
        emit(ReadCashMovementError(ApiError(code: 'CASH_MOVEMENT_NOT_FOUND')));
      } else {
        emit(ReadCashMovementSuccess([item]));
      }
    } catch (error) {
      emit(ReadCashMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> getByDocNumber(String docNumber) async {
    emit(ReadCashMovementLoading());
    try {
      final item = await _repository.getCashMovementByDocNumber(docNumber);
      if (item == null) {
        emit(ReadCashMovementError(ApiError(code: 'CASH_MOVEMENT_NOT_FOUND')));
      } else {
        emit(ReadCashMovementSuccess([item]));
      }
    } catch (error) {
      emit(ReadCashMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> getTotals({CashMovementQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadCashMovementSuccess) {
      emit(ReadCashMovementRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadCashMovementLoading());
    }
    try {
      final totals = await _repository.getCashMovementTotals(params: params);
      final items = currentState is ReadCashMovementSuccess
          ? currentState.items
          : const <CashMovementInDb>[];
      emit(ReadCashMovementSuccess(items, totals: totals));
    } catch (error) {
      emit(ReadCashMovementError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<CashMovementInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markCashMovementCreated(item);
      case RepoItemUpdated(:final item):
        markCashMovementUpdated(item);
      case RepoItemDeleted(:final item):
        markCashMovementDeleted(item);
    }
  }

  void markCashMovementCreated(CashMovementInDb item) {
    final currentState = state;
    if (currentState is ReadCashMovementSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(
        ReadCashMovementSuccess(
          items,
          newItems: newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: currentState.deletedItems,
          totals: currentState.totals,
        ),
      );
    }
  }

  void markCashMovementUpdated(CashMovementInDb item) {
    final currentState = state;
    if (currentState is ReadCashMovementSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadCashMovementSuccess(
          items,
          newItems: currentState.newItems,
          updatedItems: updatedItems,
          deletedItems: currentState.deletedItems,
          totals: currentState.totals,
        ),
      );
    }
  }

  void markCashMovementDeleted(CashMovementInDb item) {
    final currentState = state;
    if (currentState is ReadCashMovementSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadCashMovementSuccess(
          currentState.items,
          newItems: currentState.newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: deletedItems,
          totals: currentState.totals,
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
