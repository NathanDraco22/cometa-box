import '../domain/query_params/cash_movement_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class CashMovementsDataSource with HttpService {
  CashMovementsDataSource._();
  static final CashMovementsDataSource instance = CashMovementsDataSource._();
  factory CashMovementsDataSource() {
    return instance;
  }

  static const _endpoint = '/cash-movements';

  Future<Map<String, dynamic>> createCashMovement(
    Map<String, dynamic> cashMovement,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(
      uri,
      HttpTools.withActiveBranch(cashMovement),
      headers: headers,
    );
  }

  Future<Map<String, dynamic>> getAllCashMovements({
    CashMovementQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> getCashMovementTotals({
    CashMovementQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/totals',
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getCashMovementByDocNumber(
    String docNumber,
  ) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/doc/${Uri.encodeComponent(docNumber)}',
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getCashMovementById(
    String cashMovementId,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$cashMovementId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> updateCashMovement(
    String cashMovementId,
    Map<String, dynamic> body,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$cashMovementId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: body, headers: headers);
  }

  Future<Map<String, dynamic>> deleteCashMovement(String cashMovementId) async {
    final uri = HttpTools.generateUri('$_endpoint/$cashMovementId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
