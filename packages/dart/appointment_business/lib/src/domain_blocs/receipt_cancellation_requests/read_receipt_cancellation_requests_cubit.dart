import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/receipt_cancellation_request_model/receipt_cancellation_request_model.dart';
import '../../domain/query_params/receipt_cancellation_request_query_params.dart';
import '../../domain/repositories/receipt_cancellation_requests_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_receipt_cancellation_requests_state.dart';

class ReadReceiptCancellationRequestCubit
    extends Cubit<ReadReceiptCancellationRequestState> {
  ReadReceiptCancellationRequestCubit(this._repository)
    : super(ReadReceiptCancellationRequestInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final ReceiptCancellationRequestsRepository _repository;
  StreamSubscription<RepoEvent<ReceiptCancellationRequestInDb>>? _subscription;

  Future<void> getAll({ReceiptCancellationRequestQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadReceiptCancellationRequestSuccess) {
      emit(ReadReceiptCancellationRequestRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadReceiptCancellationRequestLoading());
    }
    try {
      final items = await _repository.getAllReceiptCancellationRequests(
        params: params,
      );
      emit(ReadReceiptCancellationRequestSuccess(items));
    } catch (error) {
      emit(ReadReceiptCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String requestId) async {
    emit(ReadReceiptCancellationRequestLoading());
    try {
      final item = await _repository.getReceiptCancellationRequestById(
        requestId,
      );
      if (item == null) {
        emit(
          ReadReceiptCancellationRequestError(
            const ApiError(code: 'CANCELLATION_REQUEST_NOT_FOUND'),
          ),
        );
      } else {
        emit(ReadReceiptCancellationRequestSuccess([item]));
      }
    } catch (error) {
      emit(ReadReceiptCancellationRequestError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<ReceiptCancellationRequestInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markReceiptCancellationRequestCreated(item);
      case RepoItemUpdated(:final item):
        markReceiptCancellationRequestUpdated(item);
      case RepoItemDeleted(:final item):
        markReceiptCancellationRequestDeleted(item);
    }
  }

  void markReceiptCancellationRequestCreated(
    ReceiptCancellationRequestInDb item,
  ) {
    final currentState = state;
    if (currentState is ReadReceiptCancellationRequestSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadReceiptCancellationRequestSuccess(items, newItems: newItems));
    }
  }

  void markReceiptCancellationRequestUpdated(
    ReceiptCancellationRequestInDb item,
  ) {
    final currentState = state;
    if (currentState is ReadReceiptCancellationRequestSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadReceiptCancellationRequestSuccess(
          items,
          updatedItems: updatedItems,
        ),
      );
    }
  }

  void markReceiptCancellationRequestDeleted(
    ReceiptCancellationRequestInDb item,
  ) {
    final currentState = state;
    if (currentState is ReadReceiptCancellationRequestSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadReceiptCancellationRequestSuccess(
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
