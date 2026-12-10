import '../domain/query_params/client_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class ClientsDataSource with HttpService {
  ClientsDataSource._();
  static final ClientsDataSource instance = ClientsDataSource._();
  factory ClientsDataSource() {
    return instance;
  }

  static const _endpoint = '/clients';

  Future<Map<String, dynamic>> createClient(Map<String, dynamic> client) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, client, headers: headers);
  }

  Future<Map<String, dynamic>> getAllClients({
    ClientQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getClientById(String clientId) async {
    final uri = HttpTools.generateUri('$_endpoint/$clientId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> searchClientByKeyword(String keyword) {
    return getAllClients(params: ClientQueryParams(search: keyword));
  }

  Future<Map<String, dynamic>?> updateClientById(
    String clientId,
    Map<String, dynamic> client,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$clientId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: client, headers: headers);
  }

  Future<Map<String, dynamic>?> deleteClientById(String clientId) async {
    final uri = HttpTools.generateUri('$_endpoint/$clientId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
