/// Disponibilidad de la moneda secundaria para un uso concreto.
enum SecondaryCurrencyAvailability {
  /// La función está desactivada en la configuración.
  disabled,

  /// La moneda secundaria es la misma que la principal.
  sameCurrency,

  /// No hay una tasa de cambio válida (> 0).
  missingExchangeRate,

  /// La función está activa y la moneda secundaria es utilizable.
  available;

  bool get isFeatureEnabled =>
      this == SecondaryCurrencyAvailability.missingExchangeRate ||
      this == SecondaryCurrencyAvailability.available;

  bool get isAvailable => this == SecondaryCurrencyAvailability.available;
}
