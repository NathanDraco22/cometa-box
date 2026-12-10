# 01 — Catálogo de Bancos de Centroamérica

Catálogo estructurado de los principales bancos que operan en los 6 países de Centroamérica (Guatemala, El Salvador, Honduras, Nicaragua, Costa Rica y Panamá), más una opción genérica `OTHER` para cooperativas, bancos locales o billeteras no listadas.

> **Dónde vivir este catálogo:** como constante/archivo estático compartido en `kardex-server` (`kardex/core/constants/central_america_banks.py`) y su espejo en `kardex_app_front` (`packages/kardex_business/lib/src/core/constants/central_america_banks.dart`). No requiere colección en MongoDB.

---

## Estructura de cada entrada

```json
{
  "code": "HN_BAC",
  "countryCode": "HN",
  "countryName": "Honduras",
  "name": "BAC Credomatic Honduras",
  "shortName": "BAC Credomatic",
  "iconAsset": "assets/images/banks/hn_bac.png"
}
```

> **Assets e íconos de bancos (`CircleAvatar`):**
> - **Pendiente de diseño/assets:** conseguir los íconos/logos cuadrados (o circulares) de cada banco y guardarlos en `kardex_app_front/assets/images/banks/<code_en_minusculas>.png` (ej. `hn_bac.png`, `sv_agricola.png`, `gt_industrial.png`).
> - Registrar `- assets/images/banks/` en `kardex_app_front/pubspec.yaml`.
> - En la UI (`BankAccountAvatar` / `CircleAvatar`), renderizar el asset del banco y usar un **fallback automático** (`Icons.account_balance` o iniciales del banco) cuando el banco sea `OTHER` o el archivo aún no exista.

> **Tip de UX:** en el selector de banco, mostrar un filtro rápido por país (preseleccionando automáticamente el país fiscal de `AppSettings.fiscal.countryCode` si está configurado, ej. `HN` o `SV`) y buscador por texto.

---

## Listado por País

### Honduras (`HN`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `HN_ATLANTIDA` | Banco Atlántida | Banco Atlántida |
| `HN_BAC` | BAC Credomatic Honduras | BAC Credomatic |
| `HN_FICOHSA` | Banco Ficohsa | Ficohsa |
| `HN_OCCIDENTE` | Banco de Occidente | Banco de Occidente |
| `HN_BANPAIS` | Banco del País (Banpaís) | Banpaís |
| `HN_DAVIVIENDA` | Banco Davivienda Honduras | Davivienda |
| `HN_LAFISE` | Banco LAFISE Honduras | LAFISE |
| `HN_PROMERICA` | Banco Promerica Honduras | Promerica |
| `HN_BANRURAL` | Banrural Honduras | Banrural |
| `HN_FICENSA` | Banco Ficensa | Ficensa |
| `HN_BANHCAFE` | Banco Hondureño del Café (Banhcafé) | Banhcafé |
| `HN_BANTRAB` | Banco de los Trabajadores (Bantrab) | Bantrab |
| `HN_POPULAR` | Banco Popular | Banco Popular |
| `HN_CUSCATLAN` | Banco Cuscatlán Honduras | Cuscatlán |
| `HN_AZTECA` | Banco Azteca Honduras | Banco Azteca |

### El Salvador (`SV`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `SV_AGRICOLA` | Banco Agrícola | Banco Agrícola |
| `SV_CUSCATLAN` | Banco Cuscatlán | Cuscatlán |
| `SV_BAC` | BAC Credomatic El Salvador | BAC Credomatic |
| `SV_DAVIVIENDA` | Banco Davivienda Salvadoreño | Davivienda |
| `SV_PROMERICA` | Banco Promerica El Salvador | Promerica |
| `SV_HIPOTECARIO` | Banco Hipotecario de El Salvador | Banco Hipotecario |
| `SV_BFA` | Banco de Fomento Agropecuario (BFA) | BFA |
| `SV_INDUSTRIAL` | Banco Industrial El Salvador | Banco Industrial |
| `SV_ABANK` | ABANK | ABANK |
| `SV_ATLANTIDA` | Banco Atlántida El Salvador | Banco Atlántida |
| `SV_AZUL` | Banco Azul | Banco Azul |
| `SV_AZTECA` | Banco Azteca El Salvador | Banco Azteca |
| `SV_FEDECREDITO` | Sistema Fedecrédito | Fedecrédito |

