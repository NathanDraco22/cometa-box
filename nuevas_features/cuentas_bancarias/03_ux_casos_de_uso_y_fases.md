# 03 — UX, Casos de Uso y Plan por Fases

Este documento detalla la experiencia de usuario (especialmente el dropdown en los chips de pago), el módulo de Cuentas Bancarias, el Reporte por Cuenta Bancaria y el roadmap de implementación.

---

## 1. UX del Dropdown en los Chips de Pago

### 1.1. Componente Reutilizable: `BankAccountSelectorDropdown`
Ubicación: `lib/widgets/dropdown/bank_account_selector_dropdown.dart`

- Consume las cuentas activas desde `ReadBankAccountCubit` (global en `getIt` / `GlobalCubitProvider`, igual que categorías).
- **Visibilidad automática:**
  - Solo se muestra cuando `AppSettingsPolicy.useBankAccounts == true` **y** el chip seleccionado es **`Transferencia`** o **`Tarjeta`**.
  - Si el usuario cambia el chip a **Efectivo** o **Crédito**, el dropdown se oculta y limpia `selectedBankAccountId = null`.
- **Formato de cada ítem en el dropdown:**
  - Avatar a la izquierda: `CircleAvatar` con el **ícono del banco** desde `assets/images/banks/<code_en_minusculas>.png` (con fallback a `Icons.account_balance` si es `OTHER` o falta el asset).
  - Línea principal: **`<bankShortName> — <accountName>`** (ej. `BAC Credomatic — BAC Ventas POS`)
  - Subtítulo discreto: **`Titular: <holderName>`** (y `• ****4567` si tiene número de cuenta).
- **Auto-selección inteligente:** si el negocio solo tiene **1 cuenta bancaria activa**, puede preseleccionarse automáticamente para agilizar la caja (sin obligar a abrir el dropdown cada vez).
- **Validación visual:** si `useBankAccounts == true` y no hay ninguna cuenta creada todavía, muestra un aviso claro con enlace/botón *"No hay cuentas bancarias configuradas. Crea una en Configuración → Cuentas Bancarias"* y bloquea confirmar el pago por transferencia/tarjeta.

### 1.2. Dónde se integra `BankAccountSelectorDropdown`
1. **Terminal de Venta (`TerminalPaymentConfirmationDialog`):** debajo de los chips de método de pago (`Efectivo`, `Tarjeta`, `Transferencia`, `Crédito`).
2. **Pagos Combinados (`MixedPaymentDialog`):** en cada fila/parte cuyo tipo sea `Tarjeta` o `Transferencia`, aparece su propio `BankAccountSelectorDropdown` compacto.
3. **Recibos / Abonos (`CreateReceiptDialog` / Cuentas por Cobrar):** debajo de los chips de método de pago.
4. **Gastos y Compras:** en el selector de método de pago cuando se elige `Tarjeta` o `Transferencia`.

---

## 2. Módulo de Cuentas Bancarias (UI)

### 2.1. Acceso
- En **Configuración → Ajustes Generales (`AppSettingsScreen`)**:
  - Switch: **"Usar cuentas bancarias"** (`useBankAccounts`).
  - Cuando está activo, aparece el botón/tile **"Gestionar Cuentas Bancarias"** (y también accesible desde el menú de Configuración / Finanzas envuelto en `Gate`).
- **Pantalla `BankAccountsScreen`:**
  - Lista de tarjetas/tabla con: Banco, Nombre/Alias, Titular, Número de cuenta (si tiene), estado (`Activa` / `Inactiva`) y acciones (Editar, Activar/Desactivar).
  - Botón **"Nueva Cuenta Bancaria"** → abre `BankAccountEditorDialog`:
    1. **País** (filtro rápido del catálogo CA, preseleccionado según país fiscal si existe).
    2. **Banco** (dropdown con búsqueda sobre el catálogo de Centroamérica + `Otro`; si elige `Otro`, muestra campo `Nombre del banco`).
    3. **Nombre / Alias de la cuenta** *(obligatorio)*.
    4. **Nombre del titular** *(obligatorio)*.
    5. **Número de cuenta** *(opcional)*.

