import 'api_error.dart';
import 'error_messages.dart';

/// Agrega a un estado de error el mensaje amigable derivado de su [ApiError].
mixin ErrorMessageMixin {
  /// Permite sobrescribir el mapa en estados concretos si hiciera falta.
  Map<String, String> get errorMessages => defaultErrorMessages;

  /// Error normalizado que originó el estado.
  ApiError get error;

  /// Texto listo para mostrar: mapa `code -> mensaje`, luego `reason`,
  /// luego `detail`, luego un mensaje genérico.
  String get message =>
      errorMessages[error.code] ??
      error.reason ??
      error.detail ??
      'Ocurrió un error inesperado.';
}
