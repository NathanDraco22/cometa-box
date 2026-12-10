part of 'read_invoices_cubit.dart';

sealed class ReadInvoiceState {}

final class ReadInvoiceInitial extends ReadInvoiceState {}

final class ReadInvoiceLoading extends ReadInvoiceState {}

class ReadInvoiceSuccess extends ReadInvoiceState {
  final List<InvoiceInDb> items;
  List<InvoiceInDb> newItems;
  List<InvoiceInDb> updatedItems;
  List<InvoiceInDb> deletedItems;

  ReadInvoiceSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadInvoiceRefreshing extends ReadInvoiceSuccess {
  ReadInvoiceRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadInvoiceRefreshing.fromSuccess(ReadInvoiceSuccess success) =>
      ReadInvoiceRefreshing(
        success.items,
        newItems: success.newItems,
        updatedItems: success.updatedItems,
        deletedItems: success.deletedItems,
      );
}

final class ReadInvoiceError extends ReadInvoiceState with ErrorMessageMixin {
  ReadInvoiceError(this.error);

  @override
  final ApiError error;
}
