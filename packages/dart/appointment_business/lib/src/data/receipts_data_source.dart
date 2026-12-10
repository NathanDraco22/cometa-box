import '../domain/query_params/receipt_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class ReceiptsDataSource with HttpService {
  ReceiptsDataSource._();
  static final ReceiptsDataSource instance = ReceiptsDataSource._();
  factory ReceiptsDataSource() {
    return instance;
  }

  static const _endpoint = '/receipts';

  Future<Map<String, dynamic>> createReceipt(
    Map<String, dynamic> receipt,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(
      uri,
      HttpTools.withActiveBranch(receipt),
      headers: headers,
    );
  }

  Future<Map<String, dynamic>> getAllReceipts({
    ReceiptQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getReceiptsByInvoice(
    String invoiceId, {
    int? limit,
    int? offset,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/invoice/${Uri.encodeComponent(invoiceId)}',
      queryParameters: _paginationParams(limit: limit, offset: offset),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getReceiptTotals({
    ReceiptQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/totals',
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getReceiptTotalsByPaymentMethod({
    ReceiptQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/totals/by-payment-method',
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getReceiptByDocNumber(String docNumber) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/doc/${Uri.encodeComponent(docNumber)}',
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getReceiptById(String receiptId) async {
    final uri = HttpTools.generateUri('$_endpoint/$receiptId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> cancelReceipt(
    String receiptId, {
    String? reason,
  }) async {
    final uri = HttpTools.generateUri('$_endpoint/$receiptId/cancel');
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
