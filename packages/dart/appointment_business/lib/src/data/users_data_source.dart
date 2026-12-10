import '../domain/query_params/user_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class UsersDataSource with HttpService {
  UsersDataSource._();
  static final UsersDataSource instance = UsersDataSource._();
  factory UsersDataSource() {
    return instance;
  }

  static const _endpoint = '/users';

  Future<Map<String, dynamic>> createUser(Map<String, dynamic> user) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, user, headers: headers);
  }

  Future<Map<String, dynamic>> getAllUsers({UserQueryParams? params}) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getUserById(String userId) async {
    final uri = HttpTools.generateUri('$_endpoint/$userId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> searchUserByKeyword(String keyword) {
    return getAllUsers(params: UserQueryParams(search: keyword));
  }

  Future<Map<String, dynamic>?> updateUserById(
    String userId,
    Map<String, dynamic> user,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$userId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: user, headers: headers);
  }

  Future<Map<String, dynamic>?> deleteUserById(String userId) async {
    final uri = HttpTools.generateUri('$_endpoint/$userId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
