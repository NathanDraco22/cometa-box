import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/receipt_cancellation_request_model/receipt_cancellation_request_model.dart';
import '../../domain/repositories/receipt_cancellation_requests_repository.dart';

part 'write_receipt_cancellation_requests_state.dart';

class WriteReceiptCancellationRequestCubit
    extends Cubit<WriteReceiptCancellationRequestState> {
  WriteReceiptCancellationRequestCubit(this._repository)
    : super(WriteReceiptCancellationRequestInitial());

  final ReceiptCancellationRequestsRepository _repository;

  Future<void> create(CreateReceiptCancellationRequest request) async {
    emit(WritingReceiptCancellationRequest());
    try {
      final item = await _repository.createReceiptCancellationRequest(request);
      emit(ReceiptCancellationRequestCreated(item));
      emit(WriteReceiptCancellationRequestInitial());
    } catch (error) {
      emit(WriteReceiptCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> approve(String requestId, {String reviewNotes = ''}) async {
    emit(WritingReceiptCancellationRequest());
    try {
      final item = await _repository.approve(
        requestId,
        reviewNotes: reviewNotes,
      );
      emit(ReceiptCancellationRequestApproved(item));
      emit(WriteReceiptCancellationRequestInitial());
    } catch (error) {
      emit(WriteReceiptCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> reject(String requestId, {required String reviewNotes}) async {
    emit(WritingReceiptCancellationRequest());
    try {
      final item = await _repository.reject(
        requestId,
        reviewNotes: reviewNotes,
      );
      emit(ReceiptCancellationRequestRejected(item));
      emit(WriteReceiptCancellationRequestInitial());
    } catch (error) {
      emit(WriteReceiptCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> cancel(String requestId) async {
    emit(WritingReceiptCancellationRequest());
    try {
      final item = await _repository.cancel(requestId);
      emit(ReceiptCancellationRequestCancelled(item));
      emit(WriteReceiptCancellationRequestInitial());
    } catch (error) {
      emit(WriteReceiptCancellationRequestError(ApiError.fromException(error)));
    }
  }
}
