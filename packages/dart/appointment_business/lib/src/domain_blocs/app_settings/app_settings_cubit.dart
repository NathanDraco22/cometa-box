import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../core/policies/app_settings/app_settings.dart';
import '../../domain/models/app_setting/app_setting.dart';
import '../../domain/repositories/app_settings_repository.dart';

part 'app_settings_state.dart';

/// Cubit único para la configuración global (documento singleton).
class AppSettingsCubit extends Cubit<AppSettingsState> {
  AppSettingsCubit(this._repository) : super(AppSettingsInitial());

  final AppSettingsRepository _repository;

  /// Configuración vigente: cargada, en guardado, última conocida o cache.
  AppSettingModel? get currentSettings {
    final currentState = state;
    if (currentState is AppSettingsLoaded) return currentState.settings;
    if (currentState is AppSettingsSaving) return currentState.currentSettings;
    if (currentState is AppSettingsError) {
      return currentState.lastSettings ?? _repository.currentSettings;
    }
    return _repository.currentSettings;
  }

  /// Policy construida con la configuración vigente (o defaults).
  AppSettingsPolicy get policy =>
      AppSettingsPolicy(currentSettings ?? AppSettingModel.defaults);

  Future<void> load() async {
    emit(AppSettingsLoading());
    try {
      final settings = await _repository.getAppSettings();
      emit(AppSettingsLoaded(settings));
    } catch (error) {
      emit(
        AppSettingsError(
          ApiError.fromException(error),
          lastSettings: _repository.currentSettings,
        ),
      );
    }
  }

  /// Guarda los cambios y devuelve `true` si el backend respondió con la
  /// configuración actualizada.
  Future<bool> update(UpdateAppSetting update) async {
    var current = currentSettings;
    if (current == null) {
      await load();
      final loadedState = state;
      if (loadedState is! AppSettingsLoaded) return false;
      current = loadedState.settings;
    }

    emit(AppSettingsSaving(current));
    try {
      final settings = await _repository.updateAppSettings(update);
      emit(AppSettingsLoaded(settings));
      return true;
    } catch (error) {
      emit(
        AppSettingsError(
          ApiError.fromException(error),
          lastSettings: _repository.currentSettings ?? current,
        ),
      );
      return false;
    }
  }

  /// Limpia la caché del repositorio y vuelve al estado inicial.
  void clear() {
    _repository.clearCurrentSettings();
    emit(AppSettingsInitial());
  }
}
