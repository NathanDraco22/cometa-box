import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// ViewController local de la pantalla de Clientes.
class ClientsViewController extends ChangeNotifier {
  String _searchQuery = '';
  String get searchQuery => _searchQuery;

  final TextEditingController fullNameController = TextEditingController();
  final TextEditingController phoneController = TextEditingController();
  final TextEditingController emailController = TextEditingController();
  final TextEditingController identificationController = TextEditingController();
  final TextEditingController addressController = TextEditingController();
  final TextEditingController notesController = TextEditingController();

  void setSearchQuery(String value) {
    final normalized = value.trim();
    if (_searchQuery == normalized) return;
    _searchQuery = normalized;
    notifyListeners();
  }

  ClientQueryParams toQueryParams() {
    return ClientQueryParams(
      search: _searchQuery.isEmpty ? null : _searchQuery,
    );
  }

  void initFromClient(ClientInDb? initial) {
    if (initial == null) {
      fullNameController.clear();
      phoneController.clear();
      emailController.clear();
      identificationController.clear();
      addressController.clear();
      notesController.clear();
      notifyListeners();
      return;
    }

    fullNameController.text = initial.fullName;
    phoneController.text = initial.phone;
    emailController.text = initial.email ?? '';
    identificationController.clear();
    addressController.clear();
    notesController.text = initial.notes ?? '';
    notifyListeners();
  }

  CreateClient toCreateClient() {
    final email = emailController.text.trim();
    final notes = notesController.text.trim();
    return CreateClient(
      fullName: fullNameController.text.trim(),
      phone: phoneController.text.trim(),
      email: email.isEmpty ? null : email,
      notes: notes.isEmpty ? null : notes,
    );
  }

  UpdateClient toUpdateClient() {
    final email = emailController.text.trim();
    final notes = notesController.text.trim();
    return UpdateClient(
      fullName: fullNameController.text.trim(),
      phone: phoneController.text.trim(),
      email: email.isEmpty ? null : email,
      notes: notes.isEmpty ? null : notes,
    );
  }

  @override
  void dispose() {
    fullNameController.dispose();
    phoneController.dispose();
    emailController.dispose();
    identificationController.dispose();
    addressController.dispose();
    notesController.dispose();
    super.dispose();
  }
}
