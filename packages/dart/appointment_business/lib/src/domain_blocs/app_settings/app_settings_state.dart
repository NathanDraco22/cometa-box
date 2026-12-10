part of 'app_settings_cubit.dart';

sealed class AppSettingsState {}

final class AppSettingsInitial extends AppSettingsState {}

final class AppSettingsLoading extends AppSettingsState {}

final class AppSettingsLoaded extends AppSettingsState {
  AppSettingsLoaded(this.settings);

  final AppSettingModel settings;
}

final class AppSettingsSaving extends AppSettingsState {
  AppSettingsSaving(this.currentSettings);

  final AppSettingModel currentSettings;
}

final class AppSettingsError extends AppSettingsState with ErrorMessageMixin {
  AppSettingsError(this.error, {this.lastSettings});

  @override
  final ApiError error;

  final AppSettingModel? lastSettings;
}
