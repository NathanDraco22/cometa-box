import '../domain/query_params/receipt_cancellation_request_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class ReceiptCancellationRequestsDataSource with HttpService {
  ReceiptCancellationRequestsDataSource._();
  static final ReceiptCancellationRequestsDataSource instance =
      ReceiptCancellationRequestsDataSource._();
  factory ReceiptCancellationRequestsDataSource() {
    return instance;
  }

  static const _endpoint = '/receipt-cancellation-requests';

  Future<Map<String, dynamic>> createReceiptCancellationRequest(
    Map<String, dynamic> data,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, HttpTools.withActiveBranch(data), headers: headers);
  }

  Future<Map<String, dynamic>> getAllReceiptCancellationRequests({
    ReceiptCancellationRequestQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> pendingCount({String? branchId}) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/pending/count',
      queryParameters: branchId != null ? {'branchId': branchId} : null,
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getReceiptCancellationRequestById(
    String id,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$id');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> approve(
    String id,
    Map<String, dynamic> data,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$id/approve');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, data, headers: headers);
  }

  Future<Map<String, dynamic>> reject(
    String id,
    Map<String, dynamic> data,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$id/reject');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, data, headers: headers);
  }

  Future<Map<String, dynamic>> cancel(String id) async {
    final uri = HttpTools.generateUri('$_endpoint/$id/cancel');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, const {}, headers: headers);
  }
}
