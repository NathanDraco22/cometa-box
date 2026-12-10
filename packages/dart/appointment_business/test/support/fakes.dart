import 'dart:typed_data';

import 'package:appointment_business/appointment_business.dart';

/// JSON de ejemplo con TODOS los campos que exponen los modelos `InDb`.
final Map<String, dynamic> sampleUserJson = <String, dynamic>{
  'id': 'user-1',
  'username': 'ana',
  'fullName': 'Ana Pérez',
  'email': 'ana@example.com',
  'phone': '+525555555555',
  'role': 'admin',
  'accessLevel': 100,
  'canReceiveAppointments': true,
  'telegramChatId': '12345',
  'isActive': true,
  'searchPrefixes': ['a', 'an', 'ana'],
  'createdAt': 1700000000000,
  'updatedAt': 1700000001000,
  'isDeleted': false,
};

final Map<String, dynamic> sampleClientJson = <String, dynamic>{
  'id': 'client-1',
  'fullName': 'María López',
  'phone': '+521111111111',
  'email': 'maria@example.com',
  'notes': 'Cliente frecuente',
  'searchPrefixes': ['m', 'ma', 'mar'],
  'createdAt': 1700000000000,
  'updatedAt': 1700000001000,
  'isDeleted': false,
};

final Map<String, dynamic> sampleAppointmentJson = <String, dynamic>{
  'id': 'appt-1',
  'title': 'Consulta',
  'reason': 'Revisión',
  'serviceType': 'general',
  'modality': 'remote',
  'location': 'Zoom',
  'priority': 'urgent',
  'clientId': 'client-1',
  'clientName': 'María López',
  'clientPhone': '+521111111111',
  'assignedUserId': 'user-1',
  'assignedUserName': 'Ana Pérez',
  'createdByUserId': 'user-2',
  'startAt': 1700000000000,
  'endAt': 1700003600000,
  'status': 'confirmed',
  'confirmedAt': 1699999999000,
  'cancelledReason': 'Reprogramada',
  'notes': 'Llevar estudios',
  'internalNotes': 'Sala 2',
  'sourceRequestId': 'req-1',
  'rrule': 'FREQ=WEEKLY;COUNT=4',
  'recurrenceSeriesId': 'series-1',
  'recurrenceExceptionDates': [1700604800000],
  'isRecurrenceException': true,
  'originalStartAt': 1700000000000,
  'searchPrefixes': ['c', 'co', 'con'],
  'createdAt': 1699000000000,
  'updatedAt': 1699000001000,
  'isDeleted': false,
};

final Map<String, dynamic> sampleAppointmentRequestJson = <String, dynamic>{
  'id': 'req-1',
  'requesterName': 'Carlos Ruiz',
  'phone': '5551234',
  'reason': 'Dolor de espalda',
  'preferredStartAt': 1700000000000,
  'preferredUserId': 'user-1',
  'status': 'pending',
  'resolvedAppointmentId': 'appt-1',
  'resolvedClientId': 'client-1',
  'resolvedByUserId': 'user-2',
  'resolvedAt': 1700000005000,
  'rejectionReason': 'Sin cupo',
  'searchPrefixes': ['c', 'ca', 'car'],
  'createdAt': 1699000000000,
  'updatedAt': 1699000001000,
  'isDeleted': false,
};

/// Implementación base de [HttpService] para los datasources fake.
///
/// Ningún test de repositorio debe tocar HTTP real; si el código bajo prueba
/// intenta una llamada de red, el test falla de forma explícita.
class FakeHttpService implements HttpService {
  @override
  Future<Map<String, dynamic>> getQuery(
    Uri url, {
    Map<String, String>? headers,
  }) => throw UnimplementedError('HTTP getQuery no permitido en tests');

  @override
  Future<Map<String, dynamic>> postQuery(
    Uri url,
    Map<String, dynamic> body, {
    Map<String, String>? headers,
  }) => throw UnimplementedError('HTTP postQuery no permitido en tests');

  @override
  Future<Map<String, dynamic>> putQuery(
    Uri url,
    Map<String, dynamic> body, {
    Map<String, String>? headers,
  }) => throw UnimplementedError('HTTP putQuery no permitido en tests');

  @override
  Future<Map<String, dynamic>> patchQuery(
    Uri url, {
    Map<String, dynamic>? body,
    Map<String, String>? headers,
  }) => throw UnimplementedError('HTTP patchQuery no permitido en tests');

  @override
  Future<Map<String, dynamic>> deleteQuery(
    Uri url, {
    Map<String, String>? headers,
  }) => throw UnimplementedError('HTTP deleteQuery no permitido en tests');

