import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/invoice_cancellation_request_model/invoice_cancellation_request_model.dart';
import '../../domain/query_params/invoice_cancellation_request_query_params.dart';
import '../../domain/repositories/invoice_cancellation_requests_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_invoice_cancellation_requests_state.dart';

class ReadInvoiceCancellationRequestCubit
    extends Cubit<ReadInvoiceCancellationRequestState> {
  ReadInvoiceCancellationRequestCubit(this._repository)
    : super(ReadInvoiceCancellationRequestInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final InvoiceCancellationRequestsRepository _repository;
  StreamSubscription<RepoEvent<InvoiceCancellationRequestInDb>>? _subscription;

  Future<void> getAll({InvoiceCancellationRequestQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadInvoiceCancellationRequestSuccess) {
      emit(ReadInvoiceCancellationRequestRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadInvoiceCancellationRequestLoading());
    }
    try {
      final items = await _repository.getAllInvoiceCancellationRequests(
        params: params,
      );
      emit(ReadInvoiceCancellationRequestSuccess(items));
    } catch (error) {
      emit(ReadInvoiceCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String requestId) async {
    emit(ReadInvoiceCancellationRequestLoading());
    try {
      final item = await _repository.getInvoiceCancellationRequestById(
        requestId,
      );
      if (item == null) {
        emit(
          ReadInvoiceCancellationRequestError(
            const ApiError(code: 'CANCELLATION_REQUEST_NOT_FOUND'),
          ),
        );
      } else {
        emit(ReadInvoiceCancellationRequestSuccess([item]));
      }
    } catch (error) {
      emit(ReadInvoiceCancellationRequestError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<InvoiceCancellationRequestInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markInvoiceCancellationRequestCreated(item);
      case RepoItemUpdated(:final item):
        markInvoiceCancellationRequestUpdated(item);
      case RepoItemDeleted(:final item):
        markInvoiceCancellationRequestDeleted(item);
    }
  }

  void markInvoiceCancellationRequestCreated(
    InvoiceCancellationRequestInDb item,
  ) {
    final currentState = state;
    if (currentState is ReadInvoiceCancellationRequestSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadInvoiceCancellationRequestSuccess(items, newItems: newItems));
    }
  }

  void markInvoiceCancellationRequestUpdated(
    InvoiceCancellationRequestInDb item,
  ) {
    final currentState = state;
    if (currentState is ReadInvoiceCancellationRequestSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadInvoiceCancellationRequestSuccess(
          items,
          updatedItems: updatedItems,
        ),
      );
    }
  }

  void markInvoiceCancellationRequestDeleted(
    InvoiceCancellationRequestInDb item,
  ) {
    final currentState = state;
    if (currentState is ReadInvoiceCancellationRequestSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadInvoiceCancellationRequestSuccess(
          currentState.items,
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
