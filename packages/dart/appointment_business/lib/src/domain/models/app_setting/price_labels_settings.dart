/// Etiquetas configurables para los tres niveles de precio.
class PriceLabelsSettings {
  const PriceLabelsSettings({
    this.price1 = defaultPrice1,
    this.price2 = defaultPrice2,
    this.price3 = defaultPrice3,
  });

  /// Longitud máxima aceptada para una etiqueta.
  static const int maxLength = 8;

  static const String defaultPrice1 = 'Precio 1';
  static const String defaultPrice2 = 'Precio 2';
  static const String defaultPrice3 = 'Precio 3';

  /// Valores por defecto usados cuando el backend no envía etiquetas.
  static const PriceLabelsSettings defaults = PriceLabelsSettings();

  final String price1;
  final String price2;
  final String price3;

  /// Etiqueta por defecto para [level].
  static String defaultLabelFor(int level) {
    switch (level) {
      case 1:
        return defaultPrice1;
      case 2:
        return defaultPrice2;
      case 3:
        return defaultPrice3;
      default:
        return 'Precio $level';
    }
  }

  /// Etiqueta configurada para [level] (1, 2 o 3).
  String labelFor(int level) {
    switch (level) {
      case 1:
        return price1;
      case 2:
        return price2;
      case 3:
        return price3;
      default:
        return defaultLabelFor(level);
    }
  }

  /// Normaliza un valor editado: recorta espacios, usa el valor por defecto
  /// cuando queda vacío y trunca a [maxLength] caracteres.
  String normalizeValue(String? raw, int level) => _normalize(raw, level);

  static String _normalize(String? raw, int level) {
    final trimmed = raw?.trim() ?? '';
    if (trimmed.isEmpty) return defaultLabelFor(level);
    if (trimmed.length <= maxLength) return trimmed;
    return trimmed.substring(0, maxLength);
  }

  factory PriceLabelsSettings.fromJson(Map<String, dynamic> json) {
    return PriceLabelsSettings(
      price1: _normalize(json['price1'] as String?, 1),
      price2: _normalize(json['price2'] as String?, 2),
      price3: _normalize(json['price3'] as String?, 3),
    );
  }

  Map<String, dynamic> toJson() => {
    'price1': price1,
    'price2': price2,
    'price3': price3,
  };

  PriceLabelsSettings copyWith({
    String? price1,
    String? price2,
    String? price3,
  }) {
    return PriceLabelsSettings(
      price1: price1 ?? this.price1,
      price2: price2 ?? this.price2,
      price3: price3 ?? this.price3,
    );
  }

  @override
  bool operator ==(Object other) {
    return identical(this, other) ||
        other is PriceLabelsSettings &&
            other.price1 == price1 &&
            other.price2 == price2 &&
            other.price3 == price3;
  }

  @override
  int get hashCode => Object.hash(price1, price2, price3);

  @override
  String toString() {
    return 'PriceLabelsSettings(price1: $price1, price2: $price2, '
        'price3: $price3)';
  }
}

/// Actualización parcial de las etiquetas de precio.
class UpdatePriceLabelsSettings {
  const UpdatePriceLabelsSettings({this.price1, this.price2, this.price3});

  final String? price1;
  final String? price2;
  final String? price3;

  /// Solo incluye las etiquetas informadas, ya normalizadas.
  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (price1 != null) {
      map['price1'] = PriceLabelsSettings._normalize(price1, 1);
    }
    if (price2 != null) {
      map['price2'] = PriceLabelsSettings._normalize(price2, 2);
    }
    if (price3 != null) {
      map['price3'] = PriceLabelsSettings._normalize(price3, 3);
    }
    return map;
  }
}
