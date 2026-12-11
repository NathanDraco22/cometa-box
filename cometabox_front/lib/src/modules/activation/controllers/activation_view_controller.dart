import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

class ActivationViewController extends ChangeNotifier {
  static const String _envOriginServerUrl = String.fromEnvironment(
    'ORIGIN_SERVER_URL',
    defaultValue: '',
  );

  ActivationViewController({
    String initialBaseUrl = AppointmentClient.defaultBaseUrl,
    String initialNickname = '',
    String initialApiKey = '',
    String? initialOriginServerUrl,
  }) : baseUrlController = TextEditingController(text: initialBaseUrl),
       nicknameController = TextEditingController(text: initialNickname),
       apiKeyController = TextEditingController(text: initialApiKey),
       originServerUrlController = TextEditingController(
         text: initialOriginServerUrl ?? _envOriginServerUrl,
       );

  final GlobalKey<FormState> formKey = GlobalKey<FormState>();
  final TextEditingController baseUrlController;
  final TextEditingController nicknameController;
  final TextEditingController apiKeyController;
  final TextEditingController originServerUrlController;

  bool _isSubmitting = false;
  bool get isSubmitting => _isSubmitting;

  bool _useManualUrl = false;
  bool get useManualUrl => _useManualUrl;

  bool _obscureApiKey = true;
  bool get obscureApiKey => _obscureApiKey;

  bool get hasEnvOriginServerUrl => _envOriginServerUrl.trim().isNotEmpty;

  void setSubmitting(bool value) {
    if (_isSubmitting == value) return;
    _isSubmitting = value;
    notifyListeners();
  }

  void setUseManualUrl(bool value) {
    if (_useManualUrl == value) return;
    _useManualUrl = value;
    notifyListeners();
  }

  void toggleObscureApiKey() {
    _obscureApiKey = !_obscureApiKey;
    notifyListeners();
  }

  String? validateBaseUrl(String? value) {
    final trimmed = value?.trim() ?? '';
    if (trimmed.isEmpty) {
      return 'Ingresa la URL del servidor';
    }
    final uri = Uri.tryParse(trimmed);
    if (uri == null || !uri.hasScheme || !uri.hasAuthority) {
      return 'Ingresa una URL válida (ej. https://api.ejemplo.com)';
    }
    return null;
  }

  String? validateOriginServerUrl(String? value) {
    if (hasEnvOriginServerUrl) return null;
    final trimmed = value?.trim() ?? '';
    if (trimmed.isEmpty) {
      return 'Ingresa la URL de Service Manager';
    }
    final uri = Uri.tryParse(trimmed);
    if (uri == null || !uri.hasScheme || !uri.hasAuthority) {
      return 'Ingresa una URL válida (ej. https://sm.ejemplo.com)';
    }
    return null;
  }

  String? validateNickname(String? value) {
    final trimmed = value?.trim().toLowerCase() ?? '';
    if (trimmed.isEmpty) {
      return 'Ingresa el nickname del Servin';
    }
    final validSlug = RegExp(r'^[a-z0-9][a-z0-9_-]{1,62}$');
    if (!validSlug.hasMatch(trimmed)) {
      return 'Usa solo minúsculas, números, guiones o guion bajo';
    }
    return null;
  }

  String? validateApiKey(String? value) {
    final trimmed = value?.trim() ?? '';
    if (trimmed.isEmpty) {
      return 'Ingresa el código OTP o API Key';
    }
    if (trimmed.length < 6) {
      return 'Debe tener al menos 6 caracteres';
    }
    return null;
  }

  bool validate() => formKey.currentState?.validate() ?? false;

  String get normalizedBaseUrl =>
      baseUrlController.text.trim().replaceFirst(RegExp(r'/+$'), '');

  String get normalizedNickname =>
      nicknameController.text.trim().toLowerCase();

  String get normalizedApiKey => apiKeyController.text.trim();

  String? get resolvedOriginServerUrl {
    final raw = originServerUrlController.text.trim().replaceFirst(
      RegExp(r'/+$'),
      '',
    );
    return raw.isEmpty ? null : raw;
  }

  @override
  void dispose() {
    baseUrlController.dispose();
    nicknameController.dispose();
    apiKeyController.dispose();
    originServerUrlController.dispose();
    super.dispose();
  }
}
