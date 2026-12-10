import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/receipt_model/receipt_model.dart';
import '../../domain/repositories/receipts_repository.dart';

part 'write_receipts_state.dart';

class WriteReceiptCubit extends Cubit<WriteReceiptState> {
  WriteReceiptCubit(this._repository) : super(WriteReceiptInitial());

  final ReceiptsRepository _repository;

  Future<void> create(CreateReceipt createReceipt) async {
    emit(WritingReceipt());
    try {
      final item = await _repository.createReceipt(createReceipt);
      emit(ReceiptCreated(item));
      emit(WriteReceiptInitial());
    } catch (error) {
      emit(WriteReceiptError(ApiError.fromException(error)));
    }
  }

  Future<void> cancel(String receiptId, {String? reason}) async {
    emit(WritingReceipt());
    try {
      final item = await _repository.cancelReceipt(receiptId, reason: reason);
      emit(ReceiptCancelled(item));
      emit(WriteReceiptInitial());
    } catch (error) {
      emit(WriteReceiptError(ApiError.fromException(error)));
    }
  }
}
