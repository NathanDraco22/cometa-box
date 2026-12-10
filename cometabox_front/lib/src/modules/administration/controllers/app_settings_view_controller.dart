import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Estado local del formulario de Configuración General (`AppSettings`).
class AppSettingsViewController extends ChangeNotifier {
  AppSettingsViewController() {
    _applyModel(AppSettingModel.defaults);
  }

  bool _initialized = false;
  bool get initialized => _initialized;

  // Módulos y reglas
  late bool _enableProductsModule;
  late bool _enableBillingModule;
  late bool _allowNegativeStock;
  late bool _useMixedPayments;
  late bool _useBankAccounts;
  late bool _useDiscounts;
  late bool _useAbonoReceivedAmount;
  late bool _roundUpInvoiceTotals;
  late bool _useInvoiceCancellations;
  late bool _useReceiptCancellations;

  // Moneda
  late AppCurrency _currency;
  late AppCurrency _secondaryCurrency;
  late bool _showInvoiceTotalInSecondaryCurrency;
  late bool _allowSecondaryCurrencyPayment;

  final currencySymbolController = TextEditingController();
  final secondaryCurrencySymbolController = TextEditingController();
  final exchangeRateController = TextEditingController();

  // Impuestos
  final taxIdLabelController = TextEditingController();
  final taxNameController = TextEditingController();
  final taxRateController = TextEditingController();

  // Etiquetas de precio
  final price1Controller = TextEditingController();
  final price2Controller = TextEditingController();
  final price3Controller = TextEditingController();

  // Telegram y branding
  final generalChatIdController = TextEditingController();
  final companyLogoUrlController = TextEditingController();

  bool get enableProductsModule => _enableProductsModule;
  bool get enableBillingModule => _enableBillingModule;
  bool get allowNegativeStock => _allowNegativeStock;
  bool get useMixedPayments => _useMixedPayments;
  bool get useBankAccounts => _useBankAccounts;
  bool get useDiscounts => _useDiscounts;
  bool get useAbonoReceivedAmount => _useAbonoReceivedAmount;
  bool get roundUpInvoiceTotals => _roundUpInvoiceTotals;
  bool get useInvoiceCancellations => _useInvoiceCancellations;
  bool get useReceiptCancellations => _useReceiptCancellations;
  AppCurrency get currency => _currency;
  AppCurrency get secondaryCurrency => _secondaryCurrency;
  bool get showInvoiceTotalInSecondaryCurrency =>
      _showInvoiceTotalInSecondaryCurrency;
  bool get allowSecondaryCurrencyPayment => _allowSecondaryCurrencyPayment;

  void loadFromModel(AppSettingModel model) {
    _applyModel(model);
    _initialized = true;
    notifyListeners();
  }

  void _applyModel(AppSettingModel model) {
    _enableProductsModule = model.enableProductsModule;
    _enableBillingModule = model.enableBillingModule;
    _allowNegativeStock = model.allowNegativeStock;
    _useMixedPayments = model.useMixedPayments;
    _useBankAccounts = model.useBankAccounts;
    _useDiscounts = model.useDiscounts;
    _useAbonoReceivedAmount = model.useAbonoReceivedAmount;
    _roundUpInvoiceTotals = model.roundUpInvoiceTotals;
    _useInvoiceCancellations = model.useInvoiceCancellations;
    _useReceiptCancellations = model.useReceiptCancellations;

    _currency = model.currency;
    _secondaryCurrency = model.secondaryCurrency;
    _showInvoiceTotalInSecondaryCurrency =
        model.showInvoiceTotalInSecondaryCurrency;
    _allowSecondaryCurrencyPayment = model.allowSecondaryCurrencyPayment;

    currencySymbolController.text = model.currencySymbol;
    secondaryCurrencySymbolController.text = model.secondaryCurrencySymbol;
    exchangeRateController.text = model.exchangeRate.toString();

    taxIdLabelController.text = model.taxIdLabel;
    taxNameController.text = model.taxName;
    taxRateController.text = model.taxRate.toString();

    price1Controller.text = model.priceLabels.price1;
    price2Controller.text = model.priceLabels.price2;
    price3Controller.text = model.priceLabels.price3;

    generalChatIdController.text = model.generalChatId;
    companyLogoUrlController.text = model.companyLogoUrl ?? '';
  }

