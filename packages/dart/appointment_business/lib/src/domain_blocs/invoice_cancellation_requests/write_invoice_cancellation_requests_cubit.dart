import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/invoice_cancellation_request_model/invoice_cancellation_request_model.dart';
import '../../domain/repositories/invoice_cancellation_requests_repository.dart';

part 'write_invoice_cancellation_requests_state.dart';

class WriteInvoiceCancellationRequestCubit
    extends Cubit<WriteInvoiceCancellationRequestState> {
  WriteInvoiceCancellationRequestCubit(this._repository)
    : super(WriteInvoiceCancellationRequestInitial());

  final InvoiceCancellationRequestsRepository _repository;

  Future<void> create(CreateInvoiceCancellationRequest request) async {
    emit(WritingInvoiceCancellationRequest());
    try {
      final item = await _repository.createInvoiceCancellationRequest(request);
      emit(InvoiceCancellationRequestCreated(item));
      emit(WriteInvoiceCancellationRequestInitial());
    } catch (error) {
      emit(WriteInvoiceCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> approve(String requestId, {String reviewNotes = ''}) async {
    emit(WritingInvoiceCancellationRequest());
    try {
      final item = await _repository.approve(
        requestId,
        reviewNotes: reviewNotes,
      );
      emit(InvoiceCancellationRequestApproved(item));
      emit(WriteInvoiceCancellationRequestInitial());
    } catch (error) {
      emit(WriteInvoiceCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> reject(String requestId, {required String reviewNotes}) async {
    emit(WritingInvoiceCancellationRequest());
    try {
      final item = await _repository.reject(
        requestId,
        reviewNotes: reviewNotes,
      );
      emit(InvoiceCancellationRequestRejected(item));
      emit(WriteInvoiceCancellationRequestInitial());
    } catch (error) {
      emit(WriteInvoiceCancellationRequestError(ApiError.fromException(error)));
    }
  }

  Future<void> cancel(String requestId) async {
    emit(WritingInvoiceCancellationRequest());
    try {
      final item = await _repository.cancel(requestId);
      emit(InvoiceCancellationRequestCancelled(item));
      emit(WriteInvoiceCancellationRequestInitial());
    } catch (error) {
      emit(WriteInvoiceCancellationRequestError(ApiError.fromException(error)));
    }
  }
}
