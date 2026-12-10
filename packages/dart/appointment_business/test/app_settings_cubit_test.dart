import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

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

/// Data source en memoria para no tocar HTTP en los tests.
class _FakeAppSettingsDataSource extends FakeHttpService
    implements AppSettingsDataSource {
  Map<String, dynamic> settingsJson = <String, dynamic>{
    'generalChatId': 'chat-1',
    'currency': 'NIO',
    'currencySymbol': r'C$',
    'secondaryCurrency': 'USD',
    'secondaryCurrencySymbol': r'$',
    'exchangeRate': 36.5,
    'createdAt': 1,
  };

  Object? getError;
  Object? updateError;

  Map<String, dynamic>? lastUpdateBody;
  int getCalls = 0;

  @override
  Future<Map<String, dynamic>> getAppSettings() async {
    getCalls++;
    if (getError != null) throw getError!;
    return Map<String, dynamic>.from(settingsJson);
  }

  @override
  Future<Map<String, dynamic>> updateAppSettings(
    Map<String, dynamic> body,
  ) async {
    lastUpdateBody = body;
    if (updateError != null) throw updateError!;
    settingsJson = <String, dynamic>{
      ...settingsJson,
      ...body,
      'updatedAt': 999,
    };
    return Map<String, dynamic>.from(settingsJson);
  }
}

void main() {
  late _FakeAppSettingsDataSource dataSource;
  late AppSettingsRepository repository;
  late AppSettingsCubit cubit;

  setUp(() {
    dataSource = _FakeAppSettingsDataSource();
    repository = AppSettingsRepository(dataSource);
    cubit = AppSettingsCubit(repository);
  });

  tearDown(() async {
    await cubit.close();
  });

  group('AppSettingsCubit', () {
    test('estado inicial y load emite Loading -> Loaded', () async {
      expect(cubit.state, isA<AppSettingsInitial>());
      expect(cubit.currentSettings, isNull);

      final states = await _collectStates(cubit, cubit.load);

      expect(states.map((s) => s.runtimeType), [
        AppSettingsLoading,
        AppSettingsLoaded,
      ]);
      final loaded = states.last as AppSettingsLoaded;
      expect(loaded.settings.generalChatId, 'chat-1');
      expect(cubit.currentSettings, loaded.settings);
      expect(repository.currentSettings, loaded.settings);
      expect(cubit.policy.exchangeRate, 36.5);
    });

    test('load con error emite AppSettingsError con ApiError', () async {
      dataSource.getError = BadRequestException(<String, dynamic>{
        'code': 'CLIENT_ERROR',
      }, 400);

      final states = await _collectStates(cubit, cubit.load);

      expect(states.map((s) => s.runtimeType), [
        AppSettingsLoading,
        AppSettingsError,
      ]);
      final errorState = states.last as AppSettingsError;
      expect(errorState.error.code, 'CLIENT_ERROR');
      expect(errorState.lastSettings, isNull);
      expect(cubit.currentSettings, isNull);
    });

    test('update emite Saving -> Loaded y actualiza la caché', () async {
      await cubit.load();
      final previous = cubit.currentSettings!;

      final states = await _collectStates(
        cubit,
        () => cubit.update(
          const UpdateAppSetting(
            taxRate: 10.0,
            priceLabels: UpdatePriceLabelsSettings(price1: 'Unitario'),
          ),
        ),
      );

      expect(states.map((s) => s.runtimeType), [
        AppSettingsSaving,
        AppSettingsLoaded,
      ]);
      final saving = states.first as AppSettingsSaving;
      expect(saving.currentSettings, previous);

      expect(dataSource.lastUpdateBody, {
        'taxRate': 10.0,
        'priceLabels': {'price1': 'Unitario'},
      });

      final loaded = states.last as AppSettingsLoaded;
      expect(loaded.settings.taxRate, 10.0);
      expect(loaded.settings.priceLabels.price1, 'Unitario');
      expect(loaded.settings.updatedAt, 999);
      expect(cubit.currentSettings, loaded.settings);
      expect(repository.currentSettings, loaded.settings);
    });

    test('update sin cargar primero ejecuta load', () async {
      final states = await _collectStates(
        cubit,
        () => cubit.update(const UpdateAppSetting(taxName: 'IGV')),
      );

      expect(states.map((s) => s.runtimeType), [
        AppSettingsLoading,
        AppSettingsLoaded,
        AppSettingsSaving,
        AppSettingsLoaded,
      ]);
      expect(dataSource.getCalls, 1);
      expect(cubit.currentSettings!.taxName, 'IGV');
    });

    test('update con error devuelve false y conserva lastSettings', () async {
      await cubit.load();
      final previous = cubit.currentSettings!;
      dataSource.updateError = BadRequestException(<String, dynamic>{
        'code': 'CLIENT_ERROR',
      }, 400);

      late bool result;
      final states = await _collectStates(cubit, () async {
        result = await cubit.update(const UpdateAppSetting(taxRate: 5.0));
      });

      expect(result, isFalse);
      expect(states.map((s) => s.runtimeType), [
        AppSettingsSaving,
        AppSettingsError,
      ]);
      final errorState = states.last as AppSettingsError;
      expect(errorState.error.code, 'CLIENT_ERROR');
      expect(errorState.lastSettings, previous);
      expect(cubit.currentSettings, previous);
      expect(repository.currentSettings, previous);
      expect(errorState.message, isNotEmpty);
    });

    test('clear limpia la caché y vuelve a Initial', () async {
      await cubit.load();
      expect(repository.currentSettings, isNotNull);

      cubit.clear();

      expect(cubit.state, isA<AppSettingsInitial>());
      expect(cubit.currentSettings, isNull);
      expect(repository.currentSettings, isNull);
    });

    test('policy usa defaults cuando no hay configuración', () {
      expect(
        cubit.policy.paymentAvailability,
        SecondaryCurrencyAvailability.disabled,
      );
      expect(cubit.policy.settings, AppSettingModel.defaults);
    });
  });
}
