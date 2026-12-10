/// Configuración de conexión usada por [AppointmentClient].
abstract class AppointmentClientConfig {
  /// Base de la API sin barra final (por ejemplo `https://api.example.com`).
  String get baseUrl;

  /// Llave pública para los endpoints que la aceptan (`X-API-KEY`).
  String? get apiKey;

  /// Tenant (Servin) actual. Se envía como `X-Servin` en cada petición.
  ///
  /// El valor es el nombre de la base de datos del tenant; vacío lo omite.
  String get tenant;

  /// Sucursal activa por defecto. Se envía como `X-Branch` en cada petición.
  String get branchId => 'ORIGIN_BRANCH';
}
