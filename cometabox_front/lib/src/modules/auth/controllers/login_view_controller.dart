import 'package:flutter/material.dart';

class LoginViewController extends ChangeNotifier {
  final GlobalKey<FormState> formKey = GlobalKey<FormState>();
  final TextEditingController usernameController = TextEditingController();
  final TextEditingController passwordController = TextEditingController();

  bool _obscurePassword = true;
  bool get obscurePassword => _obscurePassword;

  void toggleObscure() {
    _obscurePassword = !_obscurePassword;
    notifyListeners();
  }

  String? validateUsername(String? value) {
    if ((value?.trim() ?? '').isEmpty) {
      return 'Ingresa tu usuario';
    }
    return null;
  }

  String? validatePassword(String? value) {
    if ((value ?? '').isEmpty) {
      return 'Ingresa tu contraseña';
    }
    return null;
  }

  bool validate() => formKey.currentState?.validate() ?? false;

  @override
  void dispose() {
    usernameController.dispose();
    passwordController.dispose();
    super.dispose();
  }
}
