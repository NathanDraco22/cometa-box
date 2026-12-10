import 'package:appointment_business/appointment_business.dart';

import '../src/core/app_config_manager.dart';

/// Configuración dinámica de [AppointmentClient] respaldada por [AppConfigManager].
class AppClientConfig extends AppointmentClientConfig {
  AppClientConfig(this._configManager);

  final AppConfigManager _configManager;

  @override
  String get baseUrl => _configManager.baseUrl;

  @override
  String? get apiKey => null;

  @override
  String get tenant => _configManager.servinNickname;

  @override
  String get branchId => _configManager.branchId;
}