  @override
  Future<Map<String, dynamic>> multipartQuery(
    Uri url,
    Uint8List bytes, {
    String fileName = '',
    String mediaType = 'image/jpeg',
    Map<String, String>? headers,
  }) => throw UnimplementedError('HTTP multipartQuery no permitido en tests');
}

class FakeUsersDataSource extends FakeHttpService implements UsersDataSource {
  List<Map<String, dynamic>> listResult = [sampleUserJson];
  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? deleteResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;

  bool getByIdReturnsNull = false;
  bool updateReturnsNull = false;
  bool deleteReturnsNull = false;

  UserQueryParams? lastQueryParams;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;

  @override
  Future<Map<String, dynamic>> createUser(Map<String, dynamic> user) async {
    lastCreateBody = user;
    if (createError != null) throw createError!;
    return createResult ?? {'id': 'user-created', 'createdAt': 1, ...user};
  }

  @override
  Future<Map<String, dynamic>> getAllUsers({UserQueryParams? params}) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>?> getUserById(String userId) async {
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleUserJson;
  }

  @override
  Future<Map<String, dynamic>> searchUserByKeyword(String keyword) {
    return getAllUsers(params: UserQueryParams(search: keyword));
  }

  @override
  Future<Map<String, dynamic>?> updateUserById(
    String userId,
    Map<String, dynamic> user,
  ) async {
    lastUpdateBody = user;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ?? {'createdAt': 1, ...sampleUserJson, ...user};
  }

  @override
  Future<Map<String, dynamic>?> deleteUserById(String userId) async {
    if (deleteError != null) throw deleteError!;
    if (deleteReturnsNull) return null;
    return deleteResult ?? sampleUserJson;
  }
}

