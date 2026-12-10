import '../appointment_model/appointment_model.dart';
import '../client_model/client_model.dart';

/// Estados válidos de una solicitud de cita.
abstract final class AppointmentRequestStatus {
  static const String pending = 'pending';
  static const String approved = 'approved';
  static const String rejected = 'rejected';
  static const String cancelled = 'cancelled';
}

class BaseAppointmentRequest {
  final String requesterName;
  final String phone;
  final String reason;
  final int? preferredStartAt;
  final String? preferredUserId;
  final String status;
  final String? resolvedAppointmentId;
  final String? resolvedClientId;
  final String? resolvedByUserId;
  final int? resolvedAt;
  final String? rejectionReason;
  final String branchId;

  const BaseAppointmentRequest({
    required this.requesterName,
    required this.phone,
    required this.reason,
    this.preferredStartAt,
    this.preferredUserId,
    this.status = AppointmentRequestStatus.pending,
    this.resolvedAppointmentId,
    this.resolvedClientId,
    this.resolvedByUserId,
    this.resolvedAt,
    this.rejectionReason,
    this.branchId = 'ORIGIN_BRANCH',
  });

  Map<String, dynamic> toJson() => {
    'requesterName': requesterName,
    'phone': phone,
    'reason': reason,
    'preferredStartAt': preferredStartAt,
    'preferredUserId': preferredUserId,
    'status': status,
    'resolvedAppointmentId': resolvedAppointmentId,
    'resolvedClientId': resolvedClientId,
    'resolvedByUserId': resolvedByUserId,
    'resolvedAt': resolvedAt,
    'rejectionReason': rejectionReason,
    'branchId': branchId,
  };
}

class CreateAppointmentRequest extends BaseAppointmentRequest {
  const CreateAppointmentRequest({
    required super.requesterName,
    required super.phone,
    required super.reason,
    super.preferredStartAt,
    super.preferredUserId,
    super.status,
    super.resolvedAppointmentId,
    super.resolvedClientId,
    super.resolvedByUserId,
    super.resolvedAt,
    super.rejectionReason,
    super.branchId,
  });
}

class UpdateAppointmentRequest {
  final String? requesterName;
  final String? phone;
  final String? reason;
  final int? preferredStartAt;
  final String? preferredUserId;
  final String? status;
  final String? resolvedAppointmentId;
  final String? resolvedClientId;
  final String? resolvedByUserId;
  final int? resolvedAt;
  final String? rejectionReason;
  final String? branchId;

  const UpdateAppointmentRequest({
    this.requesterName,
    this.phone,
    this.reason,
    this.preferredStartAt,
    this.preferredUserId,
    this.status,
    this.resolvedAppointmentId,
    this.resolvedClientId,
    this.resolvedByUserId,
    this.resolvedAt,
    this.rejectionReason,
    this.branchId,
  });

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (requesterName != null) map['requesterName'] = requesterName;
    if (phone != null) map['phone'] = phone;
    if (reason != null) map['reason'] = reason;
    if (preferredStartAt != null) {
      map['preferredStartAt'] = preferredStartAt;
    }
    if (preferredUserId != null) map['preferredUserId'] = preferredUserId;
    if (status != null) map['status'] = status;
    if (resolvedAppointmentId != null) {
      map['resolvedAppointmentId'] = resolvedAppointmentId;
    }
    if (resolvedClientId != null) {
      map['resolvedClientId'] = resolvedClientId;
    }
    if (resolvedByUserId != null) {
      map['resolvedByUserId'] = resolvedByUserId;
    }
    if (resolvedAt != null) map['resolvedAt'] = resolvedAt;
    if (rejectionReason != null) map['rejectionReason'] = rejectionReason;
    if (branchId != null) map['branchId'] = branchId;
    return map;
  }
}

