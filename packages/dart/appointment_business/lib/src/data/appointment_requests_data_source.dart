import '../domain/models/appointment_request_model/appointment_request_model.dart';
import '../domain/query_params/appointment_request_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class AppointmentRequestsDataSource with HttpService {
  AppointmentRequestsDataSource._();
  static final AppointmentRequestsDataSource instance =
      AppointmentRequestsDataSource._();
  factory AppointmentRequestsDataSource() {
    return instance;
  }

  static const _endpoint = '/appointment-requests';

  /// Creación pública: usa `X-API-KEY` si está configurada y cae al JWT si no.
  Future<Map<String, dynamic>> createAppointmentRequest(
    Map<String, dynamic> appointmentRequest,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders(useApiKey: true);
    return postQuery(
      uri,
      HttpTools.withActiveBranch(appointmentRequest),
      headers: headers,
    );
  }

  Future<Map<String, dynamic>> getAllAppointmentRequests({
    AppointmentRequestQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getAppointmentRequestById(
    String appointmentRequestId,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentRequestId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> searchAppointmentRequestByKeyword(
    String keyword,
  ) {
    return getAllAppointmentRequests(
      params: AppointmentRequestQueryParams(search: keyword),
    );
  }

  Future<Map<String, dynamic>?> updateAppointmentRequestById(
    String appointmentRequestId,
    Map<String, dynamic> appointmentRequest,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentRequestId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: appointmentRequest, headers: headers);
  }

  Future<Map<String, dynamic>> approveAppointmentRequestById(
    String appointmentRequestId,
    ApproveAppointmentRequest request,
  ) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/$appointmentRequestId/approve',
    );
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, request.toJson(), headers: headers);
  }

  Future<Map<String, dynamic>> rejectAppointmentRequestById(
    String appointmentRequestId,
    RejectAppointmentRequest request,
  ) async {
    final uri = HttpTools.generateUri(
      '$_endpoint/$appointmentRequestId/reject',
    );
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, request.toJson(), headers: headers);
  }

  Future<Map<String, dynamic>?> deleteAppointmentRequestById(
    String appointmentRequestId,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$appointmentRequestId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
