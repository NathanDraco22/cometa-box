import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/appointment_model/appointment_model.dart';
import '../../domain/query_params/appointment_query_params.dart';
import '../../domain/repositories/appointments_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_appointments_state.dart';

class ReadAppointmentCubit extends Cubit<ReadAppointmentState> {
  ReadAppointmentCubit(this._repository) : super(ReadAppointmentInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final AppointmentsRepository _repository;
  StreamSubscription<RepoEvent<AppointmentInDb>>? _subscription;

  Future<void> getAll({AppointmentQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadAppointmentSuccess) {
      emit(ReadAppointmentRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadAppointmentLoading());
    }
    try {
      final items = await _repository.getAllAppointments(params: params);
      emit(ReadAppointmentSuccess(items));
    } catch (error) {
      emit(ReadAppointmentError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String appointmentId) async {
    emit(ReadAppointmentLoading());
    try {
      final item = await _repository.getAppointmentById(appointmentId);
      if (item == null) {
        emit(ReadAppointmentError(ApiError(code: 'APPOINTMENT_NOT_FOUND')));
      } else {
        emit(ReadAppointmentSuccess([item]));
      }
    } catch (error) {
      emit(ReadAppointmentError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<AppointmentInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markAppointmentCreated(item);
      case RepoItemUpdated(:final item):
        markAppointmentUpdated(item);
      case RepoItemDeleted(:final item):
        markAppointmentDeleted(item);
    }
  }

  void markAppointmentCreated(AppointmentInDb item) {
    final currentState = state;
    if (currentState is ReadAppointmentSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadAppointmentSuccess(items, newItems: newItems));
    }
  }

  void markAppointmentUpdated(AppointmentInDb item) {
    final currentState = state;
    if (currentState is ReadAppointmentSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadAppointmentSuccess(items, updatedItems: updatedItems));
    }
  }

  void markAppointmentDeleted(AppointmentInDb item) {
    final currentState = state;
    if (currentState is ReadAppointmentSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadAppointmentSuccess(currentState.items, deletedItems: deletedItems),
      );
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
