/// Valores válidos del contrato para modalidad, prioridad y estado.
abstract final class AppointmentModality {
  static const String inPerson = 'in_person';
  static const String remote = 'remote';
}

abstract final class AppointmentPriority {
  static const String normal = 'normal';
  static const String urgent = 'urgent';
}

abstract final class AppointmentStatus {
  static const String scheduled = 'scheduled';
  static const String confirmed = 'confirmed';
  static const String completed = 'completed';
  static const String cancelled = 'cancelled';
  static const String noShow = 'no_show';
}

class BaseAppointment {
  final String? title;
  final String reason;
  final String? serviceType;
  final String modality;
  final String? location;
  final String priority;
  final String clientId;
  final String clientName;
  final String clientPhone;
  final String assignedUserId;
  final String assignedUserName;
  final String createdByUserId;
  final int startAt;
  final int endAt;
  final String status;
  final int? confirmedAt;
  final String? cancelledReason;
  final String? notes;
  final String? internalNotes;
  final String? sourceRequestId;
  final String? invoiceId;
  final String? rrule;
  final String? recurrenceSeriesId;
  final List<int> recurrenceExceptionDates;
  final bool isRecurrenceException;
  final int? originalStartAt;
  final String branchId;

  const BaseAppointment({
    required this.reason,
    required this.clientId,
    required this.clientName,
    required this.clientPhone,
    required this.assignedUserId,
    required this.assignedUserName,
    required this.createdByUserId,
    required this.startAt,
    required this.endAt,
    this.title,
    this.serviceType,
    this.modality = AppointmentModality.inPerson,
    this.location,
    this.priority = AppointmentPriority.normal,
    this.status = AppointmentStatus.scheduled,
    this.confirmedAt,
    this.cancelledReason,
    this.notes,
    this.internalNotes,
    this.sourceRequestId,
    this.invoiceId,
    this.rrule,
    this.recurrenceSeriesId,
    this.recurrenceExceptionDates = const [],
    this.isRecurrenceException = false,
    this.originalStartAt,
    this.branchId = 'ORIGIN_BRANCH',
  });

  Map<String, dynamic> toJson() => {
    'title': title,
    'reason': reason,
    'serviceType': serviceType,
    'modality': modality,
    'location': location,
    'priority': priority,
    'clientId': clientId,
    'clientName': clientName,
    'clientPhone': clientPhone,
    'assignedUserId': assignedUserId,
    'assignedUserName': assignedUserName,
    'createdByUserId': createdByUserId,
    'startAt': startAt,
    'endAt': endAt,
    'status': status,
    'confirmedAt': confirmedAt,
    'cancelledReason': cancelledReason,
    'notes': notes,
    'internalNotes': internalNotes,
    'sourceRequestId': sourceRequestId,
    'invoiceId': invoiceId,
    'rrule': rrule,
    'recurrenceSeriesId': recurrenceSeriesId,
    'recurrenceExceptionDates': recurrenceExceptionDates,
    'isRecurrenceException': isRecurrenceException,
    'originalStartAt': originalStartAt,
    'branchId': branchId,
  };
}

class CreateAppointment extends BaseAppointment {
  const CreateAppointment({
    required super.reason,
    required super.clientId,
    required super.clientName,
    required super.clientPhone,
    required super.assignedUserId,
    required super.assignedUserName,
    required super.createdByUserId,
    required super.startAt,
    required super.endAt,
    super.title,
    super.serviceType,
    super.modality,
    super.location,
    super.priority,
    super.status,
    super.confirmedAt,
    super.cancelledReason,
    super.notes,
    super.internalNotes,
    super.sourceRequestId,
    super.invoiceId,
    super.rrule,
    super.recurrenceSeriesId,
    super.recurrenceExceptionDates,
    super.isRecurrenceException,
    super.originalStartAt,
    super.branchId,
  });
}

class UpdateAppointment {
  final String? title;
  final String? reason;
  final String? serviceType;
  final String? modality;
  final String? location;
  final String? priority;
  final String? clientId;
  final String? clientName;
  final String? clientPhone;
  final String? assignedUserId;
  final String? assignedUserName;
  final String? createdByUserId;
  final int? startAt;
  final int? endAt;
  final String? status;
  final int? confirmedAt;
  final String? cancelledReason;
  final String? notes;
  final String? internalNotes;
  final String? sourceRequestId;
  final String? invoiceId;
  final String? rrule;
  final String? recurrenceSeriesId;
  final List<int>? recurrenceExceptionDates;
  final bool? isRecurrenceException;
  final int? originalStartAt;
  final String? branchId;