  void setEnableProductsModule(bool value) {
    _enableProductsModule = value;
    notifyListeners();
  }

  void setEnableBillingModule(bool value) {
    _enableBillingModule = value;
    notifyListeners();
  }

  void setAllowNegativeStock(bool value) {
    _allowNegativeStock = value;
    notifyListeners();
  }

  void setUseMixedPayments(bool value) {
    _useMixedPayments = value;
    notifyListeners();
  }

  void setUseBankAccounts(bool value) {
    _useBankAccounts = value;
    notifyListeners();
  }

  void setUseDiscounts(bool value) {
    _useDiscounts = value;
    notifyListeners();
  }

  void setUseAbonoReceivedAmount(bool value) {
    _useAbonoReceivedAmount = value;
    notifyListeners();
  }

  void setRoundUpInvoiceTotals(bool value) {
    _roundUpInvoiceTotals = value;
    notifyListeners();
  }

  void setUseInvoiceCancellations(bool value) {
    _useInvoiceCancellations = value;
    notifyListeners();
  }

  void setUseReceiptCancellations(bool value) {
    _useReceiptCancellations = value;
    notifyListeners();
  }

  void setCurrency(AppCurrency value) {
    _currency = value;
    currencySymbolController.text = value.defaultSymbol;
    notifyListeners();
  }

  void setSecondaryCurrency(AppCurrency value) {
    _secondaryCurrency = value;
    secondaryCurrencySymbolController.text = value.defaultSymbol;
    notifyListeners();
  }

  void setShowInvoiceTotalInSecondaryCurrency(bool value) {
    _showInvoiceTotalInSecondaryCurrency = value;
    notifyListeners();
  }

  void setAllowSecondaryCurrencyPayment(bool value) {
    _allowSecondaryCurrencyPayment = value;
    notifyListeners();
  }

  UpdateAppSetting toUpdateAppSetting() {
    final exchangeRate =
        double.tryParse(exchangeRateController.text.trim()) ?? 0;
    final taxRate = double.tryParse(taxRateController.text.trim()) ?? 0;

    return UpdateAppSetting(
      generalChatId: generalChatIdController.text.trim(),
      enableProductsModule: _enableProductsModule,
      enableBillingModule: _enableBillingModule,
      allowNegativeStock: _allowNegativeStock,
      currency: _currency,
      currencySymbol: currencySymbolController.text.trim().isEmpty
          ? _currency.defaultSymbol
          : currencySymbolController.text.trim(),
      secondaryCurrency: _secondaryCurrency,
      secondaryCurrencySymbol:
          secondaryCurrencySymbolController.text.trim().isEmpty
          ? _secondaryCurrency.defaultSymbol
          : secondaryCurrencySymbolController.text.trim(),
      exchangeRate: exchangeRate,
      showInvoiceTotalInSecondaryCurrency:
          _showInvoiceTotalInSecondaryCurrency,
      allowSecondaryCurrencyPayment: _allowSecondaryCurrencyPayment,
      taxIdLabel: taxIdLabelController.text.trim(),
      taxName: taxNameController.text.trim(),
      taxRate: taxRate,
      useMixedPayments: _useMixedPayments,
      useBankAccounts: _useBankAccounts,
      useDiscounts: _useDiscounts,
      useAbonoReceivedAmount: _useAbonoReceivedAmount,
      roundUpInvoiceTotals: _roundUpInvoiceTotals,
      useInvoiceCancellations: _useInvoiceCancellations,
      useReceiptCancellations: _useReceiptCancellations,
      companyLogoUrl: companyLogoUrlController.text.trim(),
      priceLabels: UpdatePriceLabelsSettings(
        price1: price1Controller.text,
        price2: price2Controller.text,
        price3: price3Controller.text,
      ),
    );
  }

  @override
  void dispose() {
    currencySymbolController.dispose();
    secondaryCurrencySymbolController.dispose();
    exchangeRateController.dispose();
    taxIdLabelController.dispose();
    taxNameController.dispose();
    taxRateController.dispose();
    price1Controller.dispose();
    price2Controller.dispose();
    price3Controller.dispose();
    generalChatIdController.dispose();
    companyLogoUrlController.dispose();
    super.dispose();
  }
}
