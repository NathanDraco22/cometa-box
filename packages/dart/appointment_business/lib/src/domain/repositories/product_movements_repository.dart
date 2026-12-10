import '../../data/product_movements_data_source.dart';
import '../../domain/models/product_movement_model/product_movement_model.dart';
import '../../domain/query_params/product_movement_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class ProductMovementsRepository with ReactiveRepository<ProductMovementInDb> {
  final ProductMovementsDataSource productMovementsDataSource;

  ProductMovementsRepository(this.productMovementsDataSource);

  Future<List<ProductMovementInDb>> getAllProductMovements({
    ProductMovementQueryParams? params,
  }) async {
    final results = await productMovementsDataSource.getAllProductMovements(
      params: params,
    );
    final response = ListResponse<ProductMovementInDb>.fromJson(
      results,
      ProductMovementInDb.fromJson,
    );

    return response.data;
  }

  Future<List<ProductMovementInDb>> getProductMovementsByProduct(
    String productId, {
    ProductMovementQueryParams? params,
  }) async {
    final results = await productMovementsDataSource
        .getProductMovementsByProduct(productId, params: params);
    final response = ListResponse<ProductMovementInDb>.fromJson(
      results,
      ProductMovementInDb.fromJson,
    );

    return response.data;
  }

  Future<ProductMovementInDb?> getProductMovementById(
    String productMovementId,
  ) async {
    final result = await productMovementsDataSource.getProductMovementById(
      productMovementId,
    );
    if (result == null) return null;
    return ProductMovementInDb.fromJson(result);
  }
}
