import '../../../domain/models/app_setting/app_setting.dart';
import 'secondary_currency_availability.dart';

/// Decisiones puras sobre la configuración de la aplicación.
///
/// Espeja la policy Python de `AppSettings`: expone las banderas de módulos y
/// resuelve si la moneda secundaria puede usarse para pagos o para mostrar
/// totales de factura.
final class AppSettingsPolicy {
  const AppSettingsPolicy([this.settings = AppSettingModel.defaults]);

  final AppSettingModel settings;

  bool get productsModuleEnabled => settings.enableProductsModule;

  bool get billingModuleEnabled => settings.enableBillingModule;

  bool get allowNegativeStock => settings.allowNegativeStock;

  bool get mixedPaymentsEnabled => settings.useMixedPayments;

  bool get useBankAccounts => settings.useBankAccounts;

  bool get useDiscounts => settings.useDiscounts;

  bool get useAbonoReceivedAmount => settings.useAbonoReceivedAmount;

  bool get roundUpInvoiceTotals => settings.roundUpInvoiceTotals;

  AppCurrency get currency => settings.currency;

  AppCurrency get secondaryCurrency => settings.secondaryCurrency;

  String get currencySymbol => settings.currencySymbol;

  String get secondaryCurrencySymbol => settings.secondaryCurrencySymbol;

  double get exchangeRate => settings.exchangeRate;

  double get taxRate => settings.taxRate;

  bool get hasExchangeRate => settings.exchangeRate > 0;

  bool get secondaryCurrencyIsDistinct =>
      settings.secondaryCurrency != settings.currency;

  SecondaryCurrencyAvailability _availability({required bool featureEnabled}) {
    if (!featureEnabled) return SecondaryCurrencyAvailability.disabled;
    if (!secondaryCurrencyIsDistinct) {
      return SecondaryCurrencyAvailability.sameCurrency;
    }
    if (!hasExchangeRate) {
      return SecondaryCurrencyAvailability.missingExchangeRate;
    }
    return SecondaryCurrencyAvailability.available;
  }

  SecondaryCurrencyAvailability get paymentAvailability =>
      _availability(featureEnabled: settings.allowSecondaryCurrencyPayment);

  SecondaryCurrencyAvailability get invoiceDisplayAvailability => _availability(
    featureEnabled: settings.showInvoiceTotalInSecondaryCurrency,
  );

  bool get canChargeInSecondaryCurrency => paymentAvailability.isAvailable;

  bool get canShowInvoiceTotalInSecondaryCurrency =>
      invoiceDisplayAvailability.isAvailable;

  /// Indica si se puede cobrar en [currencyCode].
  ///
  /// La moneda principal siempre se acepta; la secundaria solo cuando el pago
  /// en moneda secundaria está disponible. Un código desconocido devuelve
  /// `false`.
  bool canChargeIn(String currencyCode) {
    final normalized = currencyCode.trim().toUpperCase();
    if (normalized.isEmpty) return false;
    if (normalized == settings.currency.code.toUpperCase()) return true;
    if (normalized == settings.secondaryCurrency.code.toUpperCase()) {
      return canChargeInSecondaryCurrency;
    }
    return false;
  }
}
