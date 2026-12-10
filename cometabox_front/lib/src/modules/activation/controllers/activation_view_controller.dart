import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

class ActivationViewController extends ChangeNotifier {
  ActivationViewController({
    String initialBaseUrl = AppointmentClient.defaultBaseUrl,
    String initialNickname = '',
  }) : baseUrlController = TextEditingController(text: initialBaseUrl),
       nicknameController = TextEditingController(text: initialNickname);

  final GlobalKey<FormState> formKey = GlobalKey<FormState>();
  final TextEditingController baseUrlController;
  final TextEditingController nicknameController;

  bool _isSubmitting = false;
  bool get isSubmitting => _isSubmitting;

  void setSubmitting(bool value) {
    if (_isSubmitting == value) return;
    _isSubmitting = value;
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

  bool validate() => formKey.currentState?.validate() ?? false;

  String get normalizedBaseUrl =>
      baseUrlController.text.trim().replaceFirst(RegExp(r'/+$'), '');

  String get normalizedNickname =>
      nicknameController.text.trim().toLowerCase();

  @override
  void dispose() {
    baseUrlController.dispose();
    nicknameController.dispose();
    super.dispose();
  }
}
