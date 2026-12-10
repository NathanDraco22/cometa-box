# Cuentas Bancarias (`useBankAccounts`)

Especificación técnica y funcional completa para la feature **"Usar cuentas bancarias"** en **Kardex App** (`kardex-server` + `kardex_app_front`).

---

## 1. Resumen Ejecutivo

- **Activación opcional:** controlada por `AppSettings.useBankAccounts: bool = False` (*"Usar cuentas bancarias"*), apagada por defecto.
- **Módulo de Cuentas Bancarias:** cuando `useBankAccounts == true`, el usuario puede crear, editar y desactivar cuentas bancarias indicando:
  - **Banco** (obligatorio, desde el catálogo de bancos de Centroamérica + opción *Otro*).
  - **Nombre / Alias de la cuenta** (obligatorio, ej. *"BAC Ventas POS"*).
  - **Nombre del titular** (obligatorio, ej. *"Inversiones Neptuno S.A."*).
  - **Número de cuenta** (opcional).
- **Aplicación transversal:** en **todo flujo que use Transferencia (`transfer`) o Tarjeta (`card`)** —Terminal de Venta / Facturas, Recibos / Abonos, Pagos Combinados (`mixedPayments`), y Gastos/Compras que registren método de pago— elegir una cuenta bancaria pasa a ser **obligatorio**.
- **UX en chips de pago:** cuando el usuario selecciona el chip de **Transferencia** o **Tarjeta**, aparece inmediatamente debajo/al lado un **dropdown con las cuentas bancarias activas**.
- **Reportes y Arqueos:** desglose de totales por cuenta bancaria en arqueos/turnos y un **Reporte por Cuenta Bancaria** por rango de fechas.

---

## 2. Índice de Documentación

| Documento | Contenido |
| :--- | :--- |
| [`01_catalogo_bancos_centroamerica.md`](./01_catalogo_bancos_centroamerica.md) | Catálogo oficial de bancos que operan en Centroamérica (GT, SV, HN, NI, CR, PA + *Otro*) con `code`, `name`, `shortName` y `countryCode`. |
| [`02_modelos_policy_y_backend.md`](./02_modelos_policy_y_backend.md) | `AppSettings.useBankAccounts`, colección `BankAccounts`, snapshot inmutable en documentos (`Invoice`, `Receipt`, `MixedPaymentPart`, etc.), `BankAccountPolicy`, endpoints CRUD y consultas de reporte/arqueo. |
| [`03_ux_casos_de_uso_y_fases.md`](./03_ux_casos_de_uso_y_fases.md) | UX del dropdown en los chips de pago, pantalla de Cuentas Bancarias, Reporte por Cuenta Bancaria, casos de uso, casos borde y plan de implementación por fases (`main` → `lite`). |

---

## 3. Reglas de Oro del Diseño

1. **Snapshot histórico en documentos:** cada factura, recibo o pago mixto guarda `bankAccountId` **más un snapshot inmutable** (`bankAccountSnapshot`: `bankName`, `accountName`, `holderName`, `accountNumber`). Si el usuario renombra o desactiva una cuenta después, el historial contable, los visores y las reimpresiones siguen mostrando exactamente los datos originales.
2. **Validación en Policy Object:** toda regla de obligatoriedad y validación vive en:
   - Backend: `kardex-server/packages/kardex-business/src/kardex/core/policies/finance/bank_account_policy.py`
   - Frontend: `kardex_app_front/packages/kardex_business/lib/src/core/policies/finance/bank_account_policy.dart`
3. **Desactivación segura:** apagar `useBankAccounts` en `AppSettings` no borra cuentas ni datos históricos; solo oculta el módulo y deja de exigir cuenta en nuevos pagos.
4. **Soft-delete / desactivación de cuentas:** una cuenta bancaria que ya fue usada en transacciones se desactiva (`isActive = false`), no se destruye físicamente, para que los reportes históricos por cuenta sigan íntegros.
