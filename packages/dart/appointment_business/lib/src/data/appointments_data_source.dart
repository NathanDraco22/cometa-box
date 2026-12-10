import '../domain/query_params/appointment_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class AppointmentsDataSource with HttpService {
  AppointmentsDataSource._();
  static final AppointmentsDataSource instance = AppointmentsDataSource._();
  factory AppointmentsDataSource() {
    return instance;
  }

  static const _endpoint = '/appointments';

  Future<Map<String, dynamic>> createAppointment(
    Map<String, dynamic> appointment,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(
      uri,
      HttpTools.withActiveBranch(appointment),
      headers: headers,
    );
  }

  Future<Map<String, dynamic>> getAllAppointments({
    AppointmentQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getAppointmentById(String appointmentId) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> searchAppointmentByKeyword(String keyword) {
    return getAllAppointments(params: AppointmentQueryParams(search: keyword));
  }

  Future<Map<String, dynamic>?> updateAppointmentById(
    String appointmentId,
    Map<String, dynamic> appointment,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: appointment, headers: headers);
  }

  Future<Map<String, dynamic>> changeStatus(
    String appointmentId,
    String status, {
    String? cancelledReason,
  }) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentId');
    final headers = HttpTools.generateAuthHeaders();
    final body = <String, dynamic>{
      'status': status,
      'cancelledReason': ?cancelledReason,
    };
    return patchQuery(uri, body: body, headers: headers);
  }

  Future<Map<String, dynamic>?> deleteAppointmentById(
    String appointmentId,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
