import 'app_currency.dart';
import 'price_labels_settings.dart';

/// Configuración global de la aplicación (documento singleton, sin id).
class AppSettingModel {
  const AppSettingModel({
    this.generalChatId = '',
    this.enableProductsModule = false,
    this.enableBillingModule = true,
    this.allowNegativeStock = false,
    this.currency = AppCurrency.nio,
    this.currencySymbol = 'C\$',
    this.secondaryCurrency = AppCurrency.usd,
    this.secondaryCurrencySymbol = '\$',
    this.exchangeRate = 0,
    this.showInvoiceTotalInSecondaryCurrency = false,
    this.allowSecondaryCurrencyPayment = false,
    this.taxIdLabel = 'RUC',
    this.taxName = 'IVA',
    this.taxRate = 15.0,
    this.useMixedPayments = false,
    this.useBankAccounts = false,
    this.useDiscounts = false,
    this.useAbonoReceivedAmount = false,
    this.roundUpInvoiceTotals = false,
    this.useInvoiceCancellations = false,
    this.useReceiptCancellations = false,
    this.companyLogoUrl,
    this.priceLabels = PriceLabelsSettings.defaults,
    this.createdAt = 0,
    this.updatedAt,
  });

  /// Configuración usada cuando aún no se ha cargado la del servidor.
  static const AppSettingModel defaults = AppSettingModel(createdAt: 0);

  final String generalChatId;
  final bool enableProductsModule;
  final bool enableBillingModule;
  final bool allowNegativeStock;
  final AppCurrency currency;
  final String currencySymbol;
  final AppCurrency secondaryCurrency;
  final String secondaryCurrencySymbol;
  final double exchangeRate;
  final bool showInvoiceTotalInSecondaryCurrency;
  final bool allowSecondaryCurrencyPayment;
  final String taxIdLabel;
  final String taxName;
  final double taxRate;
  final bool useMixedPayments;
  final bool useBankAccounts;
  final bool useDiscounts;
  final bool useAbonoReceivedAmount;
  final bool roundUpInvoiceTotals;
  final bool useInvoiceCancellations;
  final bool useReceiptCancellations;
  final String? companyLogoUrl;
  final PriceLabelsSettings priceLabels;
  final int createdAt;
  final int? updatedAt;

  factory AppSettingModel.fromJson(Map<String, dynamic> json) {
    final rawCompanyLogoUrl = json['companyLogoUrl'] as String?;
    final companyLogoUrl = rawCompanyLogoUrl?.trim();
    final rawPriceLabels = json['priceLabels'];

    return AppSettingModel(
      generalChatId: json['generalChatId'] as String? ?? '',
      enableProductsModule: json['enableProductsModule'] as bool? ?? false,
      enableBillingModule: json['enableBillingModule'] as bool? ?? true,
      allowNegativeStock: json['allowNegativeStock'] as bool? ?? false,
      currency: AppCurrency.fromCode(json['currency'] as String?),
      currencySymbol: json['currencySymbol'] as String? ?? 'C\$',
      secondaryCurrency: AppCurrency.fromCode(
        json['secondaryCurrency'] as String?,
        fallback: AppCurrency.usd,
      ),
      secondaryCurrencySymbol:
          json['secondaryCurrencySymbol'] as String? ?? '\$',
      exchangeRate: (json['exchangeRate'] as num?)?.toDouble() ?? 0,
      showInvoiceTotalInSecondaryCurrency:
          json['showInvoiceTotalInSecondaryCurrency'] as bool? ?? false,
      allowSecondaryCurrencyPayment:
          json['allowSecondaryCurrencyPayment'] as bool? ?? false,
      taxIdLabel: json['taxIdLabel'] as String? ?? 'RUC',
      taxName: json['taxName'] as String? ?? 'IVA',
      taxRate: (json['taxRate'] as num?)?.toDouble() ?? 15.0,
      useMixedPayments: json['useMixedPayments'] as bool? ?? false,
      useBankAccounts: json['useBankAccounts'] as bool? ?? false,
      useDiscounts: json['useDiscounts'] as bool? ?? false,
      useAbonoReceivedAmount: json['useAbonoReceivedAmount'] as bool? ?? false,
      roundUpInvoiceTotals: json['roundUpInvoiceTotals'] as bool? ?? false,
      useInvoiceCancellations:
          json['useInvoiceCancellations'] as bool? ?? false,
      useReceiptCancellations:
          json['useReceiptCancellations'] as bool? ?? false,
      companyLogoUrl: companyLogoUrl == null || companyLogoUrl.isEmpty
          ? null
          : companyLogoUrl,
      priceLabels: rawPriceLabels is Map
          ? PriceLabelsSettings.fromJson(
              Map<String, dynamic>.from(rawPriceLabels),
            )
          : PriceLabelsSettings.defaults,
      createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
      updatedAt: (json['updatedAt'] as num?)?.toInt(),
    );
  }

