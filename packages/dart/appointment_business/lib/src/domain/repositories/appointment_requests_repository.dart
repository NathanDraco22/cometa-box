import '../../data/appointment_requests_data_source.dart';
import '../../domain/models/appointment_request_model/appointment_request_model.dart';
import '../../domain/query_params/appointment_request_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class AppointmentRequestsRepository
    with ReactiveRepository<AppointmentRequestInDb> {
  final AppointmentRequestsDataSource appointmentRequestsDataSource;

  AppointmentRequestsRepository(this.appointmentRequestsDataSource);

  Future<AppointmentRequestInDb> createAppointmentRequest(
    CreateAppointmentRequest createAppointmentRequest,
  ) async {
    final result = await appointmentRequestsDataSource.createAppointmentRequest(
      createAppointmentRequest.toJson(),
    );
    final newAppointmentRequest = AppointmentRequestInDb.fromJson(result);
    notifyItemCreated(newAppointmentRequest);
    return newAppointmentRequest;
  }

  Future<List<AppointmentRequestInDb>> getAllAppointmentRequests({
    AppointmentRequestQueryParams? params,
  }) async {
    final results = await appointmentRequestsDataSource
        .getAllAppointmentRequests(params: params);
    final response = ListResponse<AppointmentRequestInDb>.fromJson(
      results,
      AppointmentRequestInDb.fromJson,
    );

    return response.data;
  }

  Future<AppointmentRequestInDb?> getAppointmentRequestById(
    String appointmentRequestId,
  ) async {
    final result = await appointmentRequestsDataSource
        .getAppointmentRequestById(appointmentRequestId);
    if (result == null) return null;
    return AppointmentRequestInDb.fromJson(result);
  }

  Future<List<AppointmentRequestInDb>> searchAppointmentRequestByKeyword(
    String keyword,
  ) {
    return getAllAppointmentRequests(
      params: AppointmentRequestQueryParams(search: keyword),
    );
  }

  Future<AppointmentRequestInDb?> updateAppointmentRequestById(
    String appointmentRequestId,
    UpdateAppointmentRequest appointmentRequest,
  ) async {
    final result = await appointmentRequestsDataSource
        .updateAppointmentRequestById(
          appointmentRequestId,
          appointmentRequest.toJson(),
        );
    if (result == null) return null;

    final updatedAppointmentRequest = AppointmentRequestInDb.fromJson(result);
    notifyItemUpdated(updatedAppointmentRequest);
    return updatedAppointmentRequest;
  }

  Future<ApproveAppointmentRequestResult> approveAppointmentRequest(
    String appointmentRequestId,
    ApproveAppointmentRequest request,
  ) async {
    final result = await appointmentRequestsDataSource
        .approveAppointmentRequestById(appointmentRequestId, request);
    final approved = ApproveAppointmentRequestResult.fromJson(result);
    notifyItemUpdated(approved.request);
    return approved;
  }

  Future<AppointmentRequestInDb> rejectAppointmentRequest(
    String appointmentRequestId,
    RejectAppointmentRequest request,
  ) async {
    final result = await appointmentRequestsDataSource
        .rejectAppointmentRequestById(appointmentRequestId, request);
    final rejected = AppointmentRequestInDb.fromJson(result);
    notifyItemUpdated(rejected);
    return rejected;
  }

  Future<AppointmentRequestInDb?> deleteAppointmentRequestById(
    String appointmentRequestId,
  ) async {
    final result = await appointmentRequestsDataSource
        .deleteAppointmentRequestById(appointmentRequestId);
    if (result == null) return null;

    final deletedAppointmentRequest = AppointmentRequestInDb.fromJson(result);
    notifyItemDeleted(deletedAppointmentRequest);
    return deletedAppointmentRequest;
  }
}
