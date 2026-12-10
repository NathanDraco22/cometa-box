import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> sampleReceiptJson = <String, dynamic>{
  'id': 'rec-1',
  'docNumber': 'REC-000001',
  'clientId': 'client-1',
  'clientInfo': {
    'id': 'client-1',
    'fullName': 'María López',
    'phone': '555',
    'email': 'maria@example.com',
  },
  'appliedInvoices': [
    {'invoiceId': 'inv-1', 'docNumber': 'FAC-000001', 'amountApplied': 1000},
  ],
  'paymentMethod': 'cash',
  'bankReference': '',
  'paymentDetail': {
    'paidCurrency': 'NIO',
    'tenderedAmount': 1000,
    'exchangeRate': 1,
    'changeAmount': 0,
  },
  'total': 1000,
  'isMixedPayment': false,
  'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana Pérez'},
  'cancelledAt': null,
  'cancelledBy': null,
  'cancellationReason': null,
  'searchPrefixes': ['REC'],
  'createdAt': 1000,
  'updatedAt': 1000,
  'isDeleted': false,
  'deletedAt': null,
};

Future<void> _pumpEventQueue() async {
  for (var i = 0; i < 5; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

Future<List<S>> _collectStates<S>(
  Cubit<S> cubit,
  Future<void> Function() action,
) async {
  final states = <S>[];
  final subscription = cubit.stream.listen(states.add);
  await action();
  await _pumpEventQueue();
  await subscription.cancel();
  return states;
}

class FakeReceiptsDataSource extends FakeHttpService
    implements ReceiptsDataSource {
  List<Map<String, dynamic>> listResult = [sampleReceiptJson];
  List<Map<String, dynamic>> byInvoiceResult = [sampleReceiptJson];
  Map<String, dynamic> totalsResult = {'count': 1, 'total': 1000};
  Map<String, dynamic> totalsByMethodResult = {
    'count': 1,
    'data': [
      {'paymentMethod': 'cash', 'count': 1, 'total': 1000},
    ],
  };

  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? getByDocNumberResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? cancelResult;

  Object? createError;
  Object? cancelError;
  Object? listError;
  Object? byInvoiceError;
  Object? totalsError;
  Object? totalsByMethodError;

  bool getByIdReturnsNull = false;
  bool getByDocNumberReturnsNull = false;

  ReceiptQueryParams? lastQueryParams;
  ReceiptQueryParams? lastTotalsParams;
  ReceiptQueryParams? lastTotalsByMethodParams;
  String? lastGetById;
  String? lastDocNumber;
  String? lastByInvoiceId;
  int? lastLimit;
  int? lastOffset;
  Map<String, dynamic>? lastCreateBody;
  String? lastCancelId;
  String? lastCancelReason;

  @override
  Future<Map<String, dynamic>> createReceipt(
    Map<String, dynamic> receipt,
  ) async {
    lastCreateBody = receipt;
    if (createError != null) throw createError!;
    return createResult ??
        {'id': 'rec-created', 'createdAt': 1, ...sampleReceiptJson, ...receipt};
  }

  @override
  Future<Map<String, dynamic>> getAllReceipts({
    ReceiptQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>> getReceiptsByInvoice(
    String invoiceId, {
    int? limit,
    int? offset,
  }) async {
    lastByInvoiceId = invoiceId;
    lastLimit = limit;
    lastOffset = offset;
    if (byInvoiceError != null) throw byInvoiceError!;
    return {'count': byInvoiceResult.length, 'data': byInvoiceResult};
  }

  @override
  Future<Map<String, dynamic>> getReceiptTotals({
    ReceiptQueryParams? params,
  }) async {
    lastTotalsParams = params;
    if (totalsError != null) throw totalsError!;
    return totalsResult;
  }

  @override
  Future<Map<String, dynamic>> getReceiptTotalsByPaymentMethod({
    ReceiptQueryParams? params,
  }) async {
    lastTotalsByMethodParams = params;
    if (totalsByMethodError != null) throw totalsByMethodError!;
    return totalsByMethodResult;
  }

  @override
  Future<Map<String, dynamic>?> getReceiptByDocNumber(String docNumber) async {
    lastDocNumber = docNumber;
    if (getByDocNumberReturnsNull) return null;
    return getByDocNumberResult ?? sampleReceiptJson;
  }

  @override
  Future<Map<String, dynamic>?> getReceiptById(String receiptId) async {
    lastGetById = receiptId;
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleReceiptJson;
  }

  @override
  Future<Map<String, dynamic>> cancelReceipt(
    String receiptId, {
    String? reason,
  }) async {
    lastCancelId = receiptId;
    lastCancelReason = reason;
    if (cancelError != null) throw cancelError!;
    return cancelResult ??
        {
          ...sampleReceiptJson,
          'cancelledAt': 2000,
          'cancellationReason': ?reason,
          'isDeleted': true,
        };
  }
}

void main() {
  group('ReadReceiptCubit', () {
    test('getAll emite Loading -> Success', () async {
      final dataSource = FakeReceiptsDataSource()
        ..listResult = [
          sampleReceiptJson,
          {...sampleReceiptJson, 'id': 'rec-2', 'docNumber': 'REC-000002'},
        ];
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      expect(cubit.state, isA<ReadReceiptInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadReceiptLoading,
        ReadReceiptSuccess,
      ]);
      final success = states.last as ReadReceiptSuccess;
      expect(success.items.map((i) => i.id), ['rec-1', 'rec-2']);
      expect(success.totals, isNull);
      expect(success.paymentMethodTotals, isEmpty);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll reenvía ReceiptQueryParams', () async {
      final dataSource = FakeReceiptsDataSource();
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);
      const params = ReceiptQueryParams(
        clientId: 'client-1',
        paymentMethod: 'cash',
        excludeCancelled: true,
        limit: 10,
        offset: 20,
      );

      await _collectStates(cubit, () => cubit.getAll(params: params));

      expect(dataSource.lastQueryParams, same(params));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll sobre Success emite Refreshing -> Success', () async {
      final dataSource = FakeReceiptsDataSource();
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadReceiptRefreshing,
        ReadReceiptSuccess,
      ]);
      expect((states.first as ReadReceiptRefreshing).items, hasLength(1));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getByInvoice reenvía id y paginación', () async {
      final dataSource = FakeReceiptsDataSource()
        ..byInvoiceResult = [
          sampleReceiptJson,
          {...sampleReceiptJson, 'id': 'rec-2'},
        ];
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.getByInvoice('inv-1', limit: 5, offset: 10),
      );

      expect(states.map((s) => s.runtimeType), [
        ReadReceiptLoading,
        ReadReceiptSuccess,
      ]);
      expect((states.last as ReadReceiptSuccess).items.map((i) => i.id), [
        'rec-1',
        'rec-2',
      ]);
      expect(dataSource.lastByInvoiceId, 'inv-1');
      expect(dataSource.lastLimit, 5);
      expect(dataSource.lastOffset, 10);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById y getByDocNumber emiten Success o Error', () async {
      final dataSource = FakeReceiptsDataSource();
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      final byId = await _collectStates(cubit, () => cubit.getById('rec-1'));
      expect(byId.map((s) => s.runtimeType), [
        ReadReceiptLoading,
        ReadReceiptSuccess,
      ]);
      expect(dataSource.lastGetById, 'rec-1');

      final byDoc = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('REC-000001'),
      );
      expect(byDoc.map((s) => s.runtimeType), [
        ReadReceiptLoading,
        ReadReceiptSuccess,
      ]);
      expect(dataSource.lastDocNumber, 'REC-000001');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('missing'),
      );
      final error = missing.last as ReadReceiptError;
      expect(error.error.code, 'RECEIPT_NOT_FOUND');
      expect(error.message, defaultErrorMessages['RECEIPT_NOT_FOUND']);

      dataSource.getByDocNumberReturnsNull = true;
      final missingDoc = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('REC-999999'),
      );
      expect(
        (missingDoc.last as ReadReceiptError).error.code,
        'RECEIPT_NOT_FOUND',
      );

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getTotals conserva items y expone el total', () async {
      final dataSource = FakeReceiptsDataSource();
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(
        cubit,
        () => cubit.getTotals(
          params: const ReceiptQueryParams(clientId: 'client-1'),
        ),
      );

      expect(states.map((s) => s.runtimeType), [
        ReadReceiptRefreshing,
        ReadReceiptSuccess,
      ]);
      final success = states.last as ReadReceiptSuccess;
      expect(success.items, hasLength(1));
      expect(success.totals!.count, 1);
      expect(success.totals!.total, 1000);
      expect(dataSource.lastTotalsParams!.clientId, 'client-1');

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getTotalsByPaymentMethod parsea la lista agrupada', () async {
      final dataSource = FakeReceiptsDataSource()
        ..totalsByMethodResult = {
          'count': 2,
          'data': [
            {'paymentMethod': 'cash', 'count': 1, 'total': 500},
            {'paymentMethod': 'card', 'count': 1, 'total': 1500},
          ],
        };
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      final states = await _collectStates(
        cubit,
        cubit.getTotalsByPaymentMethod,
      );

      final success = states.last as ReadReceiptSuccess;
      expect(success.paymentMethodTotals, hasLength(2));
      expect(success.paymentMethodTotals.map((t) => t.paymentMethod), [
        'cash',
        'card',
      ]);
      expect(success.paymentMethodTotals.last.total, 1500);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un error HTTP se traduce a ApiError', () async {
      final dataSource = FakeReceiptsDataSource()
        ..listError = BadRequestException({
          'code': 'BILLING_MODULE_DISABLED',
          'reason': 'Módulo apagado.',
        }, 400);
      final repository = ReceiptsRepository(dataSource);
      final cubit = ReadReceiptCubit(repository);

      final states = await _collectStates(cubit, cubit.getAll);

      final error = states.last as ReadReceiptError;
      expect(error.error.code, 'BILLING_MODULE_DISABLED');
      expect(error.message, defaultErrorMessages['BILLING_MODULE_DISABLED']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteReceiptCubit', () {
    test('create/cancel resetean a Initial y actualizan cache', () async {
      final dataSource = FakeReceiptsDataSource()
        ..createResult = {
          ...sampleReceiptJson,
          'id': 'rec-new',
          'docNumber': 'REC-000099',
        }
        ..cancelResult = {
          ...sampleReceiptJson,
          'cancelledAt': 2000,
          'cancellationReason': 'Duplicado',
          'isDeleted': true,
        };
      final repository = ReceiptsRepository(dataSource);
      final readCubit = ReadReceiptCubit(repository);
      final writeCubit = WriteReceiptCubit(repository);

      await readCubit.getAll();
      await _pumpEventQueue();

      const createReceipt = CreateReceipt(
        clientId: 'client-1',
        appliedInvoices: [
          AppliedInvoice(
            invoiceId: 'inv-1',
            docNumber: 'FAC-000001',
            amountApplied: 1000,
          ),
        ],
        total: 1000,
      );

      final created = await _collectStates(
        writeCubit,
        () => writeCubit.create(createReceipt),
      );
      expect(created.map((s) => s.runtimeType), [
        WritingReceipt,
        ReceiptCreated,
        WriteReceiptInitial,
      ]);
      expect((created[1] as ReceiptCreated).item.id, 'rec-new');
      expect(dataSource.lastCreateBody!['clientId'], 'client-1');
      expect(dataSource.lastCreateBody!.containsKey('clientInfo'), isFalse);
      await _pumpEventQueue();
      var readState = readCubit.state as ReadReceiptSuccess;
      expect(readState.newItems.map((i) => i.id), ['rec-new']);

      final cancelled = await _collectStates(
        writeCubit,
        () => writeCubit.cancel('rec-1', reason: 'Duplicado'),
      );
      expect(cancelled.map((s) => s.runtimeType), [
        WritingReceipt,
        ReceiptCancelled,
        WriteReceiptInitial,
      ]);
      expect(dataSource.lastCancelId, 'rec-1');
      expect(dataSource.lastCancelReason, 'Duplicado');
      await _pumpEventQueue();
      readState = readCubit.state as ReadReceiptSuccess;
      expect(
        readState.updatedItems.firstWhere((i) => i.id == 'rec-1').isCancelled,
        isTrue,
      );

      await readCubit.close();
      await writeCubit.close();
      repository.disposeReactiveRepo();
    });

    test('un code del backend expone el mensaje amigable', () async {
      final dataSource = FakeReceiptsDataSource()
        ..createError = BadRequestException({
          'code': 'RECEIPT_PAYMENT_INVALID',
          'reason': 'Pago inválido.',
        }, 400);
      final repository = ReceiptsRepository(dataSource);
      final cubit = WriteReceiptCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(const CreateReceipt(clientId: 'client-1')),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingReceipt,
        WriteReceiptError,
      ]);
      final error = states.last as WriteReceiptError;
      expect(error.error.code, 'RECEIPT_PAYMENT_INVALID');
      expect(error.message, defaultErrorMessages['RECEIPT_PAYMENT_INVALID']);
      expect(error.message, isNot(contains('RECEIPT_PAYMENT_INVALID')));

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });
}
