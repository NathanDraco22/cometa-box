part of 'read_invoice_cancellation_requests_cubit.dart';

sealed class ReadInvoiceCancellationRequestState {}

final class ReadInvoiceCancellationRequestInitial
    extends ReadInvoiceCancellationRequestState {}

final class ReadInvoiceCancellationRequestLoading
    extends ReadInvoiceCancellationRequestState {}

class ReadInvoiceCancellationRequestSuccess
    extends ReadInvoiceCancellationRequestState {
  final List<InvoiceCancellationRequestInDb> items;
  List<InvoiceCancellationRequestInDb> newItems;
  List<InvoiceCancellationRequestInDb> updatedItems;
  List<InvoiceCancellationRequestInDb> deletedItems;

  ReadInvoiceCancellationRequestSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadInvoiceCancellationRequestRefreshing
    extends ReadInvoiceCancellationRequestSuccess {
  ReadInvoiceCancellationRequestRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadInvoiceCancellationRequestRefreshing.fromSuccess(
    ReadInvoiceCancellationRequestSuccess success,
  ) => ReadInvoiceCancellationRequestRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
  );
}

final class ReadInvoiceCancellationRequestError
    extends ReadInvoiceCancellationRequestState
    with ErrorMessageMixin {
  ReadInvoiceCancellationRequestError(this.error);

  @override
  final ApiError error;
}
