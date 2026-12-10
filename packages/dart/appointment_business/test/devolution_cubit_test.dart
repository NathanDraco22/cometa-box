import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> sampleDevolutionJson = <String, dynamic>{
  'id': 'dev-1',
  'docNumber': 'DEV-000001',
  'clientId': 'client-1',
  'clientInfo': {
    'id': 'client-1',
    'fullName': 'María López',
    'phone': '555',
    'email': 'maria@example.com',
  },
  'originalInvoiceId': 'inv-1',
  'originalInvoiceDocNumber': 'FAC-000001',
  'returnedItems': [
    {
      'product': {'id': 'prod-1', 'name': 'Café', 'productType': 'item'},
      'quantity': 1,
      'cost': 100,
      'price': 500,
      'subTotal': 500,
      'total': 500,
    },
  ],
  'description': 'Producto dañado',
  'status': 'pending',
  'totalCost': 100,
  'total': 500,
  'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana Pérez'},
  'completedAt': null,
  'completedBy': null,
  'cancelledAt': null,
  'cancelledBy': null,
  'cancellationReason': null,
  'searchPrefixes': ['DEV'],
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

class FakeDevolutionsDataSource extends FakeHttpService
    implements DevolutionsDataSource {
  List<Map<String, dynamic>> listResult = [sampleDevolutionJson];
  List<Map<String, dynamic>> byInvoiceResult = [sampleDevolutionJson];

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
  Object? byInvoiceError;

  bool getByIdReturnsNull = false;
  bool getByDocNumberReturnsNull = false;
  bool updateReturnsNull = false;

  DevolutionQueryParams? lastQueryParams;
  String? lastGetById;
  String? lastDocNumber;
  String? lastByInvoiceId;
  int? lastLimit;
  int? lastOffset;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;
  String? lastCompleteId;
  String? lastCancelId;
  String? lastCancelReason;

  @override
  Future<Map<String, dynamic>> createDevolution(
    Map<String, dynamic> devolution,
  ) async {
    lastCreateBody = devolution;
    if (createError != null) throw createError!;
    return createResult ??
        {
          'id': 'dev-created',
          'createdAt': 1,
          ...sampleDevolutionJson,
          ...devolution,
        };
  }

  @override
  Future<Map<String, dynamic>> getAllDevolutions({
    DevolutionQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>> getDevolutionsByInvoice(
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
  Future<Map<String, dynamic>?> getDevolutionByDocNumber(
    String docNumber,
  ) async {
    lastDocNumber = docNumber;
    if (getByDocNumberReturnsNull) return null;
    return getByDocNumberResult ?? sampleDevolutionJson;
  }

  @override
  Future<Map<String, dynamic>?> getDevolutionById(String devolutionId) async {
    lastGetById = devolutionId;
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleDevolutionJson;
  }

  @override
  Future<Map<String, dynamic>?> updateDevolutionById(
    String devolutionId,
    Map<String, dynamic> devolution,
  ) async {
    lastUpdateBody = devolution;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ?? {...sampleDevolutionJson, ...devolution};
  }

  @override
  Future<Map<String, dynamic>?> updateDevolution(
    String devolutionId,
    Map<String, dynamic> devolution,
  ) {
    return updateDevolutionById(devolutionId, devolution);
  }

  @override
  Future<Map<String, dynamic>> completeDevolution(String devolutionId) async {
    lastCompleteId = devolutionId;
    if (completeError != null) throw completeError!;
    return completeResult ??
        {...sampleDevolutionJson, 'status': DevolutionStatus.completed};
  }

  @override
  Future<Map<String, dynamic>> cancelDevolution(
    String devolutionId, {
    String? reason,
  }) async {
    lastCancelId = devolutionId;
    lastCancelReason = reason;
    if (cancelError != null) throw cancelError!;
    return cancelResult ??
        {
          ...sampleDevolutionJson,
          'status': DevolutionStatus.cancelled,
          'cancellationReason': ?reason,
        };
  }
}

void main() {
  group('ReadDevolutionCubit', () {
    test('getAll emite Loading -> Success', () async {
      final dataSource = FakeDevolutionsDataSource()
        ..listResult = [
          sampleDevolutionJson,
          {...sampleDevolutionJson, 'id': 'dev-2', 'docNumber': 'DEV-000002'},
        ];
      final repository = DevolutionsRepository(dataSource);
      final cubit = ReadDevolutionCubit(repository);

      expect(cubit.state, isA<ReadDevolutionInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadDevolutionLoading,
        ReadDevolutionSuccess,
      ]);
      final success = states.last as ReadDevolutionSuccess;
      expect(success.items.map((i) => i.id), ['dev-1', 'dev-2']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll reenvía DevolutionQueryParams y refresca', () async {
      final dataSource = FakeDevolutionsDataSource();
      final repository = DevolutionsRepository(dataSource);
      final cubit = ReadDevolutionCubit(repository);
      const params = DevolutionQueryParams(
        clientId: 'client-1',
        status: DevolutionStatus.pending,
        excludeCancelled: true,
        limit: 10,
        offset: 20,
      );

      await _collectStates(cubit, () => cubit.getAll(params: params));
      expect(dataSource.lastQueryParams, same(params));

      final refreshing = await _collectStates(cubit, cubit.getAll);
      expect(refreshing.map((s) => s.runtimeType), [
        ReadDevolutionRefreshing,
        ReadDevolutionSuccess,
      ]);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getByInvoice reenvía id y paginación', () async {
      final dataSource = FakeDevolutionsDataSource();
      final repository = DevolutionsRepository(dataSource);
      final cubit = ReadDevolutionCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.getByInvoice('inv-1', limit: 5, offset: 10),
      );

      expect(states.map((s) => s.runtimeType), [
        ReadDevolutionLoading,
        ReadDevolutionSuccess,
      ]);
      expect(dataSource.lastByInvoiceId, 'inv-1');
      expect(dataSource.lastLimit, 5);
      expect(dataSource.lastOffset, 10);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById y getByDocNumber emiten Success o Error', () async {
      final dataSource = FakeDevolutionsDataSource();
      final repository = DevolutionsRepository(dataSource);
      final cubit = ReadDevolutionCubit(repository);

      final byId = await _collectStates(cubit, () => cubit.getById('dev-1'));
      expect(byId.map((s) => s.runtimeType), [
        ReadDevolutionLoading,
        ReadDevolutionSuccess,
      ]);
      expect(dataSource.lastGetById, 'dev-1');

      final byDoc = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('DEV-000001'),
      );
      expect(byDoc.map((s) => s.runtimeType), [
        ReadDevolutionLoading,
        ReadDevolutionSuccess,
      ]);
      expect(dataSource.lastDocNumber, 'DEV-000001');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('missing'),
      );
      final error = missing.last as ReadDevolutionError;
      expect(error.error.code, 'DEVOLUTION_NOT_FOUND');
      expect(error.message, defaultErrorMessages['DEVOLUTION_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteDevolutionCubit', () {
    test('create/complete/cancel resetean y actualizan cache', () async {
      final dataSource = FakeDevolutionsDataSource()
        ..createResult = {
          ...sampleDevolutionJson,
          'id': 'dev-new',
          'docNumber': 'DEV-000099',
        }
        ..completeResult = {
          ...sampleDevolutionJson,
          'status': DevolutionStatus.completed,
          'completedAt': 2000,
        }
        ..cancelResult = {
          ...sampleDevolutionJson,
          'status': DevolutionStatus.cancelled,
          'cancellationReason': 'Error de captura',
        };
      final repository = DevolutionsRepository(dataSource);
      final readCubit = ReadDevolutionCubit(repository);
      final writeCubit = WriteDevolutionCubit(repository);

      await readCubit.getAll();
      await _pumpEventQueue();

      const createDevolution = CreateDevolution(
        clientId: 'client-1',
        originalInvoiceId: 'inv-1',
        returnedItems: [
          SaleItem(product: ProductItem(id: 'prod-1'), quantity: 1),
        ],
        description: 'Producto dañado',
        status: DevolutionStatus.pending,
      );

      final created = await _collectStates(
        writeCubit,
        () => writeCubit.create(createDevolution),
      );
      expect(created.map((s) => s.runtimeType), [
        WritingDevolution,
        DevolutionCreated,
        WriteDevolutionInitial,
      ]);
      expect((created[1] as DevolutionCreated).item.id, 'dev-new');
      expect(dataSource.lastCreateBody!['originalInvoiceId'], 'inv-1');
      await _pumpEventQueue();
      var readState = readCubit.state as ReadDevolutionSuccess;
      expect(readState.newItems.map((i) => i.id), ['dev-new']);

      final completed = await _collectStates(
        writeCubit,
        () => writeCubit.complete('dev-1'),
      );
      expect(completed.map((s) => s.runtimeType), [
        WritingDevolution,
        DevolutionCompleted,
        WriteDevolutionInitial,
      ]);
      expect(dataSource.lastCompleteId, 'dev-1');
      expect(
        (completed[1] as DevolutionCompleted).item.status,
        DevolutionStatus.completed,
      );
      await _pumpEventQueue();
      readState = readCubit.state as ReadDevolutionSuccess;
      expect(
        readState.items.firstWhere((i) => i.id == 'dev-1').status,
        DevolutionStatus.completed,
      );

      final cancelled = await _collectStates(
        writeCubit,
        () => writeCubit.cancel('dev-1', reason: 'Error de captura'),
      );
      expect(cancelled.map((s) => s.runtimeType), [
        WritingDevolution,
        DevolutionCancelled,
        WriteDevolutionInitial,
      ]);
      expect(dataSource.lastCancelId, 'dev-1');
      expect(dataSource.lastCancelReason, 'Error de captura');
      await _pumpEventQueue();
      readState = readCubit.state as ReadDevolutionSuccess;
      expect(
        readState.items.firstWhere((i) => i.id == 'dev-1').status,
        DevolutionStatus.cancelled,
      );

      await readCubit.close();
      await writeCubit.close();
      repository.disposeReactiveRepo();
    });

    test('un code del backend expone el mensaje amigable', () async {
      final dataSource = FakeDevolutionsDataSource()
        ..createError = BadRequestException({
          'code': 'DEVOLUTION_QTY_EXCEEDS_SOLD',
          'reason': 'Cantidad inválida.',
        }, 400);
      final repository = DevolutionsRepository(dataSource);
      final cubit = WriteDevolutionCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(
          const CreateDevolution(
            clientId: 'client-1',
            originalInvoiceId: 'inv-1',
          ),
        ),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingDevolution,
        WriteDevolutionError,
      ]);
      final error = states.last as WriteDevolutionError;
      expect(error.error.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');
      expect(
        error.message,
        defaultErrorMessages['DEVOLUTION_QTY_EXCEEDS_SOLD'],
      );

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('DevolutionsRepository', () {
    test('update/complete/cancel notifican updated', () async {
      final dataSource = FakeDevolutionsDataSource();
      final repository = DevolutionsRepository(dataSource);
      final events = <RepoEvent<DevolutionInDb>>[];
      final subscription = repository.eventStream.listen(events.add);

      await repository.updateDevolutionById(
        'dev-1',
        const UpdateDevolution(description: 'Actualizada'),
      );
      await repository.completeDevolution('dev-1');
      await repository.cancelDevolution('dev-1', reason: 'Duplicada');
      await _pumpEventQueue();
      await subscription.cancel();

      expect(events, hasLength(3));
      expect(
        events.every((event) => event is RepoItemUpdated<DevolutionInDb>),
        isTrue,
      );
      expect(dataSource.lastUpdateBody, {'description': 'Actualizada'});
      expect(dataSource.lastCancelReason, 'Duplicada');

      repository.disposeReactiveRepo();
    });
  });
}