  Map<String, dynamic> toJson() => {
    'generalChatId': generalChatId,
    'enableProductsModule': enableProductsModule,
    'enableBillingModule': enableBillingModule,
    'allowNegativeStock': allowNegativeStock,
    'currency': currency.code,
    'currencySymbol': currencySymbol,
    'secondaryCurrency': secondaryCurrency.code,
    'secondaryCurrencySymbol': secondaryCurrencySymbol,
    'exchangeRate': exchangeRate,
    'showInvoiceTotalInSecondaryCurrency': showInvoiceTotalInSecondaryCurrency,
    'allowSecondaryCurrencyPayment': allowSecondaryCurrencyPayment,
    'taxIdLabel': taxIdLabel,
    'taxName': taxName,
    'taxRate': taxRate,
    'useMixedPayments': useMixedPayments,
    'useBankAccounts': useBankAccounts,
    'useDiscounts': useDiscounts,
    'useAbonoReceivedAmount': useAbonoReceivedAmount,
    'roundUpInvoiceTotals': roundUpInvoiceTotals,
    'useInvoiceCancellations': useInvoiceCancellations,
    'useReceiptCancellations': useReceiptCancellations,
    'companyLogoUrl': companyLogoUrl,
    'priceLabels': priceLabels.toJson(),
    'createdAt': createdAt,
    'updatedAt': updatedAt,
  };

