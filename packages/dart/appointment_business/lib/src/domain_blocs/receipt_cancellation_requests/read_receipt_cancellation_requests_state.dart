part of 'read_receipt_cancellation_requests_cubit.dart';

sealed class ReadReceiptCancellationRequestState {}

final class ReadReceiptCancellationRequestInitial
    extends ReadReceiptCancellationRequestState {}

final class ReadReceiptCancellationRequestLoading
    extends ReadReceiptCancellationRequestState {}

class ReadReceiptCancellationRequestSuccess
    extends ReadReceiptCancellationRequestState {
  final List<ReceiptCancellationRequestInDb> items;
  List<ReceiptCancellationRequestInDb> newItems;
  List<ReceiptCancellationRequestInDb> updatedItems;
  List<ReceiptCancellationRequestInDb> deletedItems;

  ReadReceiptCancellationRequestSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadReceiptCancellationRequestRefreshing
    extends ReadReceiptCancellationRequestSuccess {
  ReadReceiptCancellationRequestRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadReceiptCancellationRequestRefreshing.fromSuccess(
    ReadReceiptCancellationRequestSuccess success,
  ) => ReadReceiptCancellationRequestRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
  );
}

final class ReadReceiptCancellationRequestError
    extends ReadReceiptCancellationRequestState
    with ErrorMessageMixin {
  ReadReceiptCancellationRequestError(this.error);

  @override
  final ApiError error;
}
