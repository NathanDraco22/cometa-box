"""Catálogo estático de bancos de Centroamérica.

Los códigos son estables y se guardan en ``BankAccount.bankCode``. El catálogo
no vive en MongoDB: es una constante compartida con el paquete Dart.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BankInfo:
    code: str
    countryCode: str
    countryName: str
    name: str
    shortName: str


COUNTRY_NAMES: dict[str, str] = {
    "GT": "Guatemala",
    "SV": "El Salvador",
    "HN": "Honduras",
    "NI": "Nicaragua",
    "CR": "Costa Rica",
    "PA": "Panamá",
    "OTHER": "",
}


def _bank(
    code: str,
    country_code: str,
    name: str,
    short_name: str,
) -> BankInfo:
    return BankInfo(
        code=code,
        countryCode=country_code,
        countryName=COUNTRY_NAMES[country_code],
        name=name,
        shortName=short_name,
    )


CENTRAL_AMERICA_BANKS: tuple[BankInfo, ...] = (
    # Guatemala
    _bank("GT_INDUSTRIAL", "GT", "Banco Industrial (BI)", "Banco Industrial"),
    _bank(
        "GT_BANRURAL",
        "GT",
        "Banco de Desarrollo Rural (Banrural)",
        "Banrural",
    ),
    _bank("GT_GYT", "GT", "Banco G&T Continental", "G&T Continental"),
    _bank("GT_BAM", "GT", "Banco Agromercantil (BAM)", "BAM"),
    _bank("GT_BAC", "GT", "BAC Credomatic Guatemala", "BAC Credomatic"),
    _bank(
        "GT_BANTRAB",
        "GT",
        "Banco de los Trabajadores (Bantrab)",
        "Bantrab",
    ),
    _bank("GT_PROMERICA", "GT", "Banco Promerica Guatemala", "Promerica"),
    _bank("GT_FICOHSA", "GT", "Banco Ficohsa Guatemala", "Ficohsa"),
    _bank("GT_INTERBANCO", "GT", "InterBanco", "InterBanco"),
    _bank("GT_INMOBILIARIO", "GT", "Banco Inmobiliario", "Banco Inmobiliario"),
    _bank(
        "GT_CHN",
        "GT",
        "Crédito Hipotecario Nacional (CHN)",
        "CHN",
    ),
    _bank("GT_VIVIBANCO", "GT", "Vivibanco", "Vivibanco"),
    _bank("GT_AZTECA", "GT", "Banco Azteca Guatemala", "Banco Azteca"),
    _bank("GT_NEXA", "GT", "Nexa Banco", "Nexa"),
    # El Salvador
    _bank("SV_AGRICOLA", "SV", "Banco Agrícola", "Banco Agrícola"),
    _bank("SV_CUSCATLAN", "SV", "Banco Cuscatlán", "Cuscatlán"),
    _bank(
        "SV_BAC",
        "SV",
        "BAC Credomatic El Salvador",
        "BAC Credomatic",
    ),
    _bank(
        "SV_DAVIVIENDA",
        "SV",
        "Banco Davivienda Salvadoreño",
        "Davivienda",
    ),
    _bank("SV_PROMERICA", "SV", "Banco Promerica El Salvador", "Promerica"),
    _bank(
        "SV_HIPOTECARIO",
        "SV",
        "Banco Hipotecario de El Salvador",
        "Banco Hipotecario",
    ),
    _bank(
        "SV_BFA",
        "SV",
        "Banco de Fomento Agropecuario (BFA)",
        "BFA",
    ),
    _bank("SV_INDUSTRIAL", "SV", "Banco Industrial El Salvador", "Banco Industrial"),
    _bank("SV_ABANK", "SV", "ABANK", "ABANK"),
    _bank(
        "SV_ATLANTIDA",
        "SV",
        "Banco Atlántida El Salvador",
        "Banco Atlántida",
    ),
    _bank("SV_AZUL", "SV", "Banco Azul", "Banco Azul"),
    _bank("SV_AZTECA", "SV", "Banco Azteca El Salvador", "Banco Azteca"),
    _bank("SV_FEDECREDITO", "SV", "Sistema Fedecrédito", "Fedecrédito"),
    # Honduras
    _bank("HN_ATLANTIDA", "HN", "Banco Atlántida", "Banco Atlántida"),
    _bank("HN_BAC", "HN", "BAC Credomatic Honduras", "BAC Credomatic"),
    _bank("HN_FICOHSA", "HN", "Banco Ficohsa", "Ficohsa"),
    _bank("HN_OCCIDENTE", "HN", "Banco de Occidente", "Banco de Occidente"),
    _bank("HN_BANPAIS", "HN", "Banco del País (Banpaís)", "Banpaís"),
    _bank(
        "HN_DAVIVIENDA",
        "HN",
        "Banco Davivienda Honduras",
        "Davivienda",
    ),
    _bank("HN_LAFISE", "HN", "Banco LAFISE Honduras", "LAFISE"),
    _bank("HN_PROMERICA", "HN", "Banco Promerica Honduras", "Promerica"),
    _bank("HN_BANRURAL", "HN", "Banrural Honduras", "Banrural"),
    _bank("HN_FICENSA", "HN", "Banco Ficensa", "Ficensa"),
    _bank(
        "HN_BANHCAFE",
        "HN",
        "Banco Hondureño del Café (Banhcafé)",
        "Banhcafé",
    ),
    _bank(
        "HN_BANTRAB",
        "HN",
        "Banco de los Trabajadores (Bantrab)",
        "Bantrab",
    ),
    _bank("HN_POPULAR", "HN", "Banco Popular", "Banco Popular"),
    _bank("HN_CUSCATLAN", "HN", "Banco Cuscatlán Honduras", "Cuscatlán"),
    _bank("HN_AZTECA", "HN", "Banco Azteca Honduras", "Banco Azteca"),
    # Nicaragua
    _bank("NI_LAFISE", "NI", "Banco LAFISE Bancentro", "LAFISE Bancentro"),
    _bank("NI_BAC", "NI", "BAC Credomatic Nicaragua", "BAC Credomatic"),
    _bank(
        "NI_BANPRO",
        "NI",
        "Banco de la Producción (Banpro)",
        "Banpro",
    ),
    _bank("NI_BDF", "NI", "Banco de Finanzas (BDF)", "BDF"),
    _bank("NI_FICOHSA", "NI", "Banco Ficohsa Nicaragua", "Ficohsa"),
    _bank("NI_AVANZ", "NI", "Banco Avanz", "Avanz"),
    _bank(
        "NI_ATLANTIDA",
        "NI",
        "Banco Atlántida Nicaragua",
        "Banco Atlántida",
    ),
    # Costa Rica
    _bank(
        "CR_BNCR",
        "CR",
        "Banco Nacional de Costa Rica (BN)",
        "Banco Nacional",
    ),
    _bank("CR_BCR", "CR", "Banco de Costa Rica (BCR)", "BCR"),
    _bank(
        "CR_POPULAR",
        "CR",
        "Banco Popular y de Desarrollo Comunal",
        "Banco Popular",
    ),
    _bank("CR_BAC", "CR", "BAC Credomatic Costa Rica", "BAC Credomatic"),
    _bank(
        "CR_DAVIVIENDA",
        "CR",
        "Banco Davivienda Costa Rica",
        "Davivienda",
    ),
    _bank("CR_SCOTIABANK", "CR", "Scotiabank Costa Rica", "Scotiabank"),
    _bank("CR_PROMERICA", "CR", "Banco Promerica Costa Rica", "Promerica"),
    _bank("CR_LAFISE", "CR", "Banco LAFISE Costa Rica", "LAFISE"),
    _bank("CR_BCT", "CR", "Banco BCT", "BCT"),
    _bank("CR_IMPROSA", "CR", "Banco Improsa", "Improsa"),
    _bank("CR_GENERAL", "CR", "Banco General Costa Rica", "Banco General"),
    _bank("CR_PRIVAL", "CR", "Prival Bank Costa Rica", "Prival"),
    # Panamá
    _bank("PA_GENERAL", "PA", "Banco General", "Banco General"),
    _bank(
        "PA_NACIONAL",
        "PA",
        "Banco Nacional de Panamá (Banconal)",
        "Banco Nacional",
    ),
    _bank("PA_CAJA_AHORROS", "PA", "Caja de Ahorros", "Caja de Ahorros"),
    _bank("PA_BANISTMO", "PA", "Banistmo", "Banistmo"),
    _bank("PA_BAC", "PA", "BAC Credomatic Panamá", "BAC Credomatic"),
    _bank("PA_GLOBAL", "PA", "Global Bank", "Global Bank"),
    _bank("PA_MULTIBANK", "PA", "Multibank", "Multibank"),
    _bank("PA_CREDICORP", "PA", "Credicorp Bank", "Credicorp"),
    _bank("PA_SCOTIABANK", "PA", "Scotiabank Panamá", "Scotiabank"),
    _bank("PA_STGEORGES", "PA", "St. Georges Bank", "St. Georges Bank"),
    _bank("PA_LAFISE", "PA", "Banco LAFISE Panamá", "LAFISE"),
    _bank("PA_FICOHSA", "PA", "Banco Ficohsa Panamá", "Ficohsa"),
    _bank("PA_TOWERBANK", "PA", "Towerbank", "Towerbank"),
    _bank("PA_BCT", "PA", "BCT Bank International", "BCT"),
    # Genérico
    _bank("OTHER", "OTHER", "Otro Banco / Cooperativa", "Otro"),
)

_BANKS_BY_CODE: dict[str, BankInfo] = {
    bank.code: bank for bank in CENTRAL_AMERICA_BANKS
}


def get_bank_by_code(code: str) -> BankInfo | None:
    """Devuelve el banco con ``code`` o ``None`` si no existe."""

    return _BANKS_BY_CODE.get(code.strip().upper())


def get_banks_by_country(country_code: str) -> list[BankInfo]:
    """Devuelve los bancos del país indicado (case-insensitive)."""

    normalized = country_code.strip().upper()
    return [
        bank
        for bank in CENTRAL_AMERICA_BANKS
        if bank.countryCode == normalized
    ]


__all__ = [
    "CENTRAL_AMERICA_BANKS",
    "COUNTRY_NAMES",
    "BankInfo",
    "get_bank_by_code",
    "get_banks_by_country",
]