  AppSettingModel copyWith({
    String? generalChatId,
    bool? enableProductsModule,
    bool? enableBillingModule,
    bool? allowNegativeStock,
    AppCurrency? currency,
    String? currencySymbol,
    AppCurrency? secondaryCurrency,
    String? secondaryCurrencySymbol,
    double? exchangeRate,
    bool? showInvoiceTotalInSecondaryCurrency,
    bool? allowSecondaryCurrencyPayment,
    String? taxIdLabel,
    String? taxName,
    double? taxRate,
    bool? useMixedPayments,
    bool? useBankAccounts,
    bool? useDiscounts,
    bool? useAbonoReceivedAmount,
    bool? roundUpInvoiceTotals,
    bool? useInvoiceCancellations,
    bool? useReceiptCancellations,
    String? companyLogoUrl,
    PriceLabelsSettings? priceLabels,
    int? createdAt,
    int? updatedAt,
  }) {
    return AppSettingModel(
      generalChatId: generalChatId ?? this.generalChatId,
      enableProductsModule: enableProductsModule ?? this.enableProductsModule,
      enableBillingModule: enableBillingModule ?? this.enableBillingModule,
      allowNegativeStock: allowNegativeStock ?? this.allowNegativeStock,
      currency: currency ?? this.currency,
      currencySymbol: currencySymbol ?? this.currencySymbol,
      secondaryCurrency: secondaryCurrency ?? this.secondaryCurrency,
      secondaryCurrencySymbol:
          secondaryCurrencySymbol ?? this.secondaryCurrencySymbol,
      exchangeRate: exchangeRate ?? this.exchangeRate,
      showInvoiceTotalInSecondaryCurrency:
          showInvoiceTotalInSecondaryCurrency ??
          this.showInvoiceTotalInSecondaryCurrency,
      allowSecondaryCurrencyPayment:
          allowSecondaryCurrencyPayment ?? this.allowSecondaryCurrencyPayment,
      taxIdLabel: taxIdLabel ?? this.taxIdLabel,
      taxName: taxName ?? this.taxName,
      taxRate: taxRate ?? this.taxRate,
      useMixedPayments: useMixedPayments ?? this.useMixedPayments,
      useBankAccounts: useBankAccounts ?? this.useBankAccounts,
      useDiscounts: useDiscounts ?? this.useDiscounts,
      useAbonoReceivedAmount:
          useAbonoReceivedAmount ?? this.useAbonoReceivedAmount,
      roundUpInvoiceTotals: roundUpInvoiceTotals ?? this.roundUpInvoiceTotals,
      useInvoiceCancellations:
          useInvoiceCancellations ?? this.useInvoiceCancellations,
      useReceiptCancellations:
          useReceiptCancellations ?? this.useReceiptCancellations,
      companyLogoUrl: companyLogoUrl ?? this.companyLogoUrl,
      priceLabels: priceLabels ?? this.priceLabels,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }

  @override
  bool operator ==(Object other) {
    return identical(this, other) ||
        other is AppSettingModel &&
            other.generalChatId == generalChatId &&
            other.enableProductsModule == enableProductsModule &&
            other.enableBillingModule == enableBillingModule &&
            other.allowNegativeStock == allowNegativeStock &&
            other.currency == currency &&
            other.currencySymbol == currencySymbol &&
            other.secondaryCurrency == secondaryCurrency &&
            other.secondaryCurrencySymbol == secondaryCurrencySymbol &&
            other.exchangeRate == exchangeRate &&
            other.showInvoiceTotalInSecondaryCurrency ==
                showInvoiceTotalInSecondaryCurrency &&
            other.allowSecondaryCurrencyPayment ==
                allowSecondaryCurrencyPayment &&
            other.taxIdLabel == taxIdLabel &&
            other.taxName == taxName &&
            other.taxRate == taxRate &&
            other.useMixedPayments == useMixedPayments &&
            other.useBankAccounts == useBankAccounts &&
            other.useDiscounts == useDiscounts &&
            other.useAbonoReceivedAmount == useAbonoReceivedAmount &&
            other.roundUpInvoiceTotals == roundUpInvoiceTotals &&
            other.useInvoiceCancellations == useInvoiceCancellations &&
            other.useReceiptCancellations == useReceiptCancellations &&
            other.companyLogoUrl == companyLogoUrl &&
            other.priceLabels == priceLabels &&
            other.createdAt == createdAt &&
            other.updatedAt == updatedAt;
  }

  @override
  int get hashCode => Object.hashAll([
    generalChatId,
    enableProductsModule,
    enableBillingModule,
    allowNegativeStock,
    currency,
    currencySymbol,
    secondaryCurrency,
    secondaryCurrencySymbol,
    exchangeRate,
    showInvoiceTotalInSecondaryCurrency,
    allowSecondaryCurrencyPayment,
    taxIdLabel,
    taxName,
    taxRate,
    useMixedPayments,
    useBankAccounts,
    useDiscounts,
    useAbonoReceivedAmount,
    roundUpInvoiceTotals,
    useInvoiceCancellations,
    useReceiptCancellations,
    companyLogoUrl,
    priceLabels,
    createdAt,
    updatedAt,
  ]);

  @override
  String toString() {
    return 'AppSettingModel(generalChatId: $generalChatId, '
        'enableProductsModule: $enableProductsModule, '
        'enableBillingModule: $enableBillingModule, '
        'allowNegativeStock: $allowNegativeStock, '
        'currency: $currency, currencySymbol: $currencySymbol, '
        'secondaryCurrency: $secondaryCurrency, '
        'secondaryCurrencySymbol: $secondaryCurrencySymbol, '
        'exchangeRate: $exchangeRate, '
        'showInvoiceTotalInSecondaryCurrency: '
        '$showInvoiceTotalInSecondaryCurrency, '
        'allowSecondaryCurrencyPayment: $allowSecondaryCurrencyPayment, '
        'taxIdLabel: $taxIdLabel, taxName: $taxName, taxRate: $taxRate, '
        'useMixedPayments: $useMixedPayments, '
        'useBankAccounts: $useBankAccounts, useDiscounts: $useDiscounts, '
        'useAbonoReceivedAmount: $useAbonoReceivedAmount, '
        'roundUpInvoiceTotals: $roundUpInvoiceTotals, '
        'useInvoiceCancellations: $useInvoiceCancellations, '
        'useReceiptCancellations: $useReceiptCancellations, '
        'companyLogoUrl: $companyLogoUrl, priceLabels: $priceLabels, '
        'createdAt: $createdAt, updatedAt: $updatedAt)';
  }
}

/// Actualización parcial de la configuración (solo campos no nulos).
class UpdateAppSetting {
  const UpdateAppSetting({
    this.generalChatId,
    this.enableProductsModule,
    this.enableBillingModule,
    this.allowNegativeStock,
    this.currency,
    this.currencySymbol,
    this.secondaryCurrency,
    this.secondaryCurrencySymbol,
    this.exchangeRate,
    this.showInvoiceTotalInSecondaryCurrency,
    this.allowSecondaryCurrencyPayment,
    this.taxIdLabel,
    this.taxName,
    this.taxRate,
    this.useMixedPayments,
    this.useBankAccounts,
    this.useDiscounts,
    this.useAbonoReceivedAmount,
    this.roundUpInvoiceTotals,
    this.useInvoiceCancellations,
    this.useReceiptCancellations,
    this.companyLogoUrl,
    this.priceLabels,
  });

