import '../../data/app_settings_data_source.dart';
import '../../domain/models/app_setting/app_setting.dart';

class AppSettingsRepository {
  final AppSettingsDataSource appSettingsDataSource;

  AppSettingsRepository(this.appSettingsDataSource);

  AppSettingModel? _currentSettings;

  /// Última configuración cargada o guardada en esta sesión.
  AppSettingModel? get currentSettings => _currentSettings;

  /// Olvida la configuración cacheada.
  void clearCurrentSettings() {
    _currentSettings = null;
  }

  Future<AppSettingModel> getAppSettings() async {
    final result = await appSettingsDataSource.getAppSettings();
    if (result.isEmpty) {
      throw Exception('No se recibió la configuración de la aplicación.');
    }
    final settings = AppSettingModel.fromJson(result);
    _currentSettings = settings;
    return settings;
  }

  Future<AppSettingModel> updateAppSettings(UpdateAppSetting update) async {
    final result = await appSettingsDataSource.updateAppSettings(
      update.toJson(),
    );
    if (result.isEmpty) {
      throw Exception('No se recibió la configuración actualizada.');
    }
    final settings = AppSettingModel.fromJson(result);
    _currentSettings = settings;
    return settings;
  }
}
