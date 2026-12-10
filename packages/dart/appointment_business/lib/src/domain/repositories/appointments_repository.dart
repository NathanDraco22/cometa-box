import '../../data/appointments_data_source.dart';
import '../../domain/models/appointment_model/appointment_model.dart';
import '../../domain/query_params/appointment_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class AppointmentsRepository with ReactiveRepository<AppointmentInDb> {
  final AppointmentsDataSource appointmentsDataSource;

  AppointmentsRepository(this.appointmentsDataSource);

  Future<AppointmentInDb> createAppointment(
    CreateAppointment createAppointment,
  ) async {
    final result = await appointmentsDataSource.createAppointment(
      createAppointment.toJson(),
    );
    final newAppointment = AppointmentInDb.fromJson(result);
    notifyItemCreated(newAppointment);
    return newAppointment;
  }

  Future<List<AppointmentInDb>> getAllAppointments({
    AppointmentQueryParams? params,
  }) async {
    final results = await appointmentsDataSource.getAllAppointments(
      params: params,
    );
    final response = ListResponse<AppointmentInDb>.fromJson(
      results,
      AppointmentInDb.fromJson,
    );

    return response.data;
  }

  Future<AppointmentInDb?> getAppointmentById(String appointmentId) async {
    final result = await appointmentsDataSource.getAppointmentById(
      appointmentId,
    );
    if (result == null) return null;
    return AppointmentInDb.fromJson(result);
  }

  Future<List<AppointmentInDb>> searchAppointmentByKeyword(String keyword) {
    return getAllAppointments(params: AppointmentQueryParams(search: keyword));
  }

  Future<AppointmentInDb?> updateAppointmentById(
    String appointmentId,
    UpdateAppointment appointment,
  ) async {
    final result = await appointmentsDataSource.updateAppointmentById(
      appointmentId,
      appointment.toJson(),
    );
    if (result == null) return null;

    final updatedAppointment = AppointmentInDb.fromJson(result);
    notifyItemUpdated(updatedAppointment);
    return updatedAppointment;
  }

  Future<AppointmentInDb> changeStatus(
    String appointmentId,
    String status, {
    String? cancelledReason,
  }) async {
    final result = await appointmentsDataSource.changeStatus(
      appointmentId,
      status,
      cancelledReason: cancelledReason,
    );
    final updatedAppointment = AppointmentInDb.fromJson(result);
    notifyItemUpdated(updatedAppointment);
    return updatedAppointment;
  }

  Future<AppointmentInDb?> deleteAppointmentById(String appointmentId) async {
    final result = await appointmentsDataSource.deleteAppointmentById(
      appointmentId,
    );
    if (result == null) return null;

    final deletedAppointment = AppointmentInDb.fromJson(result);
    notifyItemDeleted(deletedAppointment);
    return deletedAppointment;
  }
}
