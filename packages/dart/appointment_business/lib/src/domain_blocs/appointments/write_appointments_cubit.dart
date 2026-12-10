import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/appointment_model/appointment_model.dart';
import '../../domain/repositories/appointments_repository.dart';

part 'write_appointments_state.dart';

class WriteAppointmentCubit extends Cubit<WriteAppointmentState> {
  WriteAppointmentCubit(this._repository) : super(WriteAppointmentInitial());

  final AppointmentsRepository _repository;

  Future<void> create(CreateAppointment createAppointment) async {
    emit(WritingAppointment());
    try {
      final item = await _repository.createAppointment(createAppointment);
      emit(AppointmentCreated(item));
      emit(WriteAppointmentInitial());
    } catch (error) {
      emit(WriteAppointmentError(ApiError.fromException(error)));
    }
  }

  Future<void> update(
    String appointmentId,
    UpdateAppointment appointment,
  ) async {
    emit(WritingAppointment());
    try {
      final item = await _repository.updateAppointmentById(
        appointmentId,
        appointment,
      );
      if (item == null) {
        emit(WriteAppointmentError(ApiError(code: 'APPOINTMENT_NOT_FOUND')));
      } else {
        emit(AppointmentUpdated(item));
        emit(WriteAppointmentInitial());
      }
    } catch (error) {
      emit(WriteAppointmentError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String appointmentId) async {
    emit(WritingAppointment());
    try {
      final item = await _repository.deleteAppointmentById(appointmentId);
      if (item == null) {
        emit(WriteAppointmentError(ApiError(code: 'APPOINTMENT_NOT_FOUND')));
      } else {
        emit(AppointmentDeleted(item));
        emit(WriteAppointmentInitial());
      }
    } catch (error) {
      emit(WriteAppointmentError(ApiError.fromException(error)));
    }
  }
}
