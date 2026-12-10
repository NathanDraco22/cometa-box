import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> sampleBankAccountJson = <String, dynamic>{
  'id': 'ba-1',
  'bankCode': 'HN_BAC',
  'bankName': 'BAC Credomatic Honduras',
  'countryCode': 'HN',
  'accountName': 'BAC Ventas POS',
  'holderName': 'Inversiones Neptuno S.A.',
  'accountNumber': '741234567',
  'isActive': true,
  'searchPrefixes': ['bac', 'ventas'],
  'createdAt': 1000,
  'updatedAt': null,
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

class FakeBankAccountsDataSource extends FakeHttpService
    implements BankAccountsDataSource {
  List<Map<String, dynamic>> listResult = [sampleBankAccountJson];
  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? deleteResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;

  bool getByIdReturnsNull = false;

  BankAccountQueryParams? lastQueryParams;
  String? lastGetById;
  String? lastUpdateId;
  String? lastDeleteId;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;

  @override
  Future<Map<String, dynamic>> createBankAccount(
    Map<String, dynamic> bankAccount,
  ) async {
    lastCreateBody = bankAccount;
    if (createError != null) throw createError!;
    return createResult ??
        {...sampleBankAccountJson, 'id': 'ba-created', ...bankAccount};
  }

  @override
  Future<Map<String, dynamic>> getAllBankAccounts({
    BankAccountQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>?> getBankAccountById(
    String bankAccountId,
  ) async {
    lastGetById = bankAccountId;
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleBankAccountJson;
  }

  @override
  Future<Map<String, dynamic>> updateBankAccountById(
    String bankAccountId,
    Map<String, dynamic> body,
  ) async {
    lastUpdateId = bankAccountId;
    lastUpdateBody = body;
    if (updateError != null) throw updateError!;
    return updateResult ?? {...sampleBankAccountJson, ...body};
  }

  @override
  Future<Map<String, dynamic>> deleteBankAccountById(
    String bankAccountId,
  ) async {
    lastDeleteId = bankAccountId;
    if (deleteError != null) throw deleteError!;
    return deleteResult ?? {...sampleBankAccountJson, 'isDeleted': true};
  }
}

void main() {
  group('ReadBankAccountCubit', () {
    test('getAll emite Loading -> Success', () async {
      final dataSource = FakeBankAccountsDataSource()
        ..listResult = [
          sampleBankAccountJson,
          {...sampleBankAccountJson, 'id': 'ba-2'},
        ];
      final repository = BankAccountsRepository(dataSource);
      final cubit = ReadBankAccountCubit(repository);

      expect(cubit.state, isA<ReadBankAccountInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadBankAccountLoading,
        ReadBankAccountSuccess,
      ]);
      final success = states.last as ReadBankAccountSuccess;
      expect(success.items.map((i) => i.id), ['ba-1', 'ba-2']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll reenvía BankAccountQueryParams', () async {
      final dataSource = FakeBankAccountsDataSource();
      final repository = BankAccountsRepository(dataSource);
      final cubit = ReadBankAccountCubit(repository);
      const params = BankAccountQueryParams(
        onlyActive: true,
        limit: 10,
        offset: 20,
      );

      await _collectStates(cubit, () => cubit.getAll(params: params));

      expect(dataSource.lastQueryParams, same(params));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll sobre Success emite Refreshing -> Success', () async {
      final dataSource = FakeBankAccountsDataSource();
      final repository = BankAccountsRepository(dataSource);
      final cubit = ReadBankAccountCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadBankAccountRefreshing,
        ReadBankAccountSuccess,
      ]);
      expect((states.first as ReadBankAccountRefreshing).items, hasLength(1));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById emite Success o NOT_FOUND', () async {
      final dataSource = FakeBankAccountsDataSource();
      final repository = BankAccountsRepository(dataSource);
      final cubit = ReadBankAccountCubit(repository);

      final byId = await _collectStates(cubit, () => cubit.getById('ba-1'));
      expect(byId.map((s) => s.runtimeType), [
        ReadBankAccountLoading,
        ReadBankAccountSuccess,
      ]);
      expect(dataSource.lastGetById, 'ba-1');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('missing'),
      );
      final error = missing.last as ReadBankAccountError;
      expect(error.error.code, 'BANK_ACCOUNT_NOT_FOUND');
      expect(error.message, defaultErrorMessages['BANK_ACCOUNT_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un error HTTP se traduce a ApiError', () async {
      final dataSource = FakeBankAccountsDataSource()
        ..listError = BadRequestException({
          'code': 'BANK_ACCOUNT_INVALID',
          'reason': 'Datos inválidos.',
        }, 400);
      final repository = BankAccountsRepository(dataSource);
      final cubit = ReadBankAccountCubit(repository);

      final states = await _collectStates(cubit, cubit.getAll);

      final error = states.last as ReadBankAccountError;
      expect(error.error.code, 'BANK_ACCOUNT_INVALID');
      expect(error.message, defaultErrorMessages['BANK_ACCOUNT_INVALID']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteBankAccountCubit', () {
    test('create/update/delete resetean a Initial y notifican', () async {
      final dataSource = FakeBankAccountsDataSource()
        ..createResult = {...sampleBankAccountJson, 'id': 'ba-new'}
        ..updateResult = {
          ...sampleBankAccountJson,
          'accountName': 'BAC Caja 2',
          'updatedAt': 2000,
        }
        ..deleteResult = {
          ...sampleBankAccountJson,
          'isDeleted': true,
          'isActive': false,
          'deletedAt': 3000,
        };
      final repository = BankAccountsRepository(dataSource);
      final readCubit = ReadBankAccountCubit(repository);
      final writeCubit = WriteBankAccountCubit(repository);

      await readCubit.getAll();
      await _pumpEventQueue();

      const createAccount = CreateBankAccount(
        bankCode: 'HN_BAC',
        bankName: 'BAC Credomatic Honduras',
        accountName: 'BAC Ventas POS',
        holderName: 'Inversiones Neptuno S.A.',
      );

      final created = await _collectStates(
        writeCubit,
        () => writeCubit.create(createAccount),
      );
      expect(created.map((s) => s.runtimeType), [
        WritingBankAccount,
        BankAccountCreated,
        WriteBankAccountInitial,
      ]);
      expect((created[1] as BankAccountCreated).item.id, 'ba-new');
      expect(dataSource.lastCreateBody!['bankCode'], 'HN_BAC');
      expect(dataSource.lastCreateBody!['accountName'], 'BAC Ventas POS');
      await _pumpEventQueue();
      var readState = readCubit.state as ReadBankAccountSuccess;
      expect(readState.newItems.map((i) => i.id), ['ba-new']);

      final updated = await _collectStates(
        writeCubit,
        () => writeCubit.update(
          'ba-1',
          const UpdateBankAccount(accountName: 'BAC Caja 2'),
        ),
      );
      expect(updated.map((s) => s.runtimeType), [
        WritingBankAccount,
        BankAccountUpdated,
        WriteBankAccountInitial,
      ]);
      expect(dataSource.lastUpdateId, 'ba-1');
      expect(dataSource.lastUpdateBody, {'accountName': 'BAC Caja 2'});
      await _pumpEventQueue();
      readState = readCubit.state as ReadBankAccountSuccess;
      expect(
        readState.updatedItems
            .firstWhere((i) => i.id == 'ba-1')
            .accountName,
        'BAC Caja 2',
      );

      final deleted = await _collectStates(
        writeCubit,
        () => writeCubit.delete('ba-1'),
      );
      expect(deleted.map((s) => s.runtimeType), [
        WritingBankAccount,
        BankAccountDeleted,
        WriteBankAccountInitial,
      ]);
      expect(dataSource.lastDeleteId, 'ba-1');
      expect((deleted[1] as BankAccountDeleted).item.isDeleted, isTrue);
      await _pumpEventQueue();
      readState = readCubit.state as ReadBankAccountSuccess;
      expect(
        readState.deletedItems
            .firstWhere((i) => i.id == 'ba-1')
            .isDeleted,
        isTrue,
      );

      await readCubit.close();
      await writeCubit.close();
      repository.disposeReactiveRepo();
    });

    test('un code del backend expone el mensaje amigable', () async {
      final dataSource = FakeBankAccountsDataSource()
        ..createError = BadRequestException({
          'code': 'BANK_ACCOUNT_INVALID',
          'reason': 'Falta el titular.',
        }, 400);
      final repository = BankAccountsRepository(dataSource);
      final cubit = WriteBankAccountCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(
          const CreateBankAccount(
            bankCode: 'HN_BAC',
            bankName: 'BAC',
            accountName: 'Ventas',
            holderName: '',
          ),
        ),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingBankAccount,
        WriteBankAccountError,
      ]);
      final error = states.last as WriteBankAccountError;
      expect(error.error.code, 'BANK_ACCOUNT_INVALID');
      expect(error.message, defaultErrorMessages['BANK_ACCOUNT_INVALID']);
      expect(error.message, isNot(contains('BANK_ACCOUNT_INVALID')));

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });
}
