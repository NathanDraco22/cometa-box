import '../domain/query_params/invoice_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class InvoicesDataSource with HttpService {
  InvoicesDataSource._();
  static final InvoicesDataSource instance = InvoicesDataSource._();
  factory InvoicesDataSource() {
    return instance;
  }

  static const _endpoint = '/invoices';

  Future<Map<String, dynamic>> createInvoice(
    Map<String, dynamic> invoice,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(
      uri,
      HttpTools.withActiveBranch(invoice),
      headers: headers,
    );
  }

  Future<Map<String, dynamic>> getAllInvoices({
    InvoiceQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getInvoiceTotals({
    InvoiceQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/totals',
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getInvoiceTotalsByPaymentType({
    InvoiceQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/totals/by-payment-type',
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getProductSales() async {
    final uri = HttpTools.generateUri('$_endpoint/product-sales');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getInvoicesByProduct(
    String productId, {
    int? limit,
    int? offset,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/by-product/${Uri.encodeComponent(productId)}',
      queryParameters: _paginationParams(limit: limit, offset: offset),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getProductSalesTotal(String productId) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/by-product/${Uri.encodeComponent(productId)}/totals',
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getInvoiceById(String invoiceId) async {
    final uri = HttpTools.generateUri('$_endpoint/$invoiceId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getInvoiceByDocNumber(String docNumber) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/doc/${Uri.encodeComponent(docNumber)}',
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/client/${Uri.encodeComponent(clientId)}',
      queryParameters: _paginationParams(limit: limit, offset: offset),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getPendingInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/pending/${Uri.encodeComponent(clientId)}',
      queryParameters: _paginationParams(limit: limit, offset: offset),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> updateInvoiceById(
    String invoiceId,
    Map<String, dynamic> invoice,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$invoiceId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: invoice, headers: headers);
  }

  Future<Map<String, dynamic>> completeInvoice(String invoiceId) async {
    final uri = HttpTools.generateUri('$_endpoint/$invoiceId/complete');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, const {}, headers: headers);
  }

  Future<Map<String, dynamic>> cancelInvoice(
    String invoiceId, {
    String? reason,
  }) async {
    final uri = HttpTools.generateUri('$_endpoint/$invoiceId/cancel');
    final headers = HttpTools.generateAuthHeaders();
    final body = <String, dynamic>{'reason': ?reason};
    return postQuery(uri, body, headers: headers);
  }

  Map<String, String> _paginationParams({int? limit, int? offset}) {
    return <String, String>{
      if (limit != null) 'limit': limit.toString(),
      if (offset != null) 'offset': offset.toString(),
    };
  }
}
