part of 'read_appointments_cubit.dart';

sealed class ReadAppointmentState {}

final class ReadAppointmentInitial extends ReadAppointmentState {}

final class ReadAppointmentLoading extends ReadAppointmentState {}

class ReadAppointmentSuccess extends ReadAppointmentState {
  final List<AppointmentInDb> items;
  List<AppointmentInDb> newItems;
  List<AppointmentInDb> updatedItems;
  List<AppointmentInDb> deletedItems;

  ReadAppointmentSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadAppointmentRefreshing extends ReadAppointmentSuccess {
  ReadAppointmentRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadAppointmentRefreshing.fromSuccess(
    ReadAppointmentSuccess success,
  ) => ReadAppointmentRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
  );
}

final class ReadAppointmentError extends ReadAppointmentState
    with ErrorMessageMixin {
  ReadAppointmentError(this.error);

  @override
  final ApiError error;
}
