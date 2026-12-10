part of 'write_invoice_cancellation_requests_cubit.dart';

sealed class WriteInvoiceCancellationRequestState {}

final class WriteInvoiceCancellationRequestInitial
    extends WriteInvoiceCancellationRequestState {}

final class WritingInvoiceCancellationRequest
    extends WriteInvoiceCancellationRequestState {}

class WriteInvoiceCancellationRequestSuccess
    extends WriteInvoiceCancellationRequestState {
  final InvoiceCancellationRequestInDb item;
  WriteInvoiceCancellationRequestSuccess(this.item);
}

final class InvoiceCancellationRequestCreated
    extends WriteInvoiceCancellationRequestSuccess {
  InvoiceCancellationRequestCreated(super.item);
}

final class InvoiceCancellationRequestApproved
    extends WriteInvoiceCancellationRequestSuccess {
  InvoiceCancellationRequestApproved(super.item);
}

final class InvoiceCancellationRequestRejected
    extends WriteInvoiceCancellationRequestSuccess {
  InvoiceCancellationRequestRejected(super.item);
}

final class InvoiceCancellationRequestCancelled
    extends WriteInvoiceCancellationRequestSuccess {
  InvoiceCancellationRequestCancelled(super.item);
}

final class WriteInvoiceCancellationRequestError
    extends WriteInvoiceCancellationRequestState
    with ErrorMessageMixin {
  WriteInvoiceCancellationRequestError(this.error);

  @override
  final ApiError error;
}