### Guatemala (`GT`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `GT_INDUSTRIAL` | Banco Industrial (BI) | Banco Industrial |
| `GT_BANRURAL` | Banco de Desarrollo Rural (Banrural) | Banrural |
| `GT_GYT` | Banco G&T Continental | G&T Continental |
| `GT_BAM` | Banco Agromercantil (BAM) | BAM |
| `GT_BAC` | BAC Credomatic Guatemala | BAC Credomatic |
| `GT_BANTRAB` | Banco de los Trabajadores (Bantrab) | Bantrab |
| `GT_PROMERICA` | Banco Promerica Guatemala | Promerica |
| `GT_FICOHSA` | Banco Ficohsa Guatemala | Ficohsa |
| `GT_INTERBANCO` | InterBanco | InterBanco |
| `GT_INMOBILIARIO` | Banco Inmobiliario | Banco Inmobiliario |
| `GT_CHN` | Crédito Hipotecario Nacional (CHN) | CHN |
| `GT_VIVIBANCO` | Vivibanco | Vivibanco |
| `GT_AZTECA` | Banco Azteca Guatemala | Banco Azteca |
| `GT_NEXA` | Nexa Banco | Nexa |

### Nicaragua (`NI`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `NI_LAFISE` | Banco LAFISE Bancentro | LAFISE Bancentro |
| `NI_BAC` | BAC Credomatic Nicaragua | BAC Credomatic |
| `NI_BANPRO` | Banco de la Producción (Banpro) | Banpro |
| `NI_BDF` | Banco de Finanzas (BDF) | BDF |
| `NI_FICOHSA` | Banco Ficohsa Nicaragua | Ficohsa |
| `NI_AVANZ` | Banco Avanz | Avanz |
| `NI_ATLANTIDA` | Banco Atlántida Nicaragua | Banco Atlántida |

### Costa Rica (`CR`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `CR_BNCR` | Banco Nacional de Costa Rica (BN) | Banco Nacional |
| `CR_BCR` | Banco de Costa Rica (BCR) | BCR |
| `CR_POPULAR` | Banco Popular y de Desarrollo Comunal | Banco Popular |
| `CR_BAC` | BAC Credomatic Costa Rica | BAC Credomatic |
| `CR_DAVIVIENDA` | Banco Davivienda Costa Rica | Davivienda |
| `CR_SCOTIABANK` | Scotiabank Costa Rica | Scotiabank |
| `CR_PROMERICA` | Banco Promerica Costa Rica | Promerica |
| `CR_LAFISE` | Banco LAFISE Costa Rica | LAFISE |
| `CR_BCT` | Banco BCT | BCT |
| `CR_IMPROSA` | Banco Improsa | Improsa |
| `CR_GENERAL` | Banco General Costa Rica | Banco General |
| `CR_PRIVAL` | Prival Bank Costa Rica | Prival |

### Panamá (`PA`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `PA_GENERAL` | Banco General | Banco General |
| `PA_NACIONAL` | Banco Nacional de Panamá (Banconal) | Banco Nacional |
| `PA_CAJA_AHORROS` | Caja de Ahorros | Caja de Ahorros |
| `PA_BANISTMO` | Banistmo | Banistmo |
| `PA_BAC` | BAC Credomatic Panamá | BAC Credomatic |
| `PA_GLOBAL` | Global Bank | Global Bank |
| `PA_MULTIBANK` | Multibank | Multibank |
| `PA_CREDICORP` | Credicorp Bank | Credicorp |
| `PA_SCOTIABANK` | Scotiabank Panamá | Scotiabank |
| `PA_STGEORGES` | St. Georges Bank | St. Georges Bank |
| `PA_LAFISE` | Banco LAFISE Panamá | LAFISE |
| `PA_FICOHSA` | Banco Ficohsa Panamá | Ficohsa |
| `PA_TOWERBANK` | Towerbank | Towerbank |
| `PA_BCT` | BCT Bank International | BCT |

### Genérico / Personalizado (`OTHER`)
| `code` | `name` | `shortName` |
| :--- | :--- | :--- |
| `OTHER` | Otro Banco / Cooperativa | Otro |

> Cuando el usuario elige `OTHER`, la UI muestra un campo de texto obligatorio `customBankName` (ej. *"Cooperativa Sagrada Familia"*) que se guarda como `bankName`.
