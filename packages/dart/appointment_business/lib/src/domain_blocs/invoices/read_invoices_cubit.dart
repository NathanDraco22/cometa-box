import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/invoice_model/invoice_model.dart';
import '../../domain/query_params/invoice_query_params.dart';
import '../../domain/repositories/invoices_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_invoices_state.dart';

class ReadInvoiceCubit extends Cubit<ReadInvoiceState> {
  ReadInvoiceCubit(this._repository) : super(ReadInvoiceInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final InvoicesRepository _repository;
  StreamSubscription<RepoEvent<InvoiceInDb>>? _subscription;

  Future<void> getAll({InvoiceQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadInvoiceSuccess) {
      emit(ReadInvoiceRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadInvoiceLoading());
    }
    try {
      final items = await _repository.getAllInvoices(params: params);
      emit(ReadInvoiceSuccess(items));
    } catch (error) {
      emit(ReadInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> getByClient(String clientId, {int? limit, int? offset}) async {
    final currentState = state;
    if (currentState is ReadInvoiceSuccess) {
      emit(ReadInvoiceRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadInvoiceLoading());
    }
    try {
      final items = await _repository.getInvoicesByClient(
        clientId,
        limit: limit,
        offset: offset,
      );
      emit(ReadInvoiceSuccess(items));
    } catch (error) {
      emit(ReadInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> getPendingByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    final currentState = state;
    if (currentState is ReadInvoiceSuccess) {
      emit(ReadInvoiceRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadInvoiceLoading());
    }
    try {
      final items = await _repository.getPendingInvoicesByClient(
        clientId,
        limit: limit,
        offset: offset,
      );
      emit(ReadInvoiceSuccess(items));
    } catch (error) {
      emit(ReadInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String invoiceId) async {
    emit(ReadInvoiceLoading());
    try {
      final item = await _repository.getInvoiceById(invoiceId);
      if (item == null) {
        emit(ReadInvoiceError(ApiError(code: 'INVOICE_NOT_FOUND')));
      } else {
        emit(ReadInvoiceSuccess([item]));
      }
    } catch (error) {
      emit(ReadInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> getByDocNumber(String docNumber) async {
    emit(ReadInvoiceLoading());
    try {
      final item = await _repository.getInvoiceByDocNumber(docNumber);
      if (item == null) {
        emit(ReadInvoiceError(ApiError(code: 'INVOICE_NOT_FOUND')));
      } else {
        emit(ReadInvoiceSuccess([item]));
      }
    } catch (error) {
      emit(ReadInvoiceError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<InvoiceInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markInvoiceCreated(item);
      case RepoItemUpdated(:final item):
        markInvoiceUpdated(item);
      case RepoItemDeleted(:final item):
        markInvoiceDeleted(item);
    }
  }

  void markInvoiceCreated(InvoiceInDb item) {
    final currentState = state;
    if (currentState is ReadInvoiceSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadInvoiceSuccess(items, newItems: newItems));
    }
  }

  void markInvoiceUpdated(InvoiceInDb item) {
    final currentState = state;
    if (currentState is ReadInvoiceSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadInvoiceSuccess(items, updatedItems: updatedItems));
    }
  }

  void markInvoiceDeleted(InvoiceInDb item) {
    final currentState = state;
    if (currentState is ReadInvoiceSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(ReadInvoiceSuccess(currentState.items, deletedItems: deletedItems));
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