---

## 3. Reporte por Cuenta Bancaria y Arqueos

### 3.1. Pantalla `BankAccountsReportScreen` (en módulo `finance`)
- **Filtros:** Rango de fechas (Hoy, Ayer, Esta semana, Este mes, Personalizado), Sucursal, Cuenta bancaria (Todas o específica), Usuario/Cajero.
- **Resumen superior (Tarjetas Bento):**
  - Total recibido en Bancos (`Transferencias + Tarjetas`)
  - Total Transferencias
  - Total Tarjetas
- **Tabla / Tarjetas por cuenta:**
  - Una fila/tarjeta por cada cuenta bancaria con: Banco, Alias, Titular, `# Transferencias` / `Monto`, `# Tarjetas` / `Monto`, `Total`.
  - Al tocar una cuenta, opción de ver el detalle de facturas/recibos que entraron a esa cuenta.
- **Exportación:** botón para exportar PDF / Excel o imprimir resumen.

### 3.2. Visores e Impresión
- **`invoice_viewer.dart` y `receipt_viewer.dart`:** cuando el documento tiene `bankAccountSnapshot`, mostrar una fila informativa:
  - `Cuenta bancaria: BAC Credomatic — BAC Ventas POS (Titular: Inversiones Neptuno S.A.)`
- **Arqueo de Turno (`close_shift_dialog`, `shift_viewer`, `shift_printer`, `shift_close_pdf_template`) y Arqueo por Usuario (`user_operations_results`):**
  - Cuando `bankAccountBreakdown` no está vacío, mostrar una subsección **"Desglose por Cuenta Bancaria"** debajo de los totales de Transferencia y Tarjeta.

---

## 4. Plan de Implementación por Fases

### Fase 1 — Backend + Catálogo + CRUD de Cuentas Bancarias
1. Crear `central_america_banks.py` y `central_america_banks.dart`.
2. Agregar `useBankAccounts` en `AppSettings` (backend + frontend).
3. Crear módulo `bank_accounts` en `kardex-server` (colección `BankAccounts`, repo, datasource, router, controller) y `BankAccountPolicy`.
4. Crear repositorio reactivo `BankAccountsRepository`, `ReadBankAccountCubit` / `WriteBankAccountCubit`, `BankAccountsScreen` y `BankAccountEditorDialog` en `kardex_app_front` (`main`).
5. Tests unitarios de `BankAccountPolicy` y CRUD backend.

### Fase 2 — Integración en Pagos (Chips + Dropdown + Snapshot)
1. Agregar `bankAccountId` y `bankAccountSnapshot` en `Invoice`, `Receipt`, `MixedPaymentPart` (y `Expense`/`PurchaseEntry` donde aplique) + validación en `BankAccountPolicy` en backend.
2. Crear `BankAccountSelectorDropdown` e integrarlo en:
   - `TerminalPaymentConfirmationDialog`
   - `MixedPaymentDialog`
   - `CreateReceiptDialog` (abonos)
   - Gastos / Compras con transferencia o tarjeta
3. Mostrar `bankAccountSnapshot` en `invoice_viewer.dart` y `receipt_viewer.dart`.
4. Tests de facturación, recibos y pagos mixtos con `useBankAccounts=True` (obligatorio) y `useBankAccounts=False` (ignorado).

### Fase 3 — Reporte por Cuenta Bancaria, Arqueos y Sincronización `lite`
1. Implementar `GET /api/v1/reports/by-bank-account` y `bankAccountBreakdown` en turnos/arqueos.
2. Crear `BankAccountsReportScreen` y agregar la sección de desglose por cuenta en arqueos (UI, PDF y ticket térmico).
3. Sincronizar `main` → `lite` verificando invariantes de `wiki/ramas_main_vs_lite.md`.
4. Verificación completa (`ruff`, `ty`, `pytest`, `dart analyze`, `flutter analyze`, `flutter test`).
