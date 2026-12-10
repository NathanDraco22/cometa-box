part of 'read_products_cubit.dart';

sealed class ReadProductState {}

final class ReadProductInitial extends ReadProductState {}

final class ReadProductLoading extends ReadProductState {}

class ReadProductSuccess extends ReadProductState {
  final List<ProductInDb> items;
  List<ProductInDb> newItems;
  List<ProductInDb> updatedItems;
  List<ProductInDb> deletedItems;

  ReadProductSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadProductRefreshing extends ReadProductSuccess {
  ReadProductRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadProductRefreshing.fromSuccess(ReadProductSuccess success) =>
      ReadProductRefreshing(
        success.items,
        newItems: success.newItems,
        updatedItems: success.updatedItems,
        deletedItems: success.deletedItems,
      );
}

final class ReadProductError extends ReadProductState with ErrorMessageMixin {
  ReadProductError(this.error);

  @override
  final ApiError error;
}
