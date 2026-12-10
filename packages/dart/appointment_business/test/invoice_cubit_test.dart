import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> sampleInvoiceJson = <String, dynamic>{
  'id': 'inv-1',
  'docNumber': 'FAC-000001',
  'clientId': 'client-1',
  'clientInfo': {
    'id': 'client-1',
    'fullName': 'María López',
    'phone': '+521111111111',
    'email': 'maria@example.com',
  },
  'appointmentId': 'appt-1',
  'saleItems': [
    {
      'product': {'id': 'prod-1', 'name': 'Café', 'hasIva': true},
      'quantity': 2,
      'price': 500,
      'subTotal': 1000,
      'totalDiscount': 100,
      'iva': 135,
      'total': 1035,
    },
  ],
  'description': 'Venta',
  'status': 'draft',
  'financialStatus': 'pending',
  'paymentType': 'cash',
  'bankReference': '',
  'paymentDetail': null,
  'mixedPayments': [],
  'discountType': null,
  'discountValue': 0,
  'itemDiscounts': 100,
  'invoiceDiscount': 0,
  'subTotal': 1000,
  'totalIva': 135,
  'totalCost': 600,
  'total': 1035,
  'amountPaid': 0,
  'paidAt': null,
  'completedAt': null,
  'cancelledAt': null,
  'cancellationReason': null,
  'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana Pérez'},
  'completedBy': null,
  'cancelledBy': null,
  'searchPrefixes': ['FAC'],
  'createdAt': 1000,
  'updatedAt': 1000,
  'isDeleted': false,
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

class FakeInvoicesDataSource extends FakeHttpService
    implements InvoicesDataSource {
  List<Map<String, dynamic>> listResult = [sampleInvoiceJson];
  List<Map<String, dynamic>> byClientResult = [sampleInvoiceJson];
  List<Map<String, dynamic>> pendingResult = [sampleInvoiceJson];

  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? getByDocNumberResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? completeResult;
  Map<String, dynamic>? cancelResult;

  Object? createError;
  Object? updateError;
  Object? completeError;
  Object? cancelError;
  Object? listError;
  Object? byClientError;
  Object? pendingError;

  bool getByIdReturnsNull = false;
  bool getByDocNumberReturnsNull = false;
  bool updateReturnsNull = false;

  InvoiceQueryParams? lastQueryParams;
  String? lastGetById;
  String? lastDocNumber;
  String? lastByClientId;
  String? lastPendingClientId;
  int? lastLimit;
  int? lastOffset;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;
  String? lastCompleteId;
  String? lastCancelId;
  String? lastCancelReason;

  @override
  Future<Map<String, dynamic>> createInvoice(
    Map<String, dynamic> invoice,
  ) async {
    lastCreateBody = invoice;
    if (createError != null) throw createError!;
    return createResult ??
        {'id': 'inv-created', 'createdAt': 1, ...sampleInvoiceJson, ...invoice};
  }

  @override
  Future<Map<String, dynamic>> getAllInvoices({
    InvoiceQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>> getInvoiceTotals({
    InvoiceQueryParams? params,
  }) async {
    return const {
      'count': 0,
      'total': 0,
      'totalCost': 0,
      'amountPaid': 0,
      'totalRemaining': 0,
    };
  }

  @override
  Future<Map<String, dynamic>> getInvoiceTotalsByPaymentType({
    InvoiceQueryParams? params,
  }) async {
    return const {'count': 0, 'data': []};
  }

  @override
  Future<Map<String, dynamic>> getProductSales() async {
    return const {'count': 0, 'data': []};
  }

  @override
  Future<Map<String, dynamic>> getInvoicesByProduct(
    String productId, {
    int? limit,
    int? offset,
  }) async {
    return const {'count': 0, 'data': []};
  }

  @override
  Future<Map<String, dynamic>> getProductSalesTotal(String productId) async {
    return const {
      'productId': '',
      'name': '',
      'quantity': 0,
      'total': 0,
      'totalCost': 0,
    };
  }

  @override
  Future<Map<String, dynamic>?> getInvoiceById(String invoiceId) async {
    lastGetById = invoiceId;
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleInvoiceJson;
  }

  @override
  Future<Map<String, dynamic>?> getInvoiceByDocNumber(String docNumber) async {
    lastDocNumber = docNumber;
    if (getByDocNumberReturnsNull) return null;
    return getByDocNumberResult ?? sampleInvoiceJson;
  }

  @override
  Future<Map<String, dynamic>> getInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    lastByClientId = clientId;
    lastLimit = limit;
    lastOffset = offset;
    if (byClientError != null) throw byClientError!;
    return {'count': byClientResult.length, 'data': byClientResult};
  }

  @override
  Future<Map<String, dynamic>> getPendingInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    lastPendingClientId = clientId;
    lastLimit = limit;
    lastOffset = offset;
    if (pendingError != null) throw pendingError!;
    return {'count': pendingResult.length, 'data': pendingResult};
  }

  @override
  Future<Map<String, dynamic>?> updateInvoiceById(
    String invoiceId,
    Map<String, dynamic> invoice,
  ) async {
    lastUpdateBody = invoice;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ?? {...sampleInvoiceJson, ...invoice};
  }

  @override
  Future<Map<String, dynamic>> completeInvoice(String invoiceId) async {
    lastCompleteId = invoiceId;
    if (completeError != null) throw completeError!;
    return completeResult ??
        {...sampleInvoiceJson, 'status': InvoiceStatus.completed};
  }

  @override
  Future<Map<String, dynamic>> cancelInvoice(
    String invoiceId, {
    String? reason,
  }) async {
    lastCancelId = invoiceId;
    lastCancelReason = reason;
    if (cancelError != null) throw cancelError!;
    return cancelResult ??
        {
          ...sampleInvoiceJson,
          'status': InvoiceStatus.cancelled,
          'cancellationReason': ?reason,
        };
  }
}

