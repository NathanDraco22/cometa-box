import '../domain/query_params/devolution_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class DevolutionsDataSource with HttpService {
  DevolutionsDataSource._();
  static final DevolutionsDataSource instance = DevolutionsDataSource._();
  factory DevolutionsDataSource() {
    return instance;
  }

  static const _endpoint = '/devolutions';

  Future<Map<String, dynamic>> createDevolution(
    Map<String, dynamic> devolution,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(
      uri,
      HttpTools.withActiveBranch(devolution),
      headers: headers,
    );
  }

  Future<Map<String, dynamic>> getAllDevolutions({
    DevolutionQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getDevolutionsByInvoice(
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

  Future<Map<String, dynamic>?> getDevolutionByDocNumber(
    String docNumber,
  ) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/doc/${Uri.encodeComponent(docNumber)}',
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getDevolutionById(String devolutionId) async {
    final uri = HttpTools.generateUri('$_endpoint/$devolutionId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> updateDevolutionById(
    String devolutionId,
    Map<String, dynamic> devolution,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$devolutionId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: devolution, headers: headers);
  }

  Future<Map<String, dynamic>?> updateDevolution(
    String devolutionId,
    Map<String, dynamic> devolution,
  ) {
    return updateDevolutionById(devolutionId, devolution);
  }

  Future<Map<String, dynamic>> completeDevolution(String devolutionId) async {
    final uri = HttpTools.generateUri('$_endpoint/$devolutionId/complete');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, const {}, headers: headers);
  }

  Future<Map<String, dynamic>> cancelDevolution(
    String devolutionId, {
    String? reason,
  }) async {
    final uri = HttpTools.generateUri('$_endpoint/$devolutionId/cancel');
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