class FakeClientsDataSource extends FakeHttpService
    implements ClientsDataSource {
  List<Map<String, dynamic>> listResult = [sampleClientJson];
  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? deleteResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;

  bool getByIdReturnsNull = false;
  bool updateReturnsNull = false;
  bool deleteReturnsNull = false;

  ClientQueryParams? lastQueryParams;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;

  @override
  Future<Map<String, dynamic>> createClient(Map<String, dynamic> client) async {
    lastCreateBody = client;
    if (createError != null) throw createError!;
    return createResult ?? {'id': 'client-created', 'createdAt': 1, ...client};
  }

  @override
  Future<Map<String, dynamic>> getAllClients({
    ClientQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>?> getClientById(String clientId) async {
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleClientJson;
  }

  @override
  Future<Map<String, dynamic>> searchClientByKeyword(String keyword) {
    return getAllClients(params: ClientQueryParams(search: keyword));
  }

  @override
  Future<Map<String, dynamic>?> updateClientById(
    String clientId,
    Map<String, dynamic> client,
  ) async {
    lastUpdateBody = client;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ?? {'createdAt': 1, ...sampleClientJson, ...client};
  }

  @override
  Future<Map<String, dynamic>?> deleteClientById(String clientId) async {
    if (deleteError != null) throw deleteError!;
    if (deleteReturnsNull) return null;
    return deleteResult ?? sampleClientJson;
  }
}

class FakeAppointmentsDataSource extends FakeHttpService
    implements AppointmentsDataSource {
  List<Map<String, dynamic>> listResult = [sampleAppointmentJson];
  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? deleteResult;
  Map<String, dynamic>? changeStatusResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;
  Object? changeStatusError;

  bool getByIdReturnsNull = false;
  bool updateReturnsNull = false;
  bool deleteReturnsNull = false;

  AppointmentQueryParams? lastQueryParams;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;
  String? lastStatus;
  String? lastCancelledReason;

  @override
  Future<Map<String, dynamic>> createAppointment(
    Map<String, dynamic> appointment,
  ) async {
    lastCreateBody = appointment;
    if (createError != null) throw createError!;
    return createResult ??
        {'id': 'appt-created', 'createdAt': 1, ...appointment};
  }

  @override
  Future<Map<String, dynamic>> getAllAppointments({
    AppointmentQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>?> getAppointmentById(String appointmentId) async {
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleAppointmentJson;
  }

  @override
  Future<Map<String, dynamic>> searchAppointmentByKeyword(String keyword) {
    return getAllAppointments(params: AppointmentQueryParams(search: keyword));
  }

  @override
  Future<Map<String, dynamic>?> updateAppointmentById(
    String appointmentId,
    Map<String, dynamic> appointment,
  ) async {
    lastUpdateBody = appointment;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ??
        {'createdAt': 1, ...sampleAppointmentJson, ...appointment};
  }

  @override
  Future<Map<String, dynamic>> changeStatus(
    String appointmentId,
    String status, {
    String? cancelledReason,
  }) async {
    lastStatus = status;
    lastCancelledReason = cancelledReason;
    if (changeStatusError != null) throw changeStatusError!;
    return changeStatusResult ??
        {
          ...sampleAppointmentJson,
          'status': status,
          'cancelledReason': ?cancelledReason,
        };
  }

  @override
  Future<Map<String, dynamic>?> deleteAppointmentById(
    String appointmentId,
  ) async {
    if (deleteError != null) throw deleteError!;
    if (deleteReturnsNull) return null;
    return deleteResult ?? sampleAppointmentJson;
  }
}

class FakeAppointmentRequestsDataSource extends FakeHttpService
    implements AppointmentRequestsDataSource {
  List<Map<String, dynamic>> listResult = [sampleAppointmentRequestJson];
  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? deleteResult;
  Map<String, dynamic>? approveResult;
  Map<String, dynamic>? rejectResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;
  Object? approveError;
  Object? rejectError;

  bool getByIdReturnsNull = false;
  bool updateReturnsNull = false;
  bool deleteReturnsNull = false;

  AppointmentRequestQueryParams? lastQueryParams;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;
  ApproveAppointmentRequest? lastApproveRequest;
  RejectAppointmentRequest? lastRejectRequest;
  String? lastApproveId;
  String? lastRejectId;

  @override
  Future<Map<String, dynamic>> createAppointmentRequest(
    Map<String, dynamic> appointmentRequest,
  ) async {
    lastCreateBody = appointmentRequest;
    if (createError != null) throw createError!;
    return createResult ??
        {'id': 'req-created', 'createdAt': 1, ...appointmentRequest};
  }

  @override
  Future<Map<String, dynamic>> getAllAppointmentRequests({
    AppointmentRequestQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>?> getAppointmentRequestById(
    String appointmentRequestId,
  ) async {
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleAppointmentRequestJson;
  }

  @override
  Future<Map<String, dynamic>> searchAppointmentRequestByKeyword(
    String keyword,
  ) {
    return getAllAppointmentRequests(
      params: AppointmentRequestQueryParams(search: keyword),
    );
  }

  @override
  Future<Map<String, dynamic>?> updateAppointmentRequestById(
    String appointmentRequestId,
    Map<String, dynamic> appointmentRequest,
  ) async {
    lastUpdateBody = appointmentRequest;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ??
        {
          'createdAt': 1,
          ...sampleAppointmentRequestJson,
          ...appointmentRequest,
        };
  }

  @override
  Future<Map<String, dynamic>> approveAppointmentRequestById(
    String appointmentRequestId,
    ApproveAppointmentRequest request,
  ) async {
    lastApproveId = appointmentRequestId;
    lastApproveRequest = request;
    if (approveError != null) throw approveError!;
    return approveResult ??
        {
          'appointment': sampleAppointmentJson,
          'client': sampleClientJson,
          'request': {...sampleAppointmentRequestJson, 'status': 'approved'},
        };
  }

  @override
  Future<Map<String, dynamic>> rejectAppointmentRequestById(
    String appointmentRequestId,
    RejectAppointmentRequest request,
  ) async {
    lastRejectId = appointmentRequestId;
    lastRejectRequest = request;
    if (rejectError != null) throw rejectError!;
    return rejectResult ??
        {
          ...sampleAppointmentRequestJson,
          'status': 'rejected',
          'rejectionReason': request.rejectionReason,
        };
  }

  @override
  Future<Map<String, dynamic>?> deleteAppointmentRequestById(
    String appointmentRequestId,
  ) async {
    if (deleteError != null) throw deleteError!;
    if (deleteReturnsNull) return null;
    return deleteResult ?? sampleAppointmentRequestJson;
  }
}

class FakeAuthDataSource extends FakeHttpService implements AuthDataSource {
  Map<String, dynamic> loginResult = {
    'user': sampleUserJson,
    'token': 'access-token',
    'refreshToken': 'refresh-token',
  };
  Map<String, dynamic> refreshResult = {
    'token': 'access-token-2',
    'refreshToken': 'refresh-token-2',
  };
  Map<String, dynamic> checkUserResult = {'status': 'active'};

  Object? loginError;
  Object? refreshError;
  Object? checkUserError;

  LoginAttempt? lastLoginAttempt;
  RefreshTokenRequest? lastRefreshRequest;
  CheckUserRequest? lastCheckRequest;

  @override
  Future<Map<String, dynamic>> login(LoginAttempt attempt) async {
    lastLoginAttempt = attempt;
    if (loginError != null) throw loginError!;
    return loginResult;
  }

  @override
  Future<Map<String, dynamic>> refreshToken(RefreshTokenRequest request) async {
    lastRefreshRequest = request;
    if (refreshError != null) throw refreshError!;
    return refreshResult;
  }

  @override
  Future<Map<String, dynamic>> checkUser(CheckUserRequest request) async {
    lastCheckRequest = request;
    if (checkUserError != null) throw checkUserError!;
    return checkUserResult;
  }
}
