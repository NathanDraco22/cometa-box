import '../../data/products_data_source.dart';
import '../../domain/models/product_model/product_model.dart';
import '../../domain/query_params/product_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class ProductsRepository with ReactiveRepository<ProductInDb> {
  final ProductsDataSource productsDataSource;

  ProductsRepository(this.productsDataSource);

  Future<ProductInDb> createProduct(CreateProduct createProduct) async {
    final result = await productsDataSource.createProduct(
      createProduct.toJson(),
    );
    final newProduct = ProductInDb.fromJson(result);
    notifyItemCreated(newProduct);
    return newProduct;
  }

  Future<List<ProductInDb>> getAllProducts({ProductQueryParams? params}) async {
    final results = await productsDataSource.getAllProducts(params: params);
    final response = ListResponse<ProductInDb>.fromJson(
      results,
      ProductInDb.fromJson,
    );

    return response.data;
  }

  Future<List<ProductInDb>> searchProducts(
    String keyword, {
    String? productType,
    bool? onlyInventory,
  }) async {
    final result = await productsDataSource.searchProducts(
      keyword,
      productType: productType,
      onlyInventory: onlyInventory,
    );
    final response = ListResponse<ProductInDb>.fromJson(
      result,
      ProductInDb.fromJson,
    );
    return response.data;
  }

  Future<List<ProductInDb>> getProductsByIds(List<String> ids) async {
    final result = await productsDataSource.getProductsByIds(ids);
    final response = ListResponse<ProductInDb>.fromJson(
      result,
      ProductInDb.fromJson,
    );
    return response.data;
  }

  Future<ProductInDb?> getProductById(String productId) async {
    final result = await productsDataSource.getProductById(productId);
    if (result == null) return null;
    return ProductInDb.fromJson(result);
  }

  Future<ProductInDb?> updateProductById(
    String productId,
    UpdateProduct product,
  ) async {
    final result = await productsDataSource.updateProductById(
      productId,
      product.toJson(),
    );
    if (result == null) return null;

    final updatedProduct = ProductInDb.fromJson(result);
    notifyItemUpdated(updatedProduct);
    return updatedProduct;
  }

  Future<ProductInDb> adjustStock(String productId, int delta) async {
    final result = await productsDataSource.adjustStock(productId, delta);
    final updatedProduct = ProductInDb.fromJson(result);
    notifyItemUpdated(updatedProduct);
    return updatedProduct;
  }

  Future<ProductInDb?> deleteProductById(String productId) async {
    final result = await productsDataSource.deleteProductById(productId);
    if (result == null) return null;

    final deletedProduct = ProductInDb.fromJson(result);
    notifyItemDeleted(deletedProduct);
    return deletedProduct;
  }
}
