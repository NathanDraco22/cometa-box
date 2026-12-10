part of 'write_products_cubit.dart';

sealed class WriteProductState {}

final class WriteProductInitial extends WriteProductState {}

final class WritingProduct extends WriteProductState {}

class WriteProductSuccess extends WriteProductState {
  final ProductInDb item;
  WriteProductSuccess(this.item);
}

final class ProductCreated extends WriteProductSuccess {
  ProductCreated(super.item);
}

final class ProductUpdated extends WriteProductSuccess {
  ProductUpdated(super.item);
}

final class ProductDeleted extends WriteProductSuccess {
  ProductDeleted(super.item);
}

final class WriteProductError extends WriteProductState with ErrorMessageMixin {
  WriteProductError(this.error);

  @override
  final ApiError error;
}
