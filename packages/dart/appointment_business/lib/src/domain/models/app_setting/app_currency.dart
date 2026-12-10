/// Monedas soportadas por la configuración de la aplicación.
enum AppCurrency {
  nio('NIO', 'Córdoba nicaragüense', 'C\$'),
  usd('USD', 'Dólar estadounidense', 'US\$'),
  hnl('HNL', 'Lempira hondureño', 'L'),
  gtq('GTQ', 'Quetzal guatemalteco', 'Q'),
  crc('CRC', 'Colón costarricense', '₡'),
  cop('COP', 'Peso colombiano', 'COL\$'),
  mxn('MXN', 'Peso mexicano', 'MX\$'),
  eur('EUR', 'Euro', '€');

  const AppCurrency(this.code, this.displayName, this.defaultSymbol);

  /// Código ISO de tres letras.
  final String code;

  /// Nombre legible para mostrar en la interfaz.
  final String displayName;

  /// Símbolo sugerido cuando el usuario no define uno propio.
  final String defaultSymbol;

  /// Resuelve una moneda por código sin distinguir mayúsculas.
  ///
  /// Si el código es nulo, vacío o desconocido devuelve [fallback].
  static AppCurrency fromCode(
    String? code, {
    AppCurrency fallback = AppCurrency.nio,
  }) {
    if (code == null) return fallback;
    final normalized = code.trim().toUpperCase();
    for (final currency in values) {
      if (currency.code == normalized) return currency;
    }
    return fallback;
  }

  /// Indica si [code] corresponde a una moneda conocida.
  static bool isValidCode(String? code) {
    if (code == null) return false;
    final normalized = code.trim().toUpperCase();
    return values.any((currency) => currency.code == normalized);
  }
}
