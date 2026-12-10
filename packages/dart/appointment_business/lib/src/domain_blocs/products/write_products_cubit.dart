import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/product_model/product_model.dart';
import '../../domain/repositories/products_repository.dart';

part 'write_products_state.dart';

class WriteProductCubit extends Cubit<WriteProductState> {
  WriteProductCubit(this._repository) : super(WriteProductInitial());

  final ProductsRepository _repository;

  Future<void> create(CreateProduct createProduct) async {
    emit(WritingProduct());
    try {
      final item = await _repository.createProduct(createProduct);
      emit(ProductCreated(item));
      emit(WriteProductInitial());
    } catch (error) {
      emit(WriteProductError(ApiError.fromException(error)));
    }
  }

  Future<void> update(String productId, UpdateProduct product) async {
    emit(WritingProduct());
    try {
      final item = await _repository.updateProductById(productId, product);
      if (item == null) {
        emit(WriteProductError(ApiError(code: 'PRODUCT_NOT_FOUND')));
      } else {
        emit(ProductUpdated(item));
        emit(WriteProductInitial());
      }
    } catch (error) {
      emit(WriteProductError(ApiError.fromException(error)));
    }
  }

  Future<void> adjustStock(String productId, int delta) async {
    emit(WritingProduct());
    try {
      final item = await _repository.adjustStock(productId, delta);
      emit(ProductUpdated(item));
      emit(WriteProductInitial());
    } catch (error) {
      emit(WriteProductError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String productId) async {
    emit(WritingProduct());
    try {
      final item = await _repository.deleteProductById(productId);
      if (item == null) {
        emit(WriteProductError(ApiError(code: 'PRODUCT_NOT_FOUND')));
      } else {
        emit(ProductDeleted(item));
        emit(WriteProductInitial());
      }
    } catch (error) {
      emit(WriteProductError(ApiError.fromException(error)));
    }
  }
}