  const UpdateAppointment({
    this.title,
    this.reason,
    this.serviceType,
    this.modality,
    this.location,
    this.priority,
    this.clientId,
    this.clientName,
    this.clientPhone,
    this.assignedUserId,
    this.assignedUserName,
    this.createdByUserId,
    this.startAt,
    this.endAt,
    this.status,
    this.confirmedAt,
    this.cancelledReason,
    this.notes,
    this.internalNotes,
    this.sourceRequestId,
    this.invoiceId,
    this.rrule,
    this.recurrenceSeriesId,
    this.recurrenceExceptionDates,
    this.isRecurrenceException,
    this.originalStartAt,
    this.branchId,
  });

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (title != null) map['title'] = title;
    if (reason != null) map['reason'] = reason;
    if (serviceType != null) map['serviceType'] = serviceType;
    if (modality != null) map['modality'] = modality;
    if (location != null) map['location'] = location;
    if (priority != null) map['priority'] = priority;
    if (clientId != null) map['clientId'] = clientId;
    if (clientName != null) map['clientName'] = clientName;
    if (clientPhone != null) map['clientPhone'] = clientPhone;
    if (assignedUserId != null) map['assignedUserId'] = assignedUserId;
    if (assignedUserName != null) map['assignedUserName'] = assignedUserName;
    if (createdByUserId != null) map['createdByUserId'] = createdByUserId;
    if (startAt != null) map['startAt'] = startAt;
    if (endAt != null) map['endAt'] = endAt;
    if (status != null) map['status'] = status;
    if (confirmedAt != null) map['confirmedAt'] = confirmedAt;
    if (cancelledReason != null) map['cancelledReason'] = cancelledReason;
    if (notes != null) map['notes'] = notes;
    if (internalNotes != null) map['internalNotes'] = internalNotes;
    if (sourceRequestId != null) map['sourceRequestId'] = sourceRequestId;
    if (invoiceId != null) map['invoiceId'] = invoiceId;
    if (rrule != null) map['rrule'] = rrule;
    if (recurrenceSeriesId != null) {
      map['recurrenceSeriesId'] = recurrenceSeriesId;
    }
    if (recurrenceExceptionDates != null) {
      map['recurrenceExceptionDates'] = recurrenceExceptionDates;
    }
    if (isRecurrenceException != null) {
      map['isRecurrenceException'] = isRecurrenceException;
    }
    if (originalStartAt != null) map['originalStartAt'] = originalStartAt;
    if (branchId != null) map['branchId'] = branchId;
    return map;
  }
}

class AppointmentInDb extends BaseAppointment {
  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  const AppointmentInDb({
    required this.id,
    required super.reason,
    required super.clientId,
    required super.clientName,
    required super.clientPhone,
    required super.assignedUserId,
    required super.assignedUserName,
    required super.createdByUserId,
    required super.startAt,
    required super.endAt,
    required this.createdAt,
    super.title,
    super.serviceType,
    super.modality,
    super.location,
    super.priority,
    super.status,
    super.confirmedAt,
    super.cancelledReason,
    super.notes,
    super.internalNotes,
    super.sourceRequestId,
    super.invoiceId,
    super.rrule,
    super.recurrenceSeriesId,
    super.recurrenceExceptionDates,
    super.isRecurrenceException,
    super.originalStartAt,
    super.branchId,
    this.searchPrefixes = const [],
    this.updatedAt,
    this.isDeleted = false,
  });

  factory AppointmentInDb.fromJson(Map<String, dynamic> json) {
    return AppointmentInDb(
      id: json['id'] as String,
      title: json['title'] as String?,
      reason: json['reason'] as String? ?? '',
      serviceType: json['serviceType'] as String?,
      modality: json['modality'] as String? ?? AppointmentModality.inPerson,
      location: json['location'] as String?,
      priority: json['priority'] as String? ?? AppointmentPriority.normal,
      clientId: json['clientId'] as String? ?? '',
      clientName: json['clientName'] as String? ?? '',
      clientPhone: json['clientPhone'] as String? ?? '',
      assignedUserId: json['assignedUserId'] as String? ?? '',
      assignedUserName: json['assignedUserName'] as String? ?? '',
      createdByUserId: json['createdByUserId'] as String? ?? '',
      startAt: (json['startAt'] as num?)?.toInt() ?? 0,
      endAt: (json['endAt'] as num?)?.toInt() ?? 0,
      status: json['status'] as String? ?? AppointmentStatus.scheduled,
      confirmedAt: (json['confirmedAt'] as num?)?.toInt(),
      cancelledReason: json['cancelledReason'] as String?,
      notes: json['notes'] as String?,
      internalNotes: json['internalNotes'] as String?,
      sourceRequestId: json['sourceRequestId'] as String?,
      invoiceId: json['invoiceId'] as String?,
      rrule: json['rrule'] as String?,
      recurrenceSeriesId: json['recurrenceSeriesId'] as String?,
      recurrenceExceptionDates:
          (json['recurrenceExceptionDates'] as List<dynamic>?)
              ?.map((item) => (item as num).toInt())
              .toList() ??
          const [],
      isRecurrenceException: json['isRecurrenceException'] as bool? ?? false,
      originalStartAt: (json['originalStartAt'] as num?)?.toInt(),
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      searchPrefixes:
          (json['searchPrefixes'] as List<dynamic>?)
              ?.map((item) => item as String)
              .toList() ??
          const [],
      createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
      updatedAt: (json['updatedAt'] as num?)?.toInt(),
      isDeleted: json['isDeleted'] as bool? ?? false,
    );
  }

  @override
  Map<String, dynamic> toJson() => {
    ...super.toJson(),
    'id': id,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
