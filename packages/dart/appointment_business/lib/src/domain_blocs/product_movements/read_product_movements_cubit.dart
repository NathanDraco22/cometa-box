import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/product_movement_model/product_movement_model.dart';
import '../../domain/query_params/product_movement_query_params.dart';
import '../../domain/repositories/product_movements_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_product_movements_state.dart';

class ReadProductMovementCubit extends Cubit<ReadProductMovementState> {
  ReadProductMovementCubit(this._repository)
    : super(ReadProductMovementInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final ProductMovementsRepository _repository;
  StreamSubscription<RepoEvent<ProductMovementInDb>>? _subscription;

  Future<void> getAll({ProductMovementQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadProductMovementSuccess) {
      emit(ReadProductMovementRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadProductMovementLoading());
    }
    try {
      final items = await _repository.getAllProductMovements(params: params);
      emit(ReadProductMovementSuccess(items));
    } catch (error) {
      emit(ReadProductMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> getByProduct(
    String productId, {
    ProductMovementQueryParams? params,
  }) async {
    final currentState = state;
    if (currentState is ReadProductMovementSuccess) {
      emit(ReadProductMovementRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadProductMovementLoading());
    }
    try {
      final items = await _repository.getProductMovementsByProduct(
        productId,
        params: params,
      );
      emit(ReadProductMovementSuccess(items));
    } catch (error) {
      emit(ReadProductMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String productMovementId) async {
    emit(ReadProductMovementLoading());
    try {
      final item = await _repository.getProductMovementById(productMovementId);
      if (item == null) {
        emit(
          ReadProductMovementError(
            ApiError(code: 'PRODUCT_MOVEMENT_NOT_FOUND'),
          ),
        );
      } else {
        emit(ReadProductMovementSuccess([item]));
      }
    } catch (error) {
      emit(ReadProductMovementError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<ProductMovementInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markProductMovementCreated(item);
      case RepoItemUpdated(:final item):
        markProductMovementUpdated(item);
      case RepoItemDeleted(:final item):
        markProductMovementDeleted(item);
    }
  }

  void markProductMovementCreated(ProductMovementInDb item) {
    final currentState = state;
    if (currentState is ReadProductMovementSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(
        ReadProductMovementSuccess(
          items,
          newItems: newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: currentState.deletedItems,
        ),
      );
    }
  }

  void markProductMovementUpdated(ProductMovementInDb item) {
    final currentState = state;
    if (currentState is ReadProductMovementSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadProductMovementSuccess(
          items,
          newItems: currentState.newItems,
          updatedItems: updatedItems,
          deletedItems: currentState.deletedItems,
        ),
      );
    }
  }

  void markProductMovementDeleted(ProductMovementInDb item) {
    final currentState = state;
    if (currentState is ReadProductMovementSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadProductMovementSuccess(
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