class AppointmentRequestInDb extends BaseAppointmentRequest {
  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  const AppointmentRequestInDb({
    required this.id,
    required super.requesterName,
    required super.phone,
    required super.reason,
    required this.createdAt,
    super.preferredStartAt,
    super.preferredUserId,
    super.status,
    super.resolvedAppointmentId,
    super.resolvedClientId,
    super.resolvedByUserId,
    super.resolvedAt,
    super.rejectionReason,
    super.branchId,
    this.searchPrefixes = const [],
    this.updatedAt,
    this.isDeleted = false,
  });

  factory AppointmentRequestInDb.fromJson(Map<String, dynamic> json) {
    return AppointmentRequestInDb(
      id: json['id'] as String,
      requesterName: json['requesterName'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      reason: json['reason'] as String? ?? '',
      preferredStartAt: (json['preferredStartAt'] as num?)?.toInt(),
      preferredUserId: json['preferredUserId'] as String?,
      status: json['status'] as String? ?? AppointmentRequestStatus.pending,
      resolvedAppointmentId: json['resolvedAppointmentId'] as String?,
      resolvedClientId: json['resolvedClientId'] as String?,
      resolvedByUserId: json['resolvedByUserId'] as String?,
      resolvedAt: (json['resolvedAt'] as num?)?.toInt(),
      rejectionReason: json['rejectionReason'] as String?,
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

/// Cuerpo de `POST /appointment-requests/{id}/approve`.
class ApproveAppointmentRequest {
  final String assignedUserId;
  final int startAt;
  final int endAt;
  final String? clientId;
  final String? title;
  final String? serviceType;
  final String? modality;
  final String? location;
  final String? priority;
  final String? notes;
  final String? internalNotes;
  final String? rrule;
  final String? recurrenceSeriesId;
  final List<int>? recurrenceExceptionDates;
  final bool? isRecurrenceException;
  final int? originalStartAt;
  final String? branchId;

  const ApproveAppointmentRequest({
    required this.assignedUserId,
    required this.startAt,
    required this.endAt,
    this.clientId,
    this.title,
    this.serviceType,
    this.modality,
    this.location,
    this.priority,
    this.notes,
    this.internalNotes,
    this.rrule,
    this.recurrenceSeriesId,
    this.recurrenceExceptionDates,
    this.isRecurrenceException,
    this.originalStartAt,
    this.branchId,
  });

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{
      'assignedUserId': assignedUserId,
      'startAt': startAt,
      'endAt': endAt,
    };
    if (clientId != null) map['clientId'] = clientId;
    if (title != null) map['title'] = title;
    if (serviceType != null) map['serviceType'] = serviceType;
    if (modality != null) map['modality'] = modality;
    if (location != null) map['location'] = location;
    if (priority != null) map['priority'] = priority;
    if (notes != null) map['notes'] = notes;
    if (internalNotes != null) map['internalNotes'] = internalNotes;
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

/// Cuerpo de `POST /appointment-requests/{id}/reject`.
class RejectAppointmentRequest {
  final String rejectionReason;

  const RejectAppointmentRequest({required this.rejectionReason});

  Map<String, dynamic> toJson() => {'rejectionReason': rejectionReason};
}

/// Respuesta de la aprobación de una solicitud.
class ApproveAppointmentRequestResult {
  final AppointmentInDb appointment;
  final ClientInDb client;
  final AppointmentRequestInDb request;

  const ApproveAppointmentRequestResult({
    required this.appointment,
    required this.client,
    required this.request,
  });

  factory ApproveAppointmentRequestResult.fromJson(Map<String, dynamic> json) {
    return ApproveAppointmentRequestResult(
      appointment: AppointmentInDb.fromJson(
        json['appointment'] as Map<String, dynamic>,
      ),
      client: ClientInDb.fromJson(json['client'] as Map<String, dynamic>),
      request: AppointmentRequestInDb.fromJson(
        json['request'] as Map<String, dynamic>,
      ),
    );
  }
}
