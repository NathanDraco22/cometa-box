import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('AppSettingModel', () {
    test('defaults tiene los valores esperados', () {
      const defaults = AppSettingModel.defaults;

      expect(defaults.generalChatId, '');
      expect(defaults.enableProductsModule, isFalse);
      expect(defaults.enableBillingModule, isTrue);
      expect(defaults.allowNegativeStock, isFalse);
      expect(defaults.currency, AppCurrency.nio);
      expect(defaults.currencySymbol, r'C$');
      expect(defaults.secondaryCurrency, AppCurrency.usd);
      expect(defaults.secondaryCurrencySymbol, r'$');
      expect(defaults.exchangeRate, 0);
      expect(defaults.showInvoiceTotalInSecondaryCurrency, isFalse);
      expect(defaults.allowSecondaryCurrencyPayment, isFalse);
      expect(defaults.taxIdLabel, 'RUC');
      expect(defaults.taxName, 'IVA');
      expect(defaults.taxRate, 15.0);
      expect(defaults.useMixedPayments, isFalse);
      expect(defaults.useBankAccounts, isFalse);
      expect(defaults.useDiscounts, isFalse);
      expect(defaults.useAbonoReceivedAmount, isFalse);
      expect(defaults.roundUpInvoiceTotals, isFalse);
      expect(defaults.useInvoiceCancellations, isFalse);
      expect(defaults.useReceiptCancellations, isFalse);
      expect(defaults.companyLogoUrl, isNull);
      expect(defaults.priceLabels, PriceLabelsSettings.defaults);
      expect(defaults.createdAt, 0);
      expect(defaults.updatedAt, isNull);
    });

    test('fromJson({}) devuelve los defaults', () {
      final parsed = AppSettingModel.fromJson(const {});

      expect(parsed, AppSettingModel.defaults);
    });

    test('roundtrip completo con todos los campos', () {
      const model = AppSettingModel(
        generalChatId: '-100123456',
        enableProductsModule: true,
        enableBillingModule: false,
        allowNegativeStock: true,
        currency: AppCurrency.mxn,
        currencySymbol: r'MX$',
        secondaryCurrency: AppCurrency.eur,
        secondaryCurrencySymbol: '€',
        exchangeRate: 17.5,
        showInvoiceTotalInSecondaryCurrency: true,
        allowSecondaryCurrencyPayment: true,
        taxIdLabel: 'RFC',
        taxName: 'Impuesto',
        taxRate: 16.0,
        useMixedPayments: true,
        useBankAccounts: true,
        useDiscounts: true,
        useAbonoReceivedAmount: true,
        roundUpInvoiceTotals: true,
        useInvoiceCancellations: true,
        useReceiptCancellations: true,
        companyLogoUrl: 'https://example.com/logo.png',
        priceLabels: PriceLabelsSettings(
          price1: 'Menor',
          price2: 'Mayor',
          price3: 'Especial',
        ),
        createdAt: 1700000000000,
        updatedAt: 1700000001000,
      );

      final json = model.toJson();
      expect(json['currency'], 'MXN');
      expect(json['secondaryCurrency'], 'EUR');
      expect(json['priceLabels'], {
        'price1': 'Menor',
        'price2': 'Mayor',
        'price3': 'Especial',
      });

      expect(AppSettingModel.fromJson(json), model);
    });

    test('companyLogoUrl vacío se normaliza a null', () {
      final parsed = AppSettingModel.fromJson(const {
        'companyLogoUrl': '',
        'createdAt': 1,
      });

      expect(parsed.companyLogoUrl, isNull);
    });

    test('fromJson es defensivo con nulos y números', () {
      final parsed = AppSettingModel.fromJson(const {
        'generalChatId': null,
        'enableProductsModule': null,
        'currency': 'desconocida',
        'secondaryCurrency': 'mxn',
        'exchangeRate': 1,
        'taxRate': 12,
        'priceLabels': null,
        'createdAt': null,
      });

      expect(parsed.generalChatId, '');
      expect(parsed.enableProductsModule, isFalse);
      expect(parsed.currency, AppCurrency.nio);
      expect(parsed.secondaryCurrency, AppCurrency.mxn);
      expect(parsed.exchangeRate, 1.0);
      expect(parsed.taxRate, 12.0);
      expect(parsed.priceLabels, PriceLabelsSettings.defaults);
      expect(parsed.createdAt, 0);
    });
  });

  group('AppCurrency', () {
    test('fromCode ignora mayúsculas y usa fallback', () {
      expect(AppCurrency.fromCode('usd'), AppCurrency.usd);
      expect(AppCurrency.fromCode(' MXN '), AppCurrency.mxn);
      expect(AppCurrency.fromCode('GBP'), AppCurrency.nio);
      expect(
        AppCurrency.fromCode(null, fallback: AppCurrency.eur),
        AppCurrency.eur,
      );
    });

    test('isValidCode reconoce solo códigos soportados', () {
      expect(AppCurrency.isValidCode('nio'), isTrue);
      expect(AppCurrency.isValidCode('EUR'), isTrue);
      expect(AppCurrency.isValidCode('GBP'), isFalse);
      expect(AppCurrency.isValidCode(null), isFalse);
      expect(AppCurrency.isValidCode(''), isFalse);
    });

    test('cada moneda expone símbolo por defecto', () {
      expect(AppCurrency.nio.defaultSymbol, r'C$');
      expect(AppCurrency.usd.defaultSymbol, r'US$');
      expect(AppCurrency.hnl.defaultSymbol, 'L');
      expect(AppCurrency.gtq.defaultSymbol, 'Q');
      expect(AppCurrency.crc.defaultSymbol, '₡');
      expect(AppCurrency.cop.defaultSymbol, r'COL$');
      expect(AppCurrency.mxn.defaultSymbol, r'MX$');
      expect(AppCurrency.eur.defaultSymbol, '€');
    });
  });

  group('PriceLabelsSettings', () {
    test('defaults y labelFor', () {
      const labels = PriceLabelsSettings.defaults;

      expect(labels.labelFor(1), 'Precio 1');
      expect(labels.labelFor(2), 'Precio 2');
      expect(labels.labelFor(3), 'Precio 3');
    });

    test('normalizeValue recorta, usa default y trunca a 8', () {
      const labels = PriceLabelsSettings();

      expect(labels.normalizeValue('  Mayor  ', 2), 'Mayor');
      expect(labels.normalizeValue('   ', 2), 'Precio 2');
      expect(labels.normalizeValue(null, 3), 'Precio 3');
      expect(labels.normalizeValue('123456789', 1), '12345678');
      expect(labels.normalizeValue(' 123456789 ', 1), '12345678');
    });

    test('roundtrip y copyWith', () {
      const labels = PriceLabelsSettings(price1: 'A', price2: 'B', price3: 'C');

      expect(PriceLabelsSettings.fromJson(labels.toJson()), labels);
      expect(
        labels.copyWith(price2: 'D'),
        const PriceLabelsSettings(price1: 'A', price2: 'D', price3: 'C'),
      );
    });

    test('fromJson normaliza vacíos y longitudes', () {
      final labels = PriceLabelsSettings.fromJson(const {
        'price1': '   ',
        'price2': '123456789',
        'price3': ' Ok ',
      });

      expect(labels.price1, 'Precio 1');
      expect(labels.price2, '12345678');
      expect(labels.price3, 'Ok');
    });
  });

  group('UpdateAppSetting', () {
    test('toJson omite los campos nulos', () {
      const update = UpdateAppSetting(taxRate: 10.0, taxName: 'IGV');

      expect(update.toJson(), {'taxRate': 10.0, 'taxName': 'IGV'});
    });

    test('toJson convierte monedas a código', () {
      const update = UpdateAppSetting(
        currency: AppCurrency.crc,
        secondaryCurrency: AppCurrency.gtq,
      );

      expect(update.toJson(), {'currency': 'CRC', 'secondaryCurrency': 'GTQ'});
    });

    test('toJson incluye useBankAccounts cuando se indica', () {
      expect(
        const UpdateAppSetting(useBankAccounts: true).toJson(),
        {'useBankAccounts': true},
      );
      expect(
        const UpdateAppSetting(useBankAccounts: false).toJson(),
        {'useBankAccounts': false},
      );
    });

    test('incluye priceLabels solo cuando tiene valores', () {
      const update = UpdateAppSetting(
        companyLogoUrl: '',
        priceLabels: UpdatePriceLabelsSettings(price2: 'Mayor'),
      );

      expect(update.toJson(), {
        'companyLogoUrl': '',
        'priceLabels': {'price2': 'Mayor'},
      });
    });

    test('omite priceLabels vacío', () {
      const update = UpdateAppSetting(priceLabels: UpdatePriceLabelsSettings());

      expect(update.toJson(), isEmpty);
    });

    test('normaliza priceLabels al serializar', () {
      const update = UpdateAppSetting(
        priceLabels: UpdatePriceLabelsSettings(
          price1: '   ',
          price2: '123456789',
        ),
      );

      expect(update.toJson(), {
        'priceLabels': {'price1': 'Precio 1', 'price2': '12345678'},
      });
    });
  });
}
