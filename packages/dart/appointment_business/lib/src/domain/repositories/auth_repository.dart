import '../../data/auth_data_source.dart';
import '../../domain/models/auth/auth_models.dart';
import '../../tools/token_manager.dart';

class AuthRepository {
  final AuthDataSource authDataSource;

  AuthRepository(this.authDataSource);

  bool get hasSession => TokenManager.instance.hasSession;

  Future<LoginResponse> login(LoginAttempt attempt) async {
    final result = await authDataSource.login(attempt);
    final response = LoginResponse.fromJson(result);
    TokenManager.instance.setTokens(
      accessToken: response.token,
      refreshToken: response.refreshToken,
    );
    return response;
  }

  Future<RefreshTokenResponse> refreshToken({String? refreshToken}) async {
    final currentRefreshToken =
        refreshToken ?? TokenManager.instance.refreshToken;
    if (currentRefreshToken == null || currentRefreshToken.isEmpty) {
      throw ArgumentError('No hay refresh token disponible.');
    }

    final result = await authDataSource.refreshToken(
      RefreshTokenRequest(refreshToken: currentRefreshToken),
    );
    final response = RefreshTokenResponse.fromJson(result);
    TokenManager.instance.setTokens(
      accessToken: response.token,
      refreshToken: response.refreshToken,
    );
    return response;
  }

  Future<CheckUserResponse> checkUser(String token) async {
    final result = await authDataSource.checkUser(
      CheckUserRequest(token: token),
    );
    return CheckUserResponse.fromJson(result);
  }

  void logout() => TokenManager.instance.clear();
}
