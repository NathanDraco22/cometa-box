part of 'write_invoices_cubit.dart';

sealed class WriteInvoiceState {}

final class WriteInvoiceInitial extends WriteInvoiceState {}

final class WritingInvoice extends WriteInvoiceState {}

class WriteInvoiceSuccess extends WriteInvoiceState {
  final InvoiceInDb item;
  WriteInvoiceSuccess(this.item);
}

final class InvoiceCreated extends WriteInvoiceSuccess {
  InvoiceCreated(super.item);
}

final class InvoiceUpdated extends WriteInvoiceSuccess {
  InvoiceUpdated(super.item);
}

final class InvoiceCompleted extends WriteInvoiceSuccess {
  InvoiceCompleted(super.item);
}

final class InvoiceCancelled extends WriteInvoiceSuccess {
  InvoiceCancelled(super.item);
}

final class WriteInvoiceError extends WriteInvoiceState with ErrorMessageMixin {
  WriteInvoiceError(this.error);

  @override
  final ApiError error;
}
