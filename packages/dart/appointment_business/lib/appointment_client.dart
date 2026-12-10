import 'appointment_client_config.dart';
import 'src/tools/token_manager.dart';

/// Punto único de configuración del paquete de negocio.
///
/// Expone la configuración de la API y delega el ciclo de vida de los tokens
/// en [TokenManager].
class AppointmentClient {
  AppointmentClient._();

  static final AppointmentClient instance = AppointmentClient._();

  AppointmentClientConfig? _config;
  String? _activeBranchId;

  /// Base por defecto mientras la app no llama a [configure].
  static const String defaultBaseUrl = 'http://localhost:8000';

  /// Sucursal por defecto mientras no se seleccione otra.
  static const String defaultBranchId = 'ORIGIN_BRANCH';

  void configure(AppointmentClientConfig config) {
    _config = config;
    _activeBranchId = null;
  }

  AppointmentClientConfig? get config => _config;

  String get baseUrl {
    final configured = _config?.baseUrl;
    if (configured == null || configured.isEmpty) {
      return defaultBaseUrl;
    }
    return configured;
  }

  String? get apiKey => _config?.apiKey;

  String get tenant => _config?.tenant ?? '';

  String get branchId {
    final active = _activeBranchId;
    if (active != null && active.isNotEmpty) {
      return active;
    }
    final configured = _config?.branchId;
    if (configured != null && configured.isNotEmpty) {
      return configured;
    }
    return defaultBranchId;
  }

  set branchId(String value) => setBranchId(value);

  void setBranchId(String branchId) {
    final normalized = branchId.trim();
    _activeBranchId = normalized.isEmpty ? defaultBranchId : normalized;
  }

  String? get accessToken => TokenManager.instance.accessToken;

  String? get refreshToken => TokenManager.instance.refreshToken;

  bool get hasSession => TokenManager.instance.hasSession;

  void setTokens({required String accessToken, required String refreshToken}) {
    TokenManager.instance.setTokens(
      accessToken: accessToken,
      refreshToken: refreshToken,
    );
  }

  void clearSession() => TokenManager.instance.clear();
}
