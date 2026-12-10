import '../../appointment_client.dart';

/// Utilidades compartidas por los `DataSource` para construir URIs y headers.
class HttpTools {
  HttpTools._();

  /// Versión de la API usada en la ruta (`/api/v{version}`).
  static int apiVersion = 1;

  static Uri generateUri(
    String path, {
    int? version,
    Map<String, String>? queryParameters,
  }) {
    final baseUrl = AppointmentClient.instance.baseUrl.replaceFirst(
      RegExp(r'/+$'),
      '',
    );
    final normalizedPath = path.startsWith('/') ? path : '/$path';
    final versionSegment = version ?? apiVersion;
    final uri = Uri.parse('$baseUrl/api/v$versionSegment$normalizedPath');

    if (queryParameters == null || queryParameters.isEmpty) {
      return uri;
    }

    return uri.replace(queryParameters: queryParameters);
  }

  /// Construye los headers de autenticación.
  ///
  /// Con [useApiKey] se prefiere `X-API-KEY`; si no hay llave configurada se
  /// cae al `Bearer` del token de sesión. Siempre incluye `Content-Type`.
  static Map<String, String> generateAuthHeaders({bool useApiKey = false}) {
    final apiKey = AppointmentClient.instance.apiKey;
    final token = AppointmentClient.instance.accessToken;
    final tenant = AppointmentClient.instance.tenant;
    final branchId = AppointmentClient.instance.branchId;

    final hasApiKey = apiKey != null && apiKey.isNotEmpty;
    final hasToken = token != null && token.isNotEmpty;

    return {
      'Content-Type': 'application/json',
      if (tenant.isNotEmpty) 'X-Servin': tenant,
      if (branchId.isNotEmpty) 'X-Branch': branchId,
      if (useApiKey && hasApiKey)
        'X-API-KEY': apiKey
      else if (hasToken)
        'Authorization': 'Bearer $token',
    };
  }

  /// Fuerza el `branchId` activo en un body de creación.
  ///
  /// El backend usa `X-Branch` cuando el body omite `branchId`, pero si el
  /// body lo incluye debe coincidir. Los modelos Dart conservan un default
  /// histórico `ORIGIN_BRANCH`, por lo que este helper alinea el body con la
  /// sucursal activa antes de enviarlo.
  ///
  /// El parámetro [branchId] permite simular un cliente sin sucursal en tests;
  /// en producción se lee de [AppointmentClient.instance].
  static Map<String, dynamic> withActiveBranch(
    Map<String, dynamic> body, {
    String? branchId,
  }) {
    final activeBranchId = (branchId ?? AppointmentClient.instance.branchId)
        .trim();
    if (activeBranchId.isEmpty) {
      return body;
    }
    return {...body, 'branchId': activeBranchId};
  }
}
