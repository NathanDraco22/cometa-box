import '../../services/exceptions/http_exceptions.dart';

/// Código que se usa cuando una respuesta no expone un identificador estable.
const String unknownErrorCode = 'UNKNOWN_ERROR';

final RegExp _prefixedDetail = RegExp(r'^([A-Z][A-Z0-9_]+):\s*(.*)$');

/// Error normalizado del backend, independiente del status HTTP.
///
/// La clave de negocio es [code]; [reason] y [detail] son solo textos de
/// apoyo para mostrar al usuario cuando no existe un mensaje mapeado.
class ApiError {
  const ApiError({required this.code, this.reason, this.detail});

  /// Identificador estable, por ejemplo `APPOINTMENT_OVERLAP`.
  final String code;

  /// Explicación legible enviada por el backend.
  final String? reason;

  /// Texto completo de `detail` (compatibilidad con clientes antiguos).
  final String? detail;

  /// Construye un [ApiError] a partir de cualquier excepción lanzada por la
  /// capa de datos.
  factory ApiError.fromException(Object error) {
    if (error is HttpServiceException) {
      final parsed = _parseBody(error.body);
      return ApiError(
        code: parsed.code ?? _fallbackCode(error),
        reason: parsed.reason,
        detail: parsed.detail,
      );
    }

    return ApiError(code: unknownErrorCode, detail: error.toString());
  }

  /// Construye un [ApiError] a partir de un cuerpo JSON ya decodificado.
  factory ApiError.fromBody(
    Map<String, dynamic> body, {
    String fallbackCode = unknownErrorCode,
  }) {
    final parsed = _parseBody(body);
    return ApiError(
      code: parsed.code ?? fallbackCode,
      reason: parsed.reason,
      detail: parsed.detail,
    );
  }

  static _ParsedBody _parseBody(Map<String, dynamic> body) {
    final rawCode = body['code'];
    final rawDetail = body['detail'];
    final rawReason = body['reason'];

    String? code;
    if (rawCode is String && rawCode.trim().isNotEmpty) {
      code = rawCode.trim();
    }

    String? detail;
    if (rawDetail is String) {
      detail = rawDetail;
    }

    String? parsedReason;
    if (rawDetail is String) {
      final match = _prefixedDetail.firstMatch(rawDetail);
      if (match != null) {
        code ??= match.group(1);
        final reason = match.group(2)?.trim();
        if (reason != null && reason.isNotEmpty) {
          parsedReason = reason;
        }
      }
    }

    String? reason;
    if (rawReason is String && rawReason.trim().isNotEmpty) {
      reason = rawReason.trim();
    }
    reason ??= parsedReason;

    return _ParsedBody(code: code, reason: reason, detail: detail);
  }

  static String _fallbackCode(HttpServiceException error) {
    if (error is NoInternetException) return 'NO_INTERNET';
    if (error is UnauthorizedException) return 'UNAUTHORIZED';
    if (error is ForbiddenException) return 'FORBIDDEN';
    if (error is ServerException) return 'SERVER_ERROR';
    if (error is BadRequestException) return 'CLIENT_ERROR';
    if (error is InternalRequestException) return 'INTERNAL_ERROR';
    return unknownErrorCode;
  }
}

class _ParsedBody {
  const _ParsedBody({this.code, this.reason, this.detail});

  final String? code;
  final String? reason;
  final String? detail;
}
