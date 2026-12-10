part of 'write_appointment_requests_cubit.dart';

sealed class WriteAppointmentRequestState {}

final class WriteAppointmentRequestInitial
    extends WriteAppointmentRequestState {}

final class WritingAppointmentRequest extends WriteAppointmentRequestState {}

class WriteAppointmentRequestSuccess extends WriteAppointmentRequestState {
  final AppointmentRequestInDb item;
  WriteAppointmentRequestSuccess(this.item);
}

final class AppointmentRequestCreated extends WriteAppointmentRequestSuccess {
  AppointmentRequestCreated(super.item);
}

final class AppointmentRequestUpdated extends WriteAppointmentRequestSuccess {
  AppointmentRequestUpdated(super.item);
}

final class AppointmentRequestDeleted extends WriteAppointmentRequestSuccess {
  AppointmentRequestDeleted(super.item);
}

final class AppointmentRequestRejected extends WriteAppointmentRequestSuccess {
  AppointmentRequestRejected(super.item);
}

final class AppointmentRequestApproved extends WriteAppointmentRequestState {
  final ApproveAppointmentRequestResult result;
  AppointmentRequestApproved(this.result);
}

final class WriteAppointmentRequestError extends WriteAppointmentRequestState
    with ErrorMessageMixin {
  WriteAppointmentRequestError(this.error);

  @override
  final ApiError error;
}
