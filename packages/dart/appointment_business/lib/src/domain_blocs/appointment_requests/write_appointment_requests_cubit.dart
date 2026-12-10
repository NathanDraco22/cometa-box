import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/appointment_request_model/appointment_request_model.dart';
import '../../domain/repositories/appointment_requests_repository.dart';

part 'write_appointment_requests_state.dart';

class WriteAppointmentRequestCubit extends Cubit<WriteAppointmentRequestState> {
  WriteAppointmentRequestCubit(this._repository)
    : super(WriteAppointmentRequestInitial());

  final AppointmentRequestsRepository _repository;

  Future<void> create(CreateAppointmentRequest createAppointmentRequest) async {
    emit(WritingAppointmentRequest());
    try {
      final item = await _repository.createAppointmentRequest(
        createAppointmentRequest,
      );
      emit(AppointmentRequestCreated(item));
      emit(WriteAppointmentRequestInitial());
    } catch (error) {
      emit(WriteAppointmentRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> update(
    String appointmentRequestId,
    UpdateAppointmentRequest appointmentRequest,
  ) async {
    emit(WritingAppointmentRequest());
    try {
      final item = await _repository.updateAppointmentRequestById(
        appointmentRequestId,
        appointmentRequest,
      );
      if (item == null) {
        emit(
          WriteAppointmentRequestError(
            ApiError(code: 'APPOINTMENT_REQUEST_NOT_FOUND'),
          ),
        );
      } else {
        emit(AppointmentRequestUpdated(item));
        emit(WriteAppointmentRequestInitial());
      }
    } catch (error) {
      emit(WriteAppointmentRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> approve(
    String appointmentRequestId,
    ApproveAppointmentRequest request,
  ) async {
    emit(WritingAppointmentRequest());
    try {
      final result = await _repository.approveAppointmentRequest(
        appointmentRequestId,
        request,
      );
      emit(AppointmentRequestApproved(result));
      emit(WriteAppointmentRequestInitial());
    } catch (error) {
      emit(WriteAppointmentRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> reject(
    String appointmentRequestId,
    String rejectionReason,
  ) async {
    emit(WritingAppointmentRequest());
    try {
      final item = await _repository.rejectAppointmentRequest(
        appointmentRequestId,
        RejectAppointmentRequest(rejectionReason: rejectionReason),
      );
      emit(AppointmentRequestRejected(item));
      emit(WriteAppointmentRequestInitial());
    } catch (error) {
      emit(WriteAppointmentRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String appointmentRequestId) async {
    emit(WritingAppointmentRequest());
    try {
      final item = await _repository.deleteAppointmentRequestById(
        appointmentRequestId,
      );
      if (item == null) {
        emit(
          WriteAppointmentRequestError(
            ApiError(code: 'APPOINTMENT_REQUEST_NOT_FOUND'),
          ),
        );
      } else {
        emit(AppointmentRequestDeleted(item));
        emit(WriteAppointmentRequestInitial());
      }
    } catch (error) {
      emit(WriteAppointmentRequestError(ApiError.fromException(error)));
    }
  }
}
