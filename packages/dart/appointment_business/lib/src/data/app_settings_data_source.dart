import '../services/http_service.dart';
import '../tools/http_tool.dart';

class AppSettingsDataSource with HttpService {
  AppSettingsDataSource._();
  static final AppSettingsDataSource instance = AppSettingsDataSource._();
  factory AppSettingsDataSource() {
    return instance;
  }

  static const _endpoint = '/app-settings';

  Future<Map<String, dynamic>> getAppSettings() async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> updateAppSettings(
    Map<String, dynamic> body,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: body, headers: headers);
  }
}
