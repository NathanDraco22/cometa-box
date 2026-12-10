part of 'write_receipt_cancellation_requests_cubit.dart';

sealed class WriteReceiptCancellationRequestState {}

final class WriteReceiptCancellationRequestInitial
    extends WriteReceiptCancellationRequestState {}

final class WritingReceiptCancellationRequest
    extends WriteReceiptCancellationRequestState {}

class WriteReceiptCancellationRequestSuccess
    extends WriteReceiptCancellationRequestState {
  final ReceiptCancellationRequestInDb item;
  WriteReceiptCancellationRequestSuccess(this.item);
}

final class ReceiptCancellationRequestCreated
    extends WriteReceiptCancellationRequestSuccess {
  ReceiptCancellationRequestCreated(super.item);
}

final class ReceiptCancellationRequestApproved
    extends WriteReceiptCancellationRequestSuccess {
  ReceiptCancellationRequestApproved(super.item);
}

final class ReceiptCancellationRequestRejected
    extends WriteReceiptCancellationRequestSuccess {
  ReceiptCancellationRequestRejected(super.item);
}

final class ReceiptCancellationRequestCancelled
    extends WriteReceiptCancellationRequestSuccess {
  ReceiptCancellationRequestCancelled(super.item);
}

final class WriteReceiptCancellationRequestError
    extends WriteReceiptCancellationRequestState
    with ErrorMessageMixin {
  WriteReceiptCancellationRequestError(this.error);

  @override
  final ApiError error;
}
