import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/receipt_model/receipt_model.dart';
import '../../domain/query_params/receipt_query_params.dart';
import '../../domain/repositories/receipts_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_receipts_state.dart';

class ReadReceiptCubit extends Cubit<ReadReceiptState> {
  ReadReceiptCubit(this._repository) : super(ReadReceiptInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final ReceiptsRepository _repository;
  StreamSubscription<RepoEvent<ReceiptInDb>>? _subscription;

  Future<void> getAll({ReceiptQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      emit(ReadReceiptRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadReceiptLoading());
    }
    try {
      final items = await _repository.getAllReceipts(params: params);
      emit(ReadReceiptSuccess(items));
    } catch (error) {
      emit(ReadReceiptError(ApiError.fromException(error)));
    }
  }

  Future<void> getByInvoice(String invoiceId, {int? limit, int? offset}) async {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      emit(ReadReceiptRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadReceiptLoading());
    }
    try {
      final items = await _repository.getReceiptsByInvoice(
        invoiceId,
        limit: limit,
        offset: offset,
      );
      emit(ReadReceiptSuccess(items));
    } catch (error) {
      emit(ReadReceiptError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String receiptId) async {
    emit(ReadReceiptLoading());
    try {
      final item = await _repository.getReceiptById(receiptId);
      if (item == null) {
        emit(ReadReceiptError(ApiError(code: 'RECEIPT_NOT_FOUND')));
      } else {
        emit(ReadReceiptSuccess([item]));
      }
    } catch (error) {
      emit(ReadReceiptError(ApiError.fromException(error)));
    }
  }

  Future<void> getByDocNumber(String docNumber) async {
    emit(ReadReceiptLoading());
    try {
      final item = await _repository.getReceiptByDocNumber(docNumber);
      if (item == null) {
        emit(ReadReceiptError(ApiError(code: 'RECEIPT_NOT_FOUND')));
      } else {
        emit(ReadReceiptSuccess([item]));
      }
    } catch (error) {
      emit(ReadReceiptError(ApiError.fromException(error)));
    }
  }

  Future<void> getTotals({ReceiptQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      emit(ReadReceiptRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadReceiptLoading());
    }
    try {
      final totals = await _repository.getReceiptTotals(params: params);
      final items = currentState is ReadReceiptSuccess
          ? currentState.items
          : const <ReceiptInDb>[];
      emit(ReadReceiptSuccess(items, totals: totals));
    } catch (error) {
      emit(ReadReceiptError(ApiError.fromException(error)));
    }
  }

  Future<void> getTotalsByPaymentMethod({ReceiptQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      emit(ReadReceiptRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadReceiptLoading());
    }
    try {
      final paymentMethodTotals = await _repository
          .getReceiptTotalsByPaymentMethod(params: params);
      final items = currentState is ReadReceiptSuccess
          ? currentState.items
          : const <ReceiptInDb>[];
      emit(ReadReceiptSuccess(items, paymentMethodTotals: paymentMethodTotals));
    } catch (error) {
      emit(ReadReceiptError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<ReceiptInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markReceiptCreated(item);
      case RepoItemUpdated(:final item):
        markReceiptUpdated(item);
      case RepoItemDeleted(:final item):
        markReceiptDeleted(item);
    }
  }

  void markReceiptCreated(ReceiptInDb item) {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(
        ReadReceiptSuccess(
          items,
          newItems: newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: currentState.deletedItems,
          totals: currentState.totals,
          paymentMethodTotals: currentState.paymentMethodTotals,
        ),
      );
    }
  }

  void markReceiptUpdated(ReceiptInDb item) {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadReceiptSuccess(
          items,
          newItems: currentState.newItems,
          updatedItems: updatedItems,
          deletedItems: currentState.deletedItems,
          totals: currentState.totals,
          paymentMethodTotals: currentState.paymentMethodTotals,
        ),
      );
    }
  }

  void markReceiptDeleted(ReceiptInDb item) {
    final currentState = state;
    if (currentState is ReadReceiptSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadReceiptSuccess(
          currentState.items,
          newItems: currentState.newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: deletedItems,
          totals: currentState.totals,
          paymentMethodTotals: currentState.paymentMethodTotals,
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
