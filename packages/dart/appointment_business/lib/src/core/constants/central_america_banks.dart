/// Catálogo estático de bancos de Centroamérica.
///
/// Espeja `core/constants/central_america_banks.py`. El catálogo no vive en
/// MongoDB: es una constante compartida con el backend.
class BankInfo {
  const BankInfo({
    required this.code,
    required this.countryCode,
    required this.countryName,
    required this.name,
    required this.shortName,
  });

  final String code;
  final String countryCode;
  final String countryName;
  final String name;
  final String shortName;
}

const Map<String, String> countryNames = {
  'GT': 'Guatemala',
  'SV': 'El Salvador',
  'HN': 'Honduras',
  'NI': 'Nicaragua',
  'CR': 'Costa Rica',
  'PA': 'Panamá',
  'OTHER': '',
};

const List<BankInfo> centralAmericaBanks = [
  // Guatemala
  BankInfo(
    code: 'GT_INDUSTRIAL',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco Industrial (BI)',
    shortName: 'Banco Industrial',
  ),
  BankInfo(
    code: 'GT_BANRURAL',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco de Desarrollo Rural (Banrural)',
    shortName: 'Banrural',
  ),
  BankInfo(
    code: 'GT_GYT',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco G&T Continental',
    shortName: 'G&T Continental',
  ),
  BankInfo(
    code: 'GT_BAM',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco Agromercantil (BAM)',
    shortName: 'BAM',
  ),
  BankInfo(
    code: 'GT_BAC',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'BAC Credomatic Guatemala',
    shortName: 'BAC Credomatic',
  ),
  BankInfo(
    code: 'GT_BANTRAB',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco de los Trabajadores (Bantrab)',
    shortName: 'Bantrab',
  ),
  BankInfo(
    code: 'GT_PROMERICA',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco Promerica Guatemala',
    shortName: 'Promerica',
  ),
  BankInfo(
    code: 'GT_FICOHSA',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco Ficohsa Guatemala',
    shortName: 'Ficohsa',
  ),
  BankInfo(
    code: 'GT_INTERBANCO',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'InterBanco',
    shortName: 'InterBanco',
  ),
  BankInfo(
    code: 'GT_INMOBILIARIO',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco Inmobiliario',
    shortName: 'Banco Inmobiliario',
  ),
  BankInfo(
    code: 'GT_CHN',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Crédito Hipotecario Nacional (CHN)',
    shortName: 'CHN',
  ),
  BankInfo(
    code: 'GT_VIVIBANCO',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Vivibanco',
    shortName: 'Vivibanco',
  ),
  BankInfo(
    code: 'GT_AZTECA',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Banco Azteca Guatemala',
    shortName: 'Banco Azteca',
  ),
  BankInfo(
    code: 'GT_NEXA',
    countryCode: 'GT',
    countryName: 'Guatemala',
    name: 'Nexa Banco',
    shortName: 'Nexa',
  ),
  // El Salvador
  BankInfo(
    code: 'SV_AGRICOLA',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Agrícola',
    shortName: 'Banco Agrícola',
  ),
  BankInfo(
    code: 'SV_CUSCATLAN',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Cuscatlán',
    shortName: 'Cuscatlán',
  ),
  BankInfo(
    code: 'SV_BAC',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'BAC Credomatic El Salvador',
    shortName: 'BAC Credomatic',
  ),
  BankInfo(
    code: 'SV_DAVIVIENDA',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Davivienda Salvadoreño',
    shortName: 'Davivienda',
  ),
  BankInfo(
    code: 'SV_PROMERICA',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Promerica El Salvador',
    shortName: 'Promerica',
  ),
  BankInfo(
    code: 'SV_HIPOTECARIO',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Hipotecario de El Salvador',
    shortName: 'Banco Hipotecario',
  ),
  BankInfo(
    code: 'SV_BFA',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco de Fomento Agropecuario (BFA)',
    shortName: 'BFA',
  ),
  BankInfo(
    code: 'SV_INDUSTRIAL',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Industrial El Salvador',
    shortName: 'Banco Industrial',
  ),
  BankInfo(
    code: 'SV_ABANK',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'ABANK',
    shortName: 'ABANK',
  ),
  BankInfo(
    code: 'SV_ATLANTIDA',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Atlántida El Salvador',
    shortName: 'Banco Atlántida',
  ),
  BankInfo(
    code: 'SV_AZUL',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Azul',
    shortName: 'Banco Azul',
  ),
  BankInfo(
    code: 'SV_AZTECA',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Banco Azteca El Salvador',
    shortName: 'Banco Azteca',
  ),
  BankInfo(
    code: 'SV_FEDECREDITO',
    countryCode: 'SV',
    countryName: 'El Salvador',
    name: 'Sistema Fedecrédito',
    shortName: 'Fedecrédito',
  ),
  // Honduras
  BankInfo(
    code: 'HN_ATLANTIDA',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Atlántida',
    shortName: 'Banco Atlántida',
  ),
  BankInfo(
    code: 'HN_BAC',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'BAC Credomatic Honduras',
    shortName: 'BAC Credomatic',
  ),
  BankInfo(
    code: 'HN_FICOHSA',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Ficohsa',
    shortName: 'Ficohsa',
  ),
  BankInfo(
    code: 'HN_OCCIDENTE',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco de Occidente',
    shortName: 'Banco de Occidente',
  ),
  BankInfo(
    code: 'HN_BANPAIS',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco del País (Banpaís)',
    shortName: 'Banpaís',
  ),
  BankInfo(
    code: 'HN_DAVIVIENDA',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Davivienda Honduras',
    shortName: 'Davivienda',
  ),
  BankInfo(
    code: 'HN_LAFISE',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco LAFISE Honduras',
    shortName: 'LAFISE',
  ),
  BankInfo(
    code: 'HN_PROMERICA',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Promerica Honduras',
    shortName: 'Promerica',
  ),
  BankInfo(
    code: 'HN_BANRURAL',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banrural Honduras',
    shortName: 'Banrural',
  ),
  BankInfo(
    code: 'HN_FICENSA',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Ficensa',
    shortName: 'Ficensa',
  ),
  BankInfo(
    code: 'HN_BANHCAFE',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Hondureño del Café (Banhcafé)',
    shortName: 'Banhcafé',
  ),
  BankInfo(
    code: 'HN_BANTRAB',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco de los Trabajadores (Bantrab)',
    shortName: 'Bantrab',
  ),
  BankInfo(
    code: 'HN_POPULAR',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Popular',
    shortName: 'Banco Popular',
  ),
  BankInfo(
    code: 'HN_CUSCATLAN',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Cuscatlán Honduras',
    shortName: 'Cuscatlán',
  ),
  BankInfo(
    code: 'HN_AZTECA',
    countryCode: 'HN',
    countryName: 'Honduras',
    name: 'Banco Azteca Honduras',
    shortName: 'Banco Azteca',
  ),
  // Nicaragua
  BankInfo(
    code: 'NI_LAFISE',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'Banco LAFISE Bancentro',
    shortName: 'LAFISE Bancentro',
  ),
  BankInfo(
    code: 'NI_BAC',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'BAC Credomatic Nicaragua',
    shortName: 'BAC Credomatic',
  ),
  BankInfo(
    code: 'NI_BANPRO',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'Banco de la Producción (Banpro)',
    shortName: 'Banpro',
  ),
  BankInfo(
    code: 'NI_BDF',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'Banco de Finanzas (BDF)',
    shortName: 'BDF',
  ),
  BankInfo(
    code: 'NI_FICOHSA',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'Banco Ficohsa Nicaragua',
    shortName: 'Ficohsa',
  ),
  BankInfo(
    code: 'NI_AVANZ',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'Banco Avanz',
    shortName: 'Avanz',
  ),
  BankInfo(
    code: 'NI_ATLANTIDA',
    countryCode: 'NI',
    countryName: 'Nicaragua',
    name: 'Banco Atlántida Nicaragua',
    shortName: 'Banco Atlántida',
  ),
  // Costa Rica
  BankInfo(
    code: 'CR_BNCR',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco Nacional de Costa Rica (BN)',
    shortName: 'Banco Nacional',
  ),
  BankInfo(
    code: 'CR_BCR',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco de Costa Rica (BCR)',
    shortName: 'BCR',
  ),
  BankInfo(
    code: 'CR_POPULAR',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco Popular y de Desarrollo Comunal',
    shortName: 'Banco Popular',
  ),
  BankInfo(
    code: 'CR_BAC',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'BAC Credomatic Costa Rica',
    shortName: 'BAC Credomatic',
  ),
  BankInfo(
    code: 'CR_DAVIVIENDA',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco Davivienda Costa Rica',
    shortName: 'Davivienda',
  ),
  BankInfo(
    code: 'CR_SCOTIABANK',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Scotiabank Costa Rica',
    shortName: 'Scotiabank',
  ),
  BankInfo(
    code: 'CR_PROMERICA',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco Promerica Costa Rica',
    shortName: 'Promerica',
  ),
  BankInfo(
    code: 'CR_LAFISE',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco LAFISE Costa Rica',
    shortName: 'LAFISE',
  ),
  BankInfo(
    code: 'CR_BCT',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco BCT',
    shortName: 'BCT',
  ),
  BankInfo(
    code: 'CR_IMPROSA',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco Improsa',
    shortName: 'Improsa',
  ),
  BankInfo(
    code: 'CR_GENERAL',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Banco General Costa Rica',
    shortName: 'Banco General',
  ),
  BankInfo(
    code: 'CR_PRIVAL',
    countryCode: 'CR',
    countryName: 'Costa Rica',
    name: 'Prival Bank Costa Rica',
    shortName: 'Prival',
  ),
  // Panamá
  BankInfo(
    code: 'PA_GENERAL',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Banco General',
    shortName: 'Banco General',
  ),
  BankInfo(
    code: 'PA_NACIONAL',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Banco Nacional de Panamá (Banconal)',
    shortName: 'Banco Nacional',
  ),
  BankInfo(
    code: 'PA_CAJA_AHORROS',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Caja de Ahorros',
    shortName: 'Caja de Ahorros',
  ),
  BankInfo(
    code: 'PA_BANISTMO',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Banistmo',
    shortName: 'Banistmo',
  ),
  BankInfo(
    code: 'PA_BAC',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'BAC Credomatic Panamá',
    shortName: 'BAC Credomatic',
  ),
  BankInfo(
    code: 'PA_GLOBAL',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Global Bank',
    shortName: 'Global Bank',
  ),
  BankInfo(
    code: 'PA_MULTIBANK',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Multibank',
    shortName: 'Multibank',
  ),
  BankInfo(
    code: 'PA_CREDICORP',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Credicorp Bank',
    shortName: 'Credicorp',
  ),
  BankInfo(
    code: 'PA_SCOTIABANK',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Scotiabank Panamá',
    shortName: 'Scotiabank',
  ),
  BankInfo(
    code: 'PA_STGEORGES',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'St. Georges Bank',
    shortName: 'St. Georges Bank',
  ),
  BankInfo(
    code: 'PA_LAFISE',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Banco LAFISE Panamá',
    shortName: 'LAFISE',
  ),
  BankInfo(
    code: 'PA_FICOHSA',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Banco Ficohsa Panamá',
    shortName: 'Ficohsa',
  ),
  BankInfo(
    code: 'PA_TOWERBANK',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'Towerbank',
    shortName: 'Towerbank',
  ),
  BankInfo(
    code: 'PA_BCT',
    countryCode: 'PA',
    countryName: 'Panamá',
    name: 'BCT Bank International',
    shortName: 'BCT',
  ),
  // Genérico
  BankInfo(
    code: 'OTHER',
    countryCode: 'OTHER',
    countryName: '',
    name: 'Otro Banco / Cooperativa',
    shortName: 'Otro',
  ),
];

final Map<String, BankInfo> _banksByCode = {
  for (final bank in centralAmericaBanks) bank.code: bank,
};

/// Devuelve el banco con [code] o `null` si no existe.
BankInfo? getBankByCode(String code) {
  return _banksByCode[code.trim().toUpperCase()];
}

/// Devuelve los bancos del país indicado (case-insensitive).
List<BankInfo> getBanksByCountry(String countryCode) {
  final normalized = countryCode.trim().toUpperCase();
  return centralAmericaBanks
      .where((bank) => bank.countryCode == normalized)
      .toList();
}
