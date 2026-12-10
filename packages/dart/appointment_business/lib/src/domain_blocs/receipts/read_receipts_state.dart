part of 'read_receipts_cubit.dart';

sealed class ReadReceiptState {}

final class ReadReceiptInitial extends ReadReceiptState {}

final class ReadReceiptLoading extends ReadReceiptState {}

class ReadReceiptSuccess extends ReadReceiptState {
  final List<ReceiptInDb> items;
  List<ReceiptInDb> newItems;
  List<ReceiptInDb> updatedItems;
  List<ReceiptInDb> deletedItems;
  ReceiptTotals? totals;
  List<ReceiptPaymentMethodTotal> paymentMethodTotals;

  ReadReceiptSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
    this.totals,
    this.paymentMethodTotals = const [],
  });
}

final class ReadReceiptRefreshing extends ReadReceiptSuccess {
  ReadReceiptRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
    super.totals,
    super.paymentMethodTotals,
  });

  factory ReadReceiptRefreshing.fromSuccess(ReadReceiptSuccess success) =>
      ReadReceiptRefreshing(
        success.items,
        newItems: success.newItems,
        updatedItems: success.updatedItems,
        deletedItems: success.deletedItems,
        totals: success.totals,
        paymentMethodTotals: success.paymentMethodTotals,
      );
}

final class ReadReceiptError extends ReadReceiptState with ErrorMessageMixin {
  ReadReceiptError(this.error);

  @override
  final ApiError error;
}
