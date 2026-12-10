part of 'write_appointments_cubit.dart';

sealed class WriteAppointmentState {}

final class WriteAppointmentInitial extends WriteAppointmentState {}

final class WritingAppointment extends WriteAppointmentState {}

class WriteAppointmentSuccess extends WriteAppointmentState {
  final AppointmentInDb item;
  WriteAppointmentSuccess(this.item);
}

final class AppointmentCreated extends WriteAppointmentSuccess {
  AppointmentCreated(super.item);
}

final class AppointmentUpdated extends WriteAppointmentSuccess {
  AppointmentUpdated(super.item);
}

final class AppointmentDeleted extends WriteAppointmentSuccess {
  AppointmentDeleted(super.item);
}

final class WriteAppointmentError extends WriteAppointmentState
    with ErrorMessageMixin {
  WriteAppointmentError(this.error);

  @override
  final ApiError error;
}
