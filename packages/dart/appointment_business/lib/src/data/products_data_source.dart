import '../domain/query_params/product_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class ProductsDataSource with HttpService {
  ProductsDataSource._();
  static final ProductsDataSource instance = ProductsDataSource._();
  factory ProductsDataSource() {
    return instance;
  }

  static const _endpoint = '/products';

  Future<Map<String, dynamic>> createProduct(
    Map<String, dynamic> product,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, product, headers: headers);
  }

  Future<Map<String, dynamic>> getAllProducts({
    ProductQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> searchProducts(
    String keyword, {
    String? productType,
    bool? onlyInventory,
  }) async {
    final params = ProductQueryParams(
      productType: productType,
      onlyInventory: onlyInventory,
    );
    final uri = HttpTools.generateUri(
      '$_endpoint/search/${Uri.encodeComponent(keyword)}',
      queryParameters: params.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getProductsByIds(List<String> ids) async {
    final uri = HttpTools.generateUri('$_endpoint/by-ids');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, {'productIds': ids}, headers: headers);
  }

  Future<Map<String, dynamic>?> getProductById(String productId) async {
    final uri = HttpTools.generateUri('$_endpoint/$productId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> updateProductById(
    String productId,
    Map<String, dynamic> product,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$productId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: product, headers: headers);
  }

  Future<Map<String, dynamic>> adjustStock(String productId, int delta) async {
    final uri = HttpTools.generateUri('$_endpoint/$productId/stock');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: {'delta': delta}, headers: headers);
  }

  Future<Map<String, dynamic>?> deleteProductById(String productId) async {
    final uri = HttpTools.generateUri('$_endpoint/$productId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
