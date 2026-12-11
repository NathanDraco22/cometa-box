import '../services/http_service.dart';
import '../tools/http_tool.dart';

class ServinDataSource with HttpService {
  ServinDataSource._();
  static final ServinDataSource instance = ServinDataSource._();
  factory ServinDataSource() {
    return instance;
  }

  static const _activatorEndpoint = '/api/v1/activators';
  static const _statusEndpoint = '/auths/servin-status';
  static const _defaultOriginServerUrl = String.fromEnvironment(
    'ORIGIN_SERVER_URL',
    defaultValue: '',
  );

  String _resolveOriginServerUrl(String? overrideUrl) {
    final raw = (overrideUrl ?? _defaultOriginServerUrl).trim().replaceFirst(
      RegExp(r'/+$'),
      '',
    );
    if (raw.isEmpty) {
      throw StateError(
        'ORIGIN_SERVER_URL no está configurado. '
        'Define --dart-define=ORIGIN_SERVER_URL=... o usa activación manual por URL.',
      );
    }
    return raw;
  }

  Future<Map<String, dynamic>> getActiveServin({
    required String apiKey,
    required String nickname,
    String? originServerUrl,
  }) async {
    final originServer = _resolveOriginServerUrl(originServerUrl);
    final normalizedNickname = nickname.trim().toLowerCase();
    final uri = Uri.parse(
      '$originServer$_activatorEndpoint/$normalizedNickname',
    );
    return getQuery(uri, headers: {'X-API-KEY': apiKey.trim()});
  }

  Future<Map<String, dynamic>> getCurrentDemoServin({
    String? originServerUrl,
  }) async {
    final originServer = _resolveOriginServerUrl(originServerUrl);
    final uri = Uri.parse('$originServer$_activatorEndpoint/demo');
    return getQuery(uri);
  }

  Future<Map<String, dynamic>> getServinStatus() async {
    final uri = HttpTools.generateUri(_statusEndpoint);
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }
}
