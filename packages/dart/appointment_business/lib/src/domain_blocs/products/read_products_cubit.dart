import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/product_model/product_model.dart';
import '../../domain/query_params/product_query_params.dart';
import '../../domain/repositories/products_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_products_state.dart';

class ReadProductCubit extends Cubit<ReadProductState> {
  ReadProductCubit(this._repository) : super(ReadProductInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final ProductsRepository _repository;
  StreamSubscription<RepoEvent<ProductInDb>>? _subscription;

  Future<void> getAll({ProductQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadProductSuccess) {
      emit(ReadProductRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadProductLoading());
    }
    try {
      final items = await _repository.getAllProducts(params: params);
      emit(ReadProductSuccess(items));
    } catch (error) {
      emit(ReadProductError(ApiError.fromException(error)));
    }
  }

  Future<void> search(
    String keyword, {
    String? productType,
    bool? onlyInventory,
  }) async {
    final currentState = state;
    if (currentState is ReadProductSuccess) {
      emit(ReadProductRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadProductLoading());
    }
    try {
      final items = await _repository.searchProducts(
        keyword,
        productType: productType,
        onlyInventory: onlyInventory,
      );
      emit(ReadProductSuccess(items));
    } catch (error) {
      emit(ReadProductError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String productId) async {
    emit(ReadProductLoading());
    try {
      final item = await _repository.getProductById(productId);
      if (item == null) {
        emit(ReadProductError(ApiError(code: 'PRODUCT_NOT_FOUND')));
      } else {
        emit(ReadProductSuccess([item]));
      }
    } catch (error) {
      emit(ReadProductError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<ProductInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markProductCreated(item);
      case RepoItemUpdated(:final item):
        markProductUpdated(item);
      case RepoItemDeleted(:final item):
        markProductDeleted(item);
    }
  }

  void markProductCreated(ProductInDb item) {
    final currentState = state;
    if (currentState is ReadProductSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadProductSuccess(items, newItems: newItems));
    }
  }

  void markProductUpdated(ProductInDb item) {
    final currentState = state;
    if (currentState is ReadProductSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadProductSuccess(items, updatedItems: updatedItems));
    }
  }

  void markProductDeleted(ProductInDb item) {
    final currentState = state;
    if (currentState is ReadProductSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(ReadProductSuccess(currentState.items, deletedItems: deletedItems));
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
