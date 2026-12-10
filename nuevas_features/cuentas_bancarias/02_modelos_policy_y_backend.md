# 02 — Modelos de Datos, Policy y Backend (`kardex-server`)

Este documento especifica los modelos, la colección MongoDB, `BankAccountPolicy`, la integración en documentos transaccionales y los endpoints HTTP.

---

## 1. Configuración Global (`AppSettings`)

En `kardex/repos/v1/app_settings/models/app_setting_model.py`:
```python
# En BaseAppSetting:
useBankAccounts: bool = False

# En UpdateAppSetting:
useBankAccounts: bool | None = None
```

Espejo en `kardex_app_front` (`app_setting_model.dart` y `AppSettingsPolicy.useBankAccounts`).

---

## 2. Entidad `BankAccount` (Nuevo Módulo `bank_accounts`)

> **Recordatorio Onion CLI:** generar el boilerplate del módulo usando `onion crud-mongo` y mover la capa de dominio a `packages/kardex-business/src/kardex/repos/v1/bank_accounts/`. **Nunca** llamar `Collection.get_instance()` en `__init__`.

### 2.1. Modelos (`kardex/repos/v1/bank_accounts/models/bank_account_model.py`)

```python
from pydantic import BaseModel, Field


class BaseBankAccount(BaseModel):
    bankCode: str = Field(min_length=1, max_length=32)       # Ej: "HN_BAC", "SV_AGRICOLA", "OTHER"
    bankName: str = Field(min_length=1, max_length=80)       # Ej: "BAC Credomatic Honduras"
    countryCode: str = Field(default="", max_length=8)       # Ej: "HN", "SV", "GT", ""
    accountName: str = Field(min_length=1, max_length=64)    # Alias: "BAC Ventas POS"
    holderName: str = Field(min_length=1, max_length=100)    # Titular (OBLIGATORIO)
    accountNumber: str = Field(default="", max_length=40)    # Número de cuenta (OPCIONAL)
    isActive: bool = True


class CreateBankAccount(BaseBankAccount):
    pass


class UpdateBankAccount(BaseModel):
    bankCode: str | None = Field(default=None, min_length=1, max_length=32)
    bankName: str | None = Field(default=None, min_length=1, max_length=80)
    countryCode: str | None = Field(default=None, max_length=8)
    accountName: str | None = Field(default=None, min_length=1, max_length=64)
    holderName: str | None = Field(default=None, min_length=1, max_length=100)
    accountNumber: str | None = Field(default=None, max_length=40)
    isActive: bool | None = None


class BankAccountInDb(BaseBankAccount):
    id: str
    isDeleted: bool = False
    createdAt: int
    updatedAt: int | None = None


class BankAccountSnapshot(BaseModel):
    """Snapshot inmutable incrustado en facturas, recibos y pagos mixtos."""
    id: str
    bankCode: str
    bankName: str
    accountName: str
    holderName: str
    accountNumber: str = ""
```

### 2.2. Colección MongoDB
- Archivo: `kardex/services/mongo_collections/v1/bank_accounts_collection.py`
- `collection_name = "BankAccounts"`
- Índice recomendado: `[("isDeleted", 1), ("isActive", 1), ("accountName", 1)]`

---

## 3. Integración en Documentos Transaccionales

Todos los modelos que registran un método de pago (`PaymentType`: `cash`, `card`, `transfer`, `credit`, `mixed`) agregan dos campos opcionales:

```python
bankAccountId: str | None = None
bankAccountSnapshot: BankAccountSnapshot | None = None
```

### Modelos donde se agregan estos campos:
1. **Facturas (`BaseInvoice` / `CreateInvoice`):** cuando `paymentType in ("transfer", "card")`.
2. **Recibos / Abonos (`BaseReceipt` / `CreateReceipt`):** cuando `paymentType in ("transfer", "card")`.
3. **Pagos Combinados (`MixedPaymentPart`):** cada parte del pago mixto con `paymentType in ("transfer", "card")` lleva su propio `bankAccountId` + `bankAccountSnapshot` (permitiendo pagar una parte con tarjeta en BAC y otra por transferencia en Ficohsa).
4. **Gastos (`BaseExpense` / `CreateExpense`):** si el gasto registra `paymentType in ("transfer", "card")`.
5. **Compras (`PurchaseEntry`):** si la compra registra pago inmediato con `transfer` o `card`.

> **Importante:** el frontend solo envía `bankAccountId`. El backend busca la cuenta en `BankAccounts`, valida que exista y esté activa, y construye el `bankAccountSnapshot` en el servidor (nunca confía en un snapshot enviado por el cliente).

