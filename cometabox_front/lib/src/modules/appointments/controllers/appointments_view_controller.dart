import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// ViewController local de la pantalla de Agenda/Citas.
///
/// Concentra filtros de listado y el estado del formulario de creación/edición.
class AppointmentsViewController extends ChangeNotifier {
  AppointmentsViewController() {
    _resetFormDefaults();
  }

  // Filtros de listado
  String _searchQuery = '';
  String? _statusFilter;
  DateTime? _dateFilter;

  String get searchQuery => _searchQuery;
  String? get statusFilter => _statusFilter;
  DateTime? get dateFilter => _dateFilter;

  // Estado del formulario
  final TextEditingController titleController = TextEditingController();
  final TextEditingController descriptionController = TextEditingController();

  String? _selectedClientId;
  String? _selectedClientName;
  String? _selectedClientPhone;
  late DateTime _selectedDate;
  late TimeOfDay _startTime;
  late TimeOfDay _endTime;
  String _status = AppointmentStatus.scheduled;
  String _modality = AppointmentModality.inPerson;
  String _priority = AppointmentPriority.normal;

  String? get selectedClientId => _selectedClientId;
  String? get selectedClientName => _selectedClientName;
  String? get selectedClientPhone => _selectedClientPhone;
  DateTime get selectedDate => _selectedDate;
  TimeOfDay get startTime => _startTime;
  TimeOfDay get endTime => _endTime;
  String get status => _status;
  String get modality => _modality;
  String get priority => _priority;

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

  void setDateFilter(DateTime? value) {
    _dateFilter = value;
    notifyListeners();
  }

  AppointmentQueryParams toQueryParams() {
    int? startFrom;
    int? startTo;
    final date = _dateFilter;
    if (date != null) {
      startFrom = DateTime(date.year, date.month, date.day).millisecondsSinceEpoch;
      startTo = DateTime(
        date.year,
        date.month,
        date.day,
        23,
        59,
        59,
        999,
      ).millisecondsSinceEpoch;
    }
    return AppointmentQueryParams(
      search: _searchQuery.isEmpty ? null : _searchQuery,
      status: _statusFilter,
      startFrom: startFrom,
      startTo: startTo,
    );
  }

  void initFromAppointment(AppointmentInDb? initial) {
    if (initial == null) {
      _resetFormDefaults();
      notifyListeners();
      return;
    }

    titleController.text = initial.title ?? '';
    descriptionController.text = initial.reason;
    _selectedClientId = initial.clientId;
    _selectedClientName = initial.clientName;
    _selectedClientPhone = initial.clientPhone;

    final startDt = DateTime.fromMillisecondsSinceEpoch(initial.startAt);
    final endDt = DateTime.fromMillisecondsSinceEpoch(initial.endAt);
    _selectedDate = DateTime(startDt.year, startDt.month, startDt.day);
    _startTime = TimeOfDay(hour: startDt.hour, minute: startDt.minute);
    _endTime = TimeOfDay(hour: endDt.hour, minute: endDt.minute);
    _status = initial.status;
    _modality = initial.modality;
    _priority = initial.priority;
    notifyListeners();
  }

  void selectClient(ClientInDb? client) {
    if (client == null) {
      _selectedClientId = null;
      _selectedClientName = null;
      _selectedClientPhone = null;
    } else {
      _selectedClientId = client.id;
      _selectedClientName = client.fullName;
      _selectedClientPhone = client.phone;
    }
    notifyListeners();
  }

  void setSelectedDate(DateTime date) {
    _selectedDate = DateTime(date.year, date.month, date.day);
    notifyListeners();
  }

  void setStartTime(TimeOfDay time) {
    _startTime = time;
    notifyListeners();
  }

  void setEndTime(TimeOfDay time) {
    _endTime = time;
    notifyListeners();
  }

  void setStatus(String value) {
    if (_status == value) return;
    _status = value;
    notifyListeners();
  }

  void setModality(String value) {
    if (_modality == value) return;
    _modality = value;
    notifyListeners();
  }

  void setPriority(String value) {
    if (_priority == value) return;
    _priority = value;
    notifyListeners();
  }

  int get startAtMillis => DateTime(
    _selectedDate.year,
    _selectedDate.month,
    _selectedDate.day,
    _startTime.hour,
    _startTime.minute,
  ).millisecondsSinceEpoch;

  int get endAtMillis => DateTime(
    _selectedDate.year,
    _selectedDate.month,
    _selectedDate.day,
    _endTime.hour,
    _endTime.minute,
  ).millisecondsSinceEpoch;

  bool get isTimeRangeValid => endAtMillis > startAtMillis;

  CreateAppointment toCreateAppointment({
    required String assignedUserId,
    required String assignedUserName,
    required String createdByUserId,
    String branchId = 'ORIGIN_BRANCH',
  }) {
    final titleText = titleController.text.trim();
    final descText = descriptionController.text.trim();
    return CreateAppointment(
      title: titleText.isEmpty ? null : titleText,
      reason: descText.isNotEmpty ? descText : titleText,
      modality: _modality,
      priority: _priority,
      clientId: _selectedClientId ?? '',
      clientName: _selectedClientName ?? '',
      clientPhone: _selectedClientPhone ?? '',
      assignedUserId: assignedUserId,
      assignedUserName: assignedUserName,
      createdByUserId: createdByUserId,
      startAt: startAtMillis,
      endAt: endAtMillis,
      status: _status,
      branchId: branchId,
    );
  }

  UpdateAppointment toUpdateAppointment() {
    final titleText = titleController.text.trim();
    final descText = descriptionController.text.trim();
    return UpdateAppointment(
      title: titleText.isEmpty ? null : titleText,
      reason: descText.isNotEmpty ? descText : titleText,
      modality: _modality,
      priority: _priority,
      clientId: _selectedClientId,
      clientName: _selectedClientName,
      clientPhone: _selectedClientPhone,
      startAt: startAtMillis,
      endAt: endAtMillis,
      status: _status,
    );
  }

  void _resetFormDefaults() {
    titleController.clear();
    descriptionController.clear();
    _selectedClientId = null;
    _selectedClientName = null;
    _selectedClientPhone = null;

    final now = DateTime.now();
    _selectedDate = DateTime(now.year, now.month, now.day);
    final nextHour = (now.hour + 1) % 24;
    _startTime = TimeOfDay(hour: nextHour, minute: 0);
    _endTime = TimeOfDay(hour: (nextHour + 1) % 24, minute: 0);
    _status = AppointmentStatus.scheduled;
    _modality = AppointmentModality.inPerson;
    _priority = AppointmentPriority.normal;
  }

  @override
  void dispose() {
    titleController.dispose();
    descriptionController.dispose();
    super.dispose();
  }
}
