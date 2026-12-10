import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/appointment_request_model/appointment_request_model.dart';
import '../../domain/query_params/appointment_request_query_params.dart';
import '../../domain/repositories/appointment_requests_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_appointment_requests_state.dart';

class ReadAppointmentRequestCubit extends Cubit<ReadAppointmentRequestState> {
  ReadAppointmentRequestCubit(this._repository)
    : super(ReadAppointmentRequestInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final AppointmentRequestsRepository _repository;
  StreamSubscription<RepoEvent<AppointmentRequestInDb>>? _subscription;

  Future<void> getAll({AppointmentRequestQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadAppointmentRequestSuccess) {
      emit(ReadAppointmentRequestRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadAppointmentRequestLoading());
    }
    try {
      final items = await _repository.getAllAppointmentRequests(params: params);
      emit(ReadAppointmentRequestSuccess(items));
    } catch (error) {
      emit(ReadAppointmentRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String appointmentRequestId) async {
    emit(ReadAppointmentRequestLoading());
    try {
      final item = await _repository.getAppointmentRequestById(
        appointmentRequestId,
      );
      if (item == null) {
        emit(
          ReadAppointmentRequestError(
            ApiError(code: 'APPOINTMENT_REQUEST_NOT_FOUND'),
          ),
        );
      } else {
        emit(ReadAppointmentRequestSuccess([item]));
      }
    } catch (error) {
      emit(ReadAppointmentRequestError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<AppointmentRequestInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markAppointmentRequestCreated(item);
      case RepoItemUpdated(:final item):
        markAppointmentRequestUpdated(item);
      case RepoItemDeleted(:final item):
        markAppointmentRequestDeleted(item);
    }
  }

  void markAppointmentRequestCreated(AppointmentRequestInDb item) {
    final currentState = state;
    if (currentState is ReadAppointmentRequestSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadAppointmentRequestSuccess(items, newItems: newItems));
    }
  }

  void markAppointmentRequestUpdated(AppointmentRequestInDb item) {
    final currentState = state;
    if (currentState is ReadAppointmentRequestSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadAppointmentRequestSuccess(items, updatedItems: updatedItems));
    }
  }

  void markAppointmentRequestDeleted(AppointmentRequestInDb item) {
    final currentState = state;
    if (currentState is ReadAppointmentRequestSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadAppointmentRequestSuccess(
          currentState.items,
          deletedItems: deletedItems,
        ),
      );
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