---

## 4. `BankAccountPolicy` (Reglas de Negocio Puras)

Ubicación:
- Backend: `kardex-server/packages/kardex-business/src/kardex/core/policies/finance/bank_account_policy.py`
- Frontend: `kardex_app_front/packages/kardex_business/lib/src/core/policies/finance/bank_account_policy.dart`

### Reglas:
| Método | Regla |
| :--- | :--- |
| `requires_bank_account(use_bank_accounts: bool, payment_type: str) -> bool` | Retorna `True` **solo** si `use_bank_accounts == True` y `payment_type in ("transfer", "card")`. |
| `validate_payment_bank_account(use_bank_accounts, payment_type, bank_account_id)` | Si `requires_bank_account` es `True` y `bank_account_id` está vacío/None → error (`"Debe seleccionar una cuenta bancaria para pagos por transferencia o tarjeta"`). Si `payment_type in ("cash", "credit")` → limpia/ignora `bankAccountId` (`None`). |
| `validate_mixed_payment_bank_accounts(use_bank_accounts, parts)` | Valida cada `MixedPaymentPart` con `validate_payment_bank_account`. |
| `validate_bank_account_fields(bank_code, bank_name, account_name, holder_name)` | Verifica que `bankCode`, `bankName`, `accountName` y `holderName` no estén vacíos (trim). `accountNumber` es opcional. |

---

## 5. Endpoints HTTP

### 5.1. CRUD de Cuentas Bancarias (`/api/v1/bank-accounts`)
Protegido con guard JWT + tenant.

| Método | Ruta | Propósito |
| :--- | :--- | :--- |
| `GET` | `/api/v1/bank-accounts` | Lista cuentas bancarias (soporta filtro `onlyActive=true` para los dropdowns). |
| `GET` | `/api/v1/bank-accounts/{id}` | Obtiene una cuenta por ID. |
| `POST` | `/api/v1/bank-accounts` | Crea una nueva cuenta bancaria. |
| `PATCH` | `/api/v1/bank-accounts/{id}` | Actualiza datos o activa/desactiva (`isActive`). |
| `DELETE` | `/api/v1/bank-accounts/{id}` | Soft-delete (`isDeleted = true`, `isActive = false`). |

### 5.2. Reporte por Cuenta Bancaria (`/api/v1/reports/by-bank-account`)

**Query Params:**
- `startDate: int` (timestamp)
- `endDate: int` (timestamp)
- `branchId: str | None = None` (opcional; todas o sucursal actual)
- `bankAccountId: str | None = None` (opcional; todas las cuentas o una específica)
- `userId: str | None = None` (opcional; filtro por cajero/usuario)

**Lógica de agregación:**
1. Consulta **Facturas** válidas (`!isCancelled`) con `paymentType in ("transfer", "card")` y `bankAccountId != null` (excluyendo `paymentType == "mixed"` para evitar doble conteo, igual que en arqueos).
2. Consulta **Recibos** válidos (`!isDeleted`, `!isCancelled`) —incluyendo los recibos generados por pagos combinados (`isMixedPayment == true`)— con `paymentType in ("transfer", "card")` y `bankAccountId != null`.
3. Agrupa por `bankAccountId` devolviendo:
   ```json
   {
     "startDate": 1733529600000,
     "endDate": 1733615999999,
     "grandTotal": 2540000,
     "accounts": [
       {
         "bankAccountId": "ba_01",
         "bankName": "BAC Credomatic Honduras",
         "accountName": "BAC Ventas POS",
         "holderName": "Inversiones Neptuno S.A.",
         "accountNumber": "741234567",
         "transferTotal": 1500000,
         "transferCount": 8,
         "cardTotal": 1040000,
         "cardCount": 12,
         "totalAmount": 2540000,
         "totalCount": 20
       }
     ],
     "unassignedTotal": 0
   }
   ```
   *(Incluye opcionalmente `unassignedTotal` para transacciones históricas anteriores a activar `useBankAccounts`.)*

### 5.3. Desglose en Arqueos y Turnos
- En `compute_shift_totals` (`shift_totals.py`) y `ReportsController.get_total_results_by_date_range`:
  - Agregar `bankAccountBreakdown: list[BankAccountSummary]` calculado desde las facturas y recibos no anulados del turno/rango.
  - No altera `expectedCash` ni `grandTotal` (solo aporta el desglose informativo de transferencias y tarjetas por cuenta).
