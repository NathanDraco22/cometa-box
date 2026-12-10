import '../domain/models/auth/auth_models.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class AuthDataSource with HttpService {
  AuthDataSource._();
  static final AuthDataSource instance = AuthDataSource._();
  factory AuthDataSource() {
    return instance;
  }

  static const _endpoint = '/auths';

  Future<Map<String, dynamic>> login(LoginAttempt attempt) async {
    final uri = HttpTools.generateUri('$_endpoint/login');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, attempt.toJson(), headers: headers);
  }

  Future<Map<String, dynamic>> refreshToken(RefreshTokenRequest request) async {
    final uri = HttpTools.generateUri('$_endpoint/refresh-token');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, request.toJson(), headers: headers);
  }

  Future<Map<String, dynamic>> checkUser(CheckUserRequest request) async {
    final uri = HttpTools.generateUri('$_endpoint/check-user');
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, request.toJson(), headers: headers);
  }
}