void main() {
  group('ReadInvoiceCubit', () {
    test('estado inicial y getAll emite Loading -> Success', () async {
      final dataSource = FakeInvoicesDataSource()
        ..listResult = [
          sampleInvoiceJson,
          {...sampleInvoiceJson, 'id': 'inv-2', 'docNumber': 'FAC-000002'},
        ];
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      expect(cubit.state, isA<ReadInvoiceInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceSuccess,
      ]);
      final success = states.last as ReadInvoiceSuccess;
      expect(success.items.map((i) => i.id), ['inv-1', 'inv-2']);
      expect(success.newItems, isEmpty);
      expect(success.updatedItems, isEmpty);
      expect(success.deletedItems, isEmpty);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll reenvía los filtros de InvoiceQueryParams', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);
      const params = InvoiceQueryParams(
        status: InvoiceStatus.completed,
        clientId: 'client-1',
        excludeCancelled: true,
        limit: 10,
        offset: 20,
      );

      await _collectStates(cubit, () => cubit.getAll(params: params));

      expect(dataSource.lastQueryParams, same(params));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll con estado Success emite Refreshing -> Success', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadInvoiceRefreshing,
        ReadInvoiceSuccess,
      ]);
      expect((states.first as ReadInvoiceRefreshing).items, hasLength(1));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById emite Loading -> Success y Error si no existe', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      final found = await _collectStates(cubit, () => cubit.getById('inv-1'));
      expect(found.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceSuccess,
      ]);
      expect((found.last as ReadInvoiceSuccess).items.single.id, 'inv-1');
      expect(dataSource.lastGetById, 'inv-1');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('desconocido'),
      );
      expect(missing.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceError,
      ]);
      final error = missing.last as ReadInvoiceError;
      expect(error.error.code, 'INVOICE_NOT_FOUND');
      expect(error.message, defaultErrorMessages['INVOICE_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getByDocNumber emite Success y Error si no existe', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      final found = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('FAC-000001'),
      );
      expect(found.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceSuccess,
      ]);
      expect(
        (found.last as ReadInvoiceSuccess).items.single.docNumber,
        'FAC-000001',
      );
      expect(dataSource.lastDocNumber, 'FAC-000001');

      dataSource.getByDocNumberReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('FAC-999999'),
      );
      expect(missing.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceError,
      ]);
      expect(
        (missing.last as ReadInvoiceError).error.code,
        'INVOICE_NOT_FOUND',
      );

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getByClient y getPendingByClient parsean ListResponse', () async {
      final dataSource = FakeInvoicesDataSource()
        ..byClientResult = [
          sampleInvoiceJson,
          {...sampleInvoiceJson, 'id': 'inv-2'},
        ]
        ..pendingResult = [
          {...sampleInvoiceJson, 'id': 'inv-pending'},
        ];
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      final byClient = await _collectStates(
        cubit,
        () => cubit.getByClient('client-1', limit: 5, offset: 10),
      );
      expect(byClient.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceSuccess,
      ]);
      expect((byClient.last as ReadInvoiceSuccess).items.map((i) => i.id), [
        'inv-1',
        'inv-2',
      ]);
      expect(dataSource.lastByClientId, 'client-1');
      expect(dataSource.lastLimit, 5);
      expect(dataSource.lastOffset, 10);

      final pending = await _collectStates(
        cubit,
        () => cubit.getPendingByClient('client-1', limit: 3, offset: 0),
      );
      expect(pending.map((s) => s.runtimeType), [
        ReadInvoiceRefreshing,
        ReadInvoiceSuccess,
      ]);
      expect((pending.last as ReadInvoiceSuccess).items.map((i) => i.id), [
        'inv-pending',
      ]);
      expect(dataSource.lastPendingClientId, 'client-1');
      expect(dataSource.lastLimit, 3);
      expect(dataSource.lastOffset, 0);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un BadRequestException se traduce a ApiError', () async {
      final dataSource = FakeInvoicesDataSource()
        ..listError = BadRequestException({
          'code': 'INVOICE_NOT_DRAFT',
          'reason': 'Solo se pueden editar facturas en borrador.',
        }, 400);
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadInvoiceLoading,
        ReadInvoiceError,
      ]);
      final error = states.last as ReadInvoiceError;
      expect(error.error.code, 'INVOICE_NOT_DRAFT');
      expect(error.message, defaultErrorMessages['INVOICE_NOT_DRAFT']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteInvoiceCubit', () {
    test(
      'create/update/complete/cancel resetean a Initial y actualizan cache',
      () async {
        final dataSource = FakeInvoicesDataSource()
          ..createResult = {
            ...sampleInvoiceJson,
            'id': 'inv-new',
            'docNumber': 'FAC-000099',
          }
          ..updateResult = {...sampleInvoiceJson, 'description': 'Actualizada'}
          ..completeResult = {
            ...sampleInvoiceJson,
            'status': InvoiceStatus.completed,
            'financialStatus': FinancialStatus.paid,
          }
          ..cancelResult = {
            ...sampleInvoiceJson,
            'status': InvoiceStatus.cancelled,
            'cancellationReason': 'Cliente desistió',
          };
        final repository = InvoicesRepository(dataSource);
        final readCubit = ReadInvoiceCubit(repository);
        final writeCubit = WriteInvoiceCubit(repository);

        await readCubit.getAll();
        await _pumpEventQueue();

        final created = await _collectStates(
          writeCubit,
          () => writeCubit.create(const CreateInvoice(clientId: 'client-1')),
        );
        expect(created.map((s) => s.runtimeType), [
          WritingInvoice,
          InvoiceCreated,
          WriteInvoiceInitial,
        ]);
        expect((created[1] as InvoiceCreated).item.id, 'inv-new');
        expect(dataSource.lastCreateBody!['clientId'], 'client-1');
        await _pumpEventQueue();
        var readState = readCubit.state as ReadInvoiceSuccess;
        expect(readState.newItems.map((i) => i.id), ['inv-new']);

        final updated = await _collectStates(
          writeCubit,
          () => writeCubit.update(
            'inv-1',
            const UpdateInvoice(description: 'Actualizada'),
          ),
        );
        expect(updated.map((s) => s.runtimeType), [
          WritingInvoice,
          InvoiceUpdated,
          WriteInvoiceInitial,
        ]);
        expect(dataSource.lastUpdateBody, {'description': 'Actualizada'});
        await _pumpEventQueue();
        readState = readCubit.state as ReadInvoiceSuccess;
        expect(
          readState.items.firstWhere((i) => i.id == 'inv-1').description,
          'Actualizada',
        );
        expect(readState.updatedItems.single.id, 'inv-1');

        final completed = await _collectStates(
          writeCubit,
          () => writeCubit.complete('inv-1'),
        );
        expect(completed.map((s) => s.runtimeType), [
          WritingInvoice,
          InvoiceCompleted,
          WriteInvoiceInitial,
        ]);
        expect(dataSource.lastCompleteId, 'inv-1');
        expect(
          (completed[1] as InvoiceCompleted).item.status,
          InvoiceStatus.completed,
        );
        await _pumpEventQueue();
        readState = readCubit.state as ReadInvoiceSuccess;
        expect(
          readState.items.firstWhere((i) => i.id == 'inv-1').status,
          InvoiceStatus.completed,
        );

        final cancelled = await _collectStates(
          writeCubit,
          () => writeCubit.cancel('inv-1', reason: 'Cliente desistió'),
        );
        expect(cancelled.map((s) => s.runtimeType), [
          WritingInvoice,
          InvoiceCancelled,
          WriteInvoiceInitial,
        ]);
        expect(dataSource.lastCancelId, 'inv-1');
        expect(dataSource.lastCancelReason, 'Cliente desistió');
        expect(
          (cancelled[1] as InvoiceCancelled).item.status,
          InvoiceStatus.cancelled,
        );
        await _pumpEventQueue();
        readState = readCubit.state as ReadInvoiceSuccess;
        expect(
          readState.items.firstWhere((i) => i.id == 'inv-1').status,
          InvoiceStatus.cancelled,
        );

        await readCubit.close();
        await writeCubit.close();
        repository.disposeReactiveRepo();
      },
    );

    test('update de un id inexistente emite Error', () async {
      final dataSource = FakeInvoicesDataSource()..updateReturnsNull = true;
      final repository = InvoicesRepository(dataSource);
      final cubit = WriteInvoiceCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.update('missing', const UpdateInvoice(description: 'X')),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingInvoice,
        WriteInvoiceError,
      ]);
      final error = states.last as WriteInvoiceError;
      expect(error.error.code, 'INVOICE_NOT_FOUND');
      expect(error.message, defaultErrorMessages['INVOICE_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un code del backend expone el mensaje amigable del mapa', () async {
      final dataSource = FakeInvoicesDataSource()
        ..createError = BadRequestException({
          'code': 'INVOICE_EMPTY_ITEMS',
          'reason': 'La factura no tiene ítems.',
        }, 400);
      final repository = InvoicesRepository(dataSource);
      final cubit = WriteInvoiceCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(const CreateInvoice(clientId: 'client-1')),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingInvoice,
        WriteInvoiceError,
      ]);
      final error = states.last as WriteInvoiceError;
      expect(error.error.code, 'INVOICE_EMPTY_ITEMS');
      expect(error.message, defaultErrorMessages['INVOICE_EMPTY_ITEMS']);
      expect(error.message, isNot(contains('INVOICE_EMPTY_ITEMS')));

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('InvoicesRepository', () {
    test('reacciona a created/updated sin refetch', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      final cubit = ReadInvoiceCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final created = InvoiceInDb.fromJson({
        ...sampleInvoiceJson,
        'id': 'inv-new',
      });
      repository.notifyItemCreated(created);
      await _pumpEventQueue();

      var success = cubit.state as ReadInvoiceSuccess;
      expect(success.items.first.id, 'inv-new');
      expect(success.newItems.map((i) => i.id), ['inv-new']);

      final updated = InvoiceInDb.fromJson({
        ...sampleInvoiceJson,
        'description': 'Notificada',
      });
      repository.notifyItemUpdated(updated);
      await _pumpEventQueue();

      success = cubit.state as ReadInvoiceSuccess;
      expect(
        success.items.firstWhere((i) => i.id == 'inv-1').description,
        'Notificada',
      );
      expect(success.updatedItems.map((i) => i.id), ['inv-1']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test(
      'getInvoicesByClient y getPendingInvoicesByClient parsean la lista',
      () async {
        final dataSource = FakeInvoicesDataSource()
          ..byClientResult = [
            sampleInvoiceJson,
            {...sampleInvoiceJson, 'id': 'inv-2'},
          ]
          ..pendingResult = [
            {...sampleInvoiceJson, 'id': 'inv-pending'},
          ];
        final repository = InvoicesRepository(dataSource);

        final byClient = await repository.getInvoicesByClient(
          'client-1',
          limit: 10,
          offset: 5,
        );
        expect(byClient.map((i) => i.id), ['inv-1', 'inv-2']);
        expect(dataSource.lastByClientId, 'client-1');
        expect(dataSource.lastLimit, 10);
        expect(dataSource.lastOffset, 5);

        final pending = await repository.getPendingInvoicesByClient('client-1');
        expect(pending.map((i) => i.id), ['inv-pending']);
        expect(dataSource.lastPendingClientId, 'client-1');

        repository.disposeReactiveRepo();
      },
    );

    test('getAllInvoices parsea {count, data} y reenvía params', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      const params = InvoiceQueryParams(financialStatus: 'pending', limit: 2);

      final invoices = await repository.getAllInvoices(params: params);

      expect(invoices.map((i) => i.id), ['inv-1']);
      expect(dataSource.lastQueryParams, same(params));

      repository.disposeReactiveRepo();
    });

    test('complete y cancel notifican updated', () async {
      final dataSource = FakeInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      final events = <RepoEvent<InvoiceInDb>>[];
      final subscription = repository.eventStream.listen(events.add);

      await repository.completeInvoice('inv-1');
      await repository.cancelInvoice('inv-1', reason: 'Duplicada');
      await _pumpEventQueue();
      await subscription.cancel();

      expect(events, hasLength(2));
      expect(
        events.every((event) => event is RepoItemUpdated<InvoiceInDb>),
        isTrue,
      );
      expect(dataSource.lastCompleteId, 'inv-1');
      expect(dataSource.lastCancelReason, 'Duplicada');

      repository.disposeReactiveRepo();
    });
  });
}
