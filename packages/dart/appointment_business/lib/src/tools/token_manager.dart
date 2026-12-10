/// Almacén en memoria de los tokens de sesión del cliente.
///
/// La app (Etapa 2) decide si persiste los tokens; este gestor solo mantiene
/// el estado vivo durante la ejecución del proceso.
class TokenManager {
  TokenManager._();

  static final TokenManager instance = TokenManager._();

  String? _accessToken;
  String? _refreshToken;

  String? get accessToken => _accessToken;
  String? get refreshToken => _refreshToken;

  bool get hasSession => _accessToken != null && _accessToken!.isNotEmpty;

  void setTokens({required String accessToken, required String refreshToken}) {
    _accessToken = accessToken;
    _refreshToken = refreshToken;
  }

  void clear() {
    _accessToken = null;
    _refreshToken = null;
  }
}
