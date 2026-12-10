part of 'read_product_movements_cubit.dart';

sealed class ReadProductMovementState {}

final class ReadProductMovementInitial extends ReadProductMovementState {}

final class ReadProductMovementLoading extends ReadProductMovementState {}

class ReadProductMovementSuccess extends ReadProductMovementState {
  final List<ProductMovementInDb> items;
  List<ProductMovementInDb> newItems;
  List<ProductMovementInDb> updatedItems;
  List<ProductMovementInDb> deletedItems;

  ReadProductMovementSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadProductMovementRefreshing extends ReadProductMovementSuccess {
  ReadProductMovementRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadProductMovementRefreshing.fromSuccess(
    ReadProductMovementSuccess success,
  ) => ReadProductMovementRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
  );
}

final class ReadProductMovementError extends ReadProductMovementState
    with ErrorMessageMixin {
  ReadProductMovementError(this.error);

  @override
  final ApiError error;
}