  final String? generalChatId;
  final bool? enableProductsModule;
  final bool? enableBillingModule;
  final bool? allowNegativeStock;
  final AppCurrency? currency;
  final String? currencySymbol;
  final AppCurrency? secondaryCurrency;
  final String? secondaryCurrencySymbol;
  final double? exchangeRate;
  final bool? showInvoiceTotalInSecondaryCurrency;
  final bool? allowSecondaryCurrencyPayment;
  final String? taxIdLabel;
  final String? taxName;
  final double? taxRate;
  final bool? useMixedPayments;
  final bool? useBankAccounts;
  final bool? useDiscounts;
  final bool? useAbonoReceivedAmount;
  final bool? roundUpInvoiceTotals;
  final bool? useInvoiceCancellations;
  final bool? useReceiptCancellations;

  /// Enviar una cadena vacía limpia el logo en el backend.
  final String? companyLogoUrl;
  final UpdatePriceLabelsSettings? priceLabels;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (generalChatId != null) map['generalChatId'] = generalChatId;
    if (enableProductsModule != null) {
      map['enableProductsModule'] = enableProductsModule;
    }
    if (enableBillingModule != null) {
      map['enableBillingModule'] = enableBillingModule;
    }
    if (allowNegativeStock != null) {
      map['allowNegativeStock'] = allowNegativeStock;
    }
    if (currency != null) map['currency'] = currency!.code;
    if (currencySymbol != null) map['currencySymbol'] = currencySymbol;
    if (secondaryCurrency != null) {
      map['secondaryCurrency'] = secondaryCurrency!.code;
    }
    if (secondaryCurrencySymbol != null) {
      map['secondaryCurrencySymbol'] = secondaryCurrencySymbol;
    }
    if (exchangeRate != null) map['exchangeRate'] = exchangeRate;
    if (showInvoiceTotalInSecondaryCurrency != null) {
      map['showInvoiceTotalInSecondaryCurrency'] =
          showInvoiceTotalInSecondaryCurrency;
    }
    if (allowSecondaryCurrencyPayment != null) {
      map['allowSecondaryCurrencyPayment'] = allowSecondaryCurrencyPayment;
    }
    if (taxIdLabel != null) map['taxIdLabel'] = taxIdLabel;
    if (taxName != null) map['taxName'] = taxName;
    if (taxRate != null) map['taxRate'] = taxRate;
    if (useMixedPayments != null) map['useMixedPayments'] = useMixedPayments;
    if (useBankAccounts != null) map['useBankAccounts'] = useBankAccounts;
    if (useDiscounts != null) map['useDiscounts'] = useDiscounts;
    if (useAbonoReceivedAmount != null) {
      map['useAbonoReceivedAmount'] = useAbonoReceivedAmount;
    }
    if (roundUpInvoiceTotals != null) {
      map['roundUpInvoiceTotals'] = roundUpInvoiceTotals;
    }
    if (useInvoiceCancellations != null) {
      map['useInvoiceCancellations'] = useInvoiceCancellations;
    }
    if (useReceiptCancellations != null) {
      map['useReceiptCancellations'] = useReceiptCancellations;
    }
    if (companyLogoUrl != null) map['companyLogoUrl'] = companyLogoUrl;
    if (priceLabels != null) {
      final labels = priceLabels!.toJson();
      if (labels.isNotEmpty) map['priceLabels'] = labels;
    }
    return map;
  }
}
