import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('AppSettingsPolicy con defaults', () {
    const policy = AppSettingsPolicy();

    test('expone las banderas y valores por defecto', () {
      expect(policy.productsModuleEnabled, isFalse);
      expect(policy.billingModuleEnabled, isTrue);
      expect(policy.allowNegativeStock, isFalse);
      expect(policy.mixedPaymentsEnabled, isFalse);
      expect(policy.useBankAccounts, isFalse);
      expect(policy.useDiscounts, isFalse);
      expect(policy.useAbonoReceivedAmount, isFalse);
      expect(policy.roundUpInvoiceTotals, isFalse);
      expect(policy.currency, AppCurrency.nio);
      expect(policy.secondaryCurrency, AppCurrency.usd);
      expect(policy.currencySymbol, r'C$');
      expect(policy.secondaryCurrencySymbol, r'$');
      expect(policy.exchangeRate, 0);
      expect(policy.taxRate, 15.0);
      expect(policy.hasExchangeRate, isFalse);
      expect(policy.secondaryCurrencyIsDistinct, isTrue);
    });

    test('moneda secundaria deshabilitada por defecto', () {
      expect(
        policy.paymentAvailability,
        SecondaryCurrencyAvailability.disabled,
      );
      expect(
        policy.invoiceDisplayAvailability,
        SecondaryCurrencyAvailability.disabled,
      );
      expect(policy.paymentAvailability.isFeatureEnabled, isFalse);
      expect(policy.paymentAvailability.isAvailable, isFalse);
      expect(policy.canChargeInSecondaryCurrency, isFalse);
      expect(policy.canShowInvoiceTotalInSecondaryCurrency, isFalse);
    });
  });

  group('AppSettingsPolicy availability', () {
    test('misma moneda principal y secundaria', () {
      const policy = AppSettingsPolicy(
        AppSettingModel(
          allowSecondaryCurrencyPayment: true,
          showInvoiceTotalInSecondaryCurrency: true,
          secondaryCurrency: AppCurrency.nio,
          exchangeRate: 36.5,
          createdAt: 0,
        ),
      );

      expect(
        policy.paymentAvailability,
        SecondaryCurrencyAvailability.sameCurrency,
      );
      expect(
        policy.invoiceDisplayAvailability,
        SecondaryCurrencyAvailability.sameCurrency,
      );
      expect(policy.paymentAvailability.isFeatureEnabled, isFalse);
      expect(policy.paymentAvailability.isAvailable, isFalse);
      expect(policy.canChargeInSecondaryCurrency, isFalse);
    });

    test('falta la tasa de cambio', () {
      const policy = AppSettingsPolicy(
        AppSettingModel(
          allowSecondaryCurrencyPayment: true,
          exchangeRate: 0,
          createdAt: 0,
        ),
      );

      expect(
        policy.paymentAvailability,
        SecondaryCurrencyAvailability.missingExchangeRate,
      );
      expect(policy.paymentAvailability.isFeatureEnabled, isTrue);
      expect(policy.canChargeInSecondaryCurrency, isFalse);
    });

    test('disponible con tasa positiva y monedas distintas', () {
      const policy = AppSettingsPolicy(
        AppSettingModel(
          allowSecondaryCurrencyPayment: true,
          showInvoiceTotalInSecondaryCurrency: true,
          exchangeRate: 36.5,
          createdAt: 0,
        ),
      );

      expect(
        policy.paymentAvailability,
        SecondaryCurrencyAvailability.available,
      );
      expect(
        policy.invoiceDisplayAvailability,
        SecondaryCurrencyAvailability.available,
      );
      expect(policy.hasExchangeRate, isTrue);
      expect(policy.canChargeInSecondaryCurrency, isTrue);
      expect(policy.canShowInvoiceTotalInSecondaryCurrency, isTrue);
    });

    test('pago y visualización son independientes', () {
      const policy = AppSettingsPolicy(
        AppSettingModel(
          allowSecondaryCurrencyPayment: true,
          showInvoiceTotalInSecondaryCurrency: false,
          exchangeRate: 36.5,
          createdAt: 0,
        ),
      );

      expect(
        policy.paymentAvailability,
        SecondaryCurrencyAvailability.available,
      );
      expect(
        policy.invoiceDisplayAvailability,
        SecondaryCurrencyAvailability.disabled,
      );
      expect(policy.canShowInvoiceTotalInSecondaryCurrency, isFalse);
    });

    test('una tasa negativa no es válida', () {
      const policy = AppSettingsPolicy(
        AppSettingModel(
          allowSecondaryCurrencyPayment: true,
          exchangeRate: -1,
          createdAt: 0,
        ),
      );

      expect(policy.hasExchangeRate, isFalse);
      expect(
        policy.paymentAvailability,
        SecondaryCurrencyAvailability.missingExchangeRate,
      );
    });
  });

  group('AppSettingsPolicy.canChargeIn', () {    const availablePolicy = AppSettingsPolicy(
      AppSettingModel(
        allowSecondaryCurrencyPayment: true,
        exchangeRate: 36.5,
        createdAt: 0,
      ),
    );

    test('la moneda principal siempre se acepta', () {
      expect(availablePolicy.canChargeIn('NIO'), isTrue);
      expect(availablePolicy.canChargeIn('nio'), isTrue);
    });

    test('la secundaria depende de la disponibilidad', () {
      expect(availablePolicy.canChargeIn('USD'), isTrue);
      expect(availablePolicy.canChargeIn('usd'), isTrue);
      expect(const AppSettingsPolicy().canChargeIn('USD'), isFalse);
    });

    test('una moneda desconocida no se acepta', () {
      expect(availablePolicy.canChargeIn('GBP'), isFalse);
      expect(availablePolicy.canChargeIn(''), isFalse);
      expect(availablePolicy.canChargeIn('   '), isFalse);
    });
  });
}
