import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/devolution_model/devolution_model.dart';
import '../../domain/query_params/devolution_query_params.dart';
import '../../domain/repositories/devolutions_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_devolutions_state.dart';

class ReadDevolutionCubit extends Cubit<ReadDevolutionState> {
  ReadDevolutionCubit(this._repository) : super(ReadDevolutionInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final DevolutionsRepository _repository;
  StreamSubscription<RepoEvent<DevolutionInDb>>? _subscription;

  Future<void> getAll({DevolutionQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadDevolutionSuccess) {
      emit(ReadDevolutionRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadDevolutionLoading());
    }
    try {
      final items = await _repository.getAllDevolutions(params: params);
      emit(ReadDevolutionSuccess(items));
    } catch (error) {
      emit(ReadDevolutionError(ApiError.fromException(error)));
    }
  }

  Future<void> getByInvoice(String invoiceId, {int? limit, int? offset}) async {
    final currentState = state;
    if (currentState is ReadDevolutionSuccess) {
      emit(ReadDevolutionRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadDevolutionLoading());
    }
    try {
      final items = await _repository.getDevolutionsByInvoice(
        invoiceId,
        limit: limit,
        offset: offset,
      );
      emit(ReadDevolutionSuccess(items));
    } catch (error) {
      emit(ReadDevolutionError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String devolutionId) async {
    emit(ReadDevolutionLoading());
    try {
      final item = await _repository.getDevolutionById(devolutionId);
      if (item == null) {
        emit(ReadDevolutionError(ApiError(code: 'DEVOLUTION_NOT_FOUND')));
      } else {
        emit(ReadDevolutionSuccess([item]));
      }
    } catch (error) {
      emit(ReadDevolutionError(ApiError.fromException(error)));
    }
  }

  Future<void> getByDocNumber(String docNumber) async {
    emit(ReadDevolutionLoading());
    try {
      final item = await _repository.getDevolutionByDocNumber(docNumber);
      if (item == null) {
        emit(ReadDevolutionError(ApiError(code: 'DEVOLUTION_NOT_FOUND')));
      } else {
        emit(ReadDevolutionSuccess([item]));
      }
    } catch (error) {
      emit(ReadDevolutionError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<DevolutionInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markDevolutionCreated(item);
      case RepoItemUpdated(:final item):
        markDevolutionUpdated(item);
      case RepoItemDeleted(:final item):
        markDevolutionDeleted(item);
    }
  }

  void markDevolutionCreated(DevolutionInDb item) {
    final currentState = state;
    if (currentState is ReadDevolutionSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadDevolutionSuccess(items, newItems: newItems));
    }
  }

  void markDevolutionUpdated(DevolutionInDb item) {
    final currentState = state;
    if (currentState is ReadDevolutionSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadDevolutionSuccess(items, updatedItems: updatedItems));
    }
  }

  void markDevolutionDeleted(DevolutionInDb item) {
    final currentState = state;
    if (currentState is ReadDevolutionSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadDevolutionSuccess(currentState.items, deletedItems: deletedItems),
      );
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
