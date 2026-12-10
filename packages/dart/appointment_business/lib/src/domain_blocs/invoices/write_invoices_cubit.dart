import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/invoice_model/invoice_model.dart';
import '../../domain/repositories/invoices_repository.dart';

part 'write_invoices_state.dart';

class WriteInvoiceCubit extends Cubit<WriteInvoiceState> {
  WriteInvoiceCubit(this._repository) : super(WriteInvoiceInitial());

  final InvoicesRepository _repository;

  Future<void> create(CreateInvoice createInvoice) async {
    emit(WritingInvoice());
    try {
      final item = await _repository.createInvoice(createInvoice);
      emit(InvoiceCreated(item));
      emit(WriteInvoiceInitial());
    } catch (error) {
      emit(WriteInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> update(String invoiceId, UpdateInvoice invoice) async {
    emit(WritingInvoice());
    try {
      final item = await _repository.updateInvoiceById(invoiceId, invoice);
      if (item == null) {
        emit(WriteInvoiceError(ApiError(code: 'INVOICE_NOT_FOUND')));
      } else {
        emit(InvoiceUpdated(item));
        emit(WriteInvoiceInitial());
      }
    } catch (error) {
      emit(WriteInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> complete(String invoiceId) async {
    emit(WritingInvoice());
    try {
      final item = await _repository.completeInvoice(invoiceId);
      emit(InvoiceCompleted(item));
      emit(WriteInvoiceInitial());
    } catch (error) {
      emit(WriteInvoiceError(ApiError.fromException(error)));
    }
  }

  Future<void> cancel(String invoiceId, {String? reason}) async {
    emit(WritingInvoice());
    try {
      final item = await _repository.cancelInvoice(invoiceId, reason: reason);
      emit(InvoiceCancelled(item));
      emit(WriteInvoiceInitial());
    } catch (error) {
      emit(WriteInvoiceError(ApiError.fromException(error)));
    }
  }
}
