part of 'read_appointment_requests_cubit.dart';

sealed class ReadAppointmentRequestState {}

final class ReadAppointmentRequestInitial extends ReadAppointmentRequestState {}

final class ReadAppointmentRequestLoading extends ReadAppointmentRequestState {}

class ReadAppointmentRequestSuccess extends ReadAppointmentRequestState {
  final List<AppointmentRequestInDb> items;
  List<AppointmentRequestInDb> newItems;
  List<AppointmentRequestInDb> updatedItems;
  List<AppointmentRequestInDb> deletedItems;

  ReadAppointmentRequestSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadAppointmentRequestRefreshing
    extends ReadAppointmentRequestSuccess {
  ReadAppointmentRequestRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadAppointmentRequestRefreshing.fromSuccess(
    ReadAppointmentRequestSuccess success,
  ) => ReadAppointmentRequestRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
  );
}

final class ReadAppointmentRequestError extends ReadAppointmentRequestState
    with ErrorMessageMixin {
  ReadAppointmentRequestError(this.error);

  @override
  final ApiError error;
}
