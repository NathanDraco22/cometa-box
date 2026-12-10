import '../domain/query_params/product_movement_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class ProductMovementsDataSource with HttpService {
  ProductMovementsDataSource._();
  static final ProductMovementsDataSource instance =
      ProductMovementsDataSource._();
  factory ProductMovementsDataSource() {
    return instance;
  }

  static const _endpoint = '/product-movements';

  Future<Map<String, dynamic>> getAllProductMovements({
    ProductMovementQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getProductMovementsByProduct(
    String productId, {
    ProductMovementQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/product/${Uri.encodeComponent(productId)}',
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getProductMovementById(
    String productMovementId,
  ) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/${Uri.encodeComponent(productMovementId)}',
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }
}
