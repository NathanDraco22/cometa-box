import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> sampleCashMovementJson = <String, dynamic>{
  'id': 'cm-1',
  'docNumber': 'MOV-000001',
  'type': 'in',
  'amount': 1000,
  'reason': 'Cobro',
  'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana Pérez'},
  'searchPrefixes': ['MOV'],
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

class FakeCashMovementsDataSource extends FakeHttpService
    implements CashMovementsDataSource {
  List<Map<String, dynamic>> listResult = [sampleCashMovementJson];
  Map<String, dynamic> totalsResult = {
    'totalIn': 1000,
    'totalOut': 0,
    'netBalance': 1000,
    'countIn': 1,
    'countOut': 0,
    'count': 1,
  };

  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? getByDocNumberResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? deleteResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;
  Object? totalsError;

  bool getByIdReturnsNull = false;
  bool getByDocNumberReturnsNull = false;

  CashMovementQueryParams? lastQueryParams;
  CashMovementQueryParams? lastTotalsParams;
  String? lastGetById;
  String? lastDocNumber;
  String? lastUpdateId;
  String? lastDeleteId;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;

  @override
  Future<Map<String, dynamic>> createCashMovement(
    Map<String, dynamic> cashMovement,
  ) async {
    lastCreateBody = cashMovement;
    if (createError != null) throw createError!;
    return createResult ??
        {
          ...sampleCashMovementJson,
          'id': 'cm-created',
          'docNumber': 'MOV-000099',
          ...cashMovement,
        };
  }

  @override
  Future<Map<String, dynamic>> getAllCashMovements({
    CashMovementQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>> getCashMovementTotals({
    CashMovementQueryParams? params,
  }) async {
    lastTotalsParams = params;
    if (totalsError != null) throw totalsError!;
    return totalsResult;
  }

  @override
  Future<Map<String, dynamic>?> getCashMovementByDocNumber(
    String docNumber,
  ) async {
    lastDocNumber = docNumber;
    if (getByDocNumberReturnsNull) return null;
    return getByDocNumberResult ?? sampleCashMovementJson;
  }

  @override
  Future<Map<String, dynamic>?> getCashMovementById(
    String cashMovementId,
  ) async {
    lastGetById = cashMovementId;
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleCashMovementJson;
  }

  @override
  Future<Map<String, dynamic>> updateCashMovement(
    String cashMovementId,
    Map<String, dynamic> body,
  ) async {
    lastUpdateId = cashMovementId;
    lastUpdateBody = body;
    if (updateError != null) throw updateError!;
    return updateResult ?? {...sampleCashMovementJson, ...body};
  }

  @override
  Future<Map<String, dynamic>> deleteCashMovement(String cashMovementId) async {
    lastDeleteId = cashMovementId;
    if (deleteError != null) throw deleteError!;
    return deleteResult ?? {...sampleCashMovementJson, 'isDeleted': true};
  }
}

void main() {
  group('ReadCashMovementCubit', () {
    test('getAll emite Loading -> Success', () async {
      final dataSource = FakeCashMovementsDataSource()
        ..listResult = [
          sampleCashMovementJson,
          {...sampleCashMovementJson, 'id': 'cm-2', 'docNumber': 'MOV-000002'},
        ];
      final repository = CashMovementsRepository(dataSource);
      final cubit = ReadCashMovementCubit(repository);

      expect(cubit.state, isA<ReadCashMovementInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadCashMovementLoading,
        ReadCashMovementSuccess,
      ]);
      final success = states.last as ReadCashMovementSuccess;
      expect(success.items.map((i) => i.id), ['cm-1', 'cm-2']);
      expect(success.totals, isNull);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll reenvía CashMovementQueryParams', () async {
      final dataSource = FakeCashMovementsDataSource();
      final repository = CashMovementsRepository(dataSource);
      final cubit = ReadCashMovementCubit(repository);
      const params = CashMovementQueryParams(
        type: 'out',
        createdBy: 'user-1',
        startDate: 1000,
        endDate: 2000,
        limit: 10,
        offset: 20,
      );

      await _collectStates(cubit, () => cubit.getAll(params: params));

      expect(dataSource.lastQueryParams, same(params));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll sobre Success emite Refreshing -> Success', () async {
      final dataSource = FakeCashMovementsDataSource();
      final repository = CashMovementsRepository(dataSource);
      final cubit = ReadCashMovementCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadCashMovementRefreshing,
        ReadCashMovementSuccess,
      ]);
      expect((states.first as ReadCashMovementRefreshing).items, hasLength(1));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById y getByDocNumber emiten Success o Error', () async {
      final dataSource = FakeCashMovementsDataSource();
      final repository = CashMovementsRepository(dataSource);
      final cubit = ReadCashMovementCubit(repository);

      final byId = await _collectStates(cubit, () => cubit.getById('cm-1'));
      expect(byId.map((s) => s.runtimeType), [
        ReadCashMovementLoading,
        ReadCashMovementSuccess,
      ]);
      expect(dataSource.lastGetById, 'cm-1');

      final byDoc = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('MOV-000001'),
      );
      expect(byDoc.map((s) => s.runtimeType), [
        ReadCashMovementLoading,
        ReadCashMovementSuccess,
      ]);
      expect(dataSource.lastDocNumber, 'MOV-000001');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('missing'),
      );
      final error = missing.last as ReadCashMovementError;
      expect(error.error.code, 'CASH_MOVEMENT_NOT_FOUND');
      expect(error.message, defaultErrorMessages['CASH_MOVEMENT_NOT_FOUND']);

      dataSource.getByDocNumberReturnsNull = true;
      final missingDoc = await _collectStates(
        cubit,
        () => cubit.getByDocNumber('MOV-999999'),
      );
      expect(
        (missingDoc.last as ReadCashMovementError).error.code,
        'CASH_MOVEMENT_NOT_FOUND',
      );

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getTotals conserva items y expone el total', () async {
      final dataSource = FakeCashMovementsDataSource()
        ..totalsResult = {
          'data': {
            'totalIn': 5000,
            'totalOut': 2000,
            'netBalance': 3000,
            'countIn': 3,
            'countOut': 2,
            'count': 5,
          },
        };
      final repository = CashMovementsRepository(dataSource);
      final cubit = ReadCashMovementCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(
        cubit,
        () =>
            cubit.getTotals(params: const CashMovementQueryParams(type: 'in')),
      );

      expect(states.map((s) => s.runtimeType), [
        ReadCashMovementRefreshing,
        ReadCashMovementSuccess,
      ]);
      final success = states.last as ReadCashMovementSuccess;
      expect(success.items, hasLength(1));
      expect(success.totals!.totalIn, 5000);
      expect(success.totals!.netBalance, 3000);
      expect(success.totals!.count, 5);
      expect(dataSource.lastTotalsParams!.type, 'in');

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un error HTTP se traduce a ApiError', () async {
      final dataSource = FakeCashMovementsDataSource()
        ..listError = BadRequestException({
          'code': 'BILLING_MODULE_DISABLED',
          'reason': 'Módulo apagado.',
        }, 400);
      final repository = CashMovementsRepository(dataSource);
      final cubit = ReadCashMovementCubit(repository);

      final states = await _collectStates(cubit, cubit.getAll);

      final error = states.last as ReadCashMovementError;
      expect(error.error.code, 'BILLING_MODULE_DISABLED');
      expect(error.message, defaultErrorMessages['BILLING_MODULE_DISABLED']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteCashMovementCubit', () {
    test(
      'create/update/delete resetean a Initial y actualizan cache',
      () async {
        final dataSource = FakeCashMovementsDataSource()
          ..createResult = {
            ...sampleCashMovementJson,
            'id': 'cm-new',
            'docNumber': 'MOV-000099',
          }
          ..updateResult = {
            ...sampleCashMovementJson,
            'reason': 'Cobro corregido',
            'updatedAt': 2000,
          }
          ..deleteResult = {
            ...sampleCashMovementJson,
            'isDeleted': true,
            'deletedAt': 3000,
          };
        final repository = CashMovementsRepository(dataSource);
        final readCubit = ReadCashMovementCubit(repository);
        final writeCubit = WriteCashMovementCubit(repository);

        await readCubit.getAll();
        await _pumpEventQueue();

        const createMovement = CreateCashMovement(
          type: CashMovementType.cashIn,
          amount: 1000,
          reason: 'Cobro',
        );

        final created = await _collectStates(
          writeCubit,
          () => writeCubit.create(createMovement),
        );
        expect(created.map((s) => s.runtimeType), [
          WritingCashMovement,
          CashMovementCreated,
          WriteCashMovementInitial,
        ]);
        expect((created[1] as CashMovementCreated).item.id, 'cm-new');
        expect(dataSource.lastCreateBody!['type'], 'in');
        expect(dataSource.lastCreateBody!['amount'], 1000);
        expect(dataSource.lastCreateBody!.containsKey('createdBy'), isFalse);
        expect(dataSource.lastCreateBody!.containsKey('docNumber'), isFalse);
        await _pumpEventQueue();
        var readState = readCubit.state as ReadCashMovementSuccess;
        expect(readState.newItems.map((i) => i.id), ['cm-new']);

        final updated = await _collectStates(
          writeCubit,
          () => writeCubit.update(
            'cm-1',
            const UpdateCashMovement(reason: 'Cobro corregido'),
          ),
        );
        expect(updated.map((s) => s.runtimeType), [
          WritingCashMovement,
          CashMovementUpdated,
          WriteCashMovementInitial,
        ]);
        expect(dataSource.lastUpdateId, 'cm-1');
        expect(dataSource.lastUpdateBody, {'reason': 'Cobro corregido'});
        expect(
          (updated[1] as CashMovementUpdated).item.reason,
          'Cobro corregido',
        );
        await _pumpEventQueue();
        readState = readCubit.state as ReadCashMovementSuccess;
        expect(
          readState.updatedItems.firstWhere((i) => i.id == 'cm-1').reason,
          'Cobro corregido',
        );

        final deleted = await _collectStates(
          writeCubit,
          () => writeCubit.delete('cm-1'),
        );
        expect(deleted.map((s) => s.runtimeType), [
          WritingCashMovement,
          CashMovementDeleted,
          WriteCashMovementInitial,
        ]);
        expect(dataSource.lastDeleteId, 'cm-1');
        expect((deleted[1] as CashMovementDeleted).item.isDeleted, isTrue);
        await _pumpEventQueue();
        readState = readCubit.state as ReadCashMovementSuccess;
        expect(
          readState.deletedItems.firstWhere((i) => i.id == 'cm-1').isDeleted,
          isTrue,
        );

        await readCubit.close();
        await writeCubit.close();
        repository.disposeReactiveRepo();
      },
    );

    test('un code del backend expone el mensaje amigable', () async {
      final dataSource = FakeCashMovementsDataSource()
        ..createError = BadRequestException({
          'code': 'CASH_MOVEMENT_EMPTY_REASON',
          'reason': 'Falta la razón.',
        }, 400);
      final repository = CashMovementsRepository(dataSource);
      final cubit = WriteCashMovementCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(const CreateCashMovement(amount: 1000)),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingCashMovement,
        WriteCashMovementError,
      ]);
      final error = states.last as WriteCashMovementError;
      expect(error.error.code, 'CASH_MOVEMENT_EMPTY_REASON');
      expect(error.message, defaultErrorMessages['CASH_MOVEMENT_EMPTY_REASON']);
      expect(error.message, isNot(contains('CASH_MOVEMENT_EMPTY_REASON')));

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });
}
