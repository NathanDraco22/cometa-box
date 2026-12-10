import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/foundation.dart';

/// ViewController local de la pantalla de Solicitudes de Cita.
class AppointmentRequestsViewController extends ChangeNotifier {
  String _searchQuery = '';
  String? _statusFilter;

  String get searchQuery => _searchQuery;
  String? get statusFilter => _statusFilter;

  void setSearchQuery(String value) {
    final normalized = value.trim();
    if (_searchQuery == normalized) return;
    _searchQuery = normalized;
    notifyListeners();
  }

  void setStatusFilter(String? value) {
    if (_statusFilter == value) return;
    _statusFilter = value;
    notifyListeners();
  }

  AppointmentRequestQueryParams toQueryParams() {
    return AppointmentRequestQueryParams(
      search: _searchQuery.isEmpty ? null : _searchQuery,
      status: _statusFilter,
    );
  }
}
