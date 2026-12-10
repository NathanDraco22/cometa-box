# Fase 3 — Movimientos de Caja (Entradas y Salidas)

## 1. Propósito y Contexto de Negocio

Permitir al establecimiento (spa, salón de belleza, consultorio) registrar **movimientos manuales de efectivo en caja** —entradas (`in`) o salidas (`out`)— con su **monto en centavos** y su **razón/motivo** (por ejemplo: fondo inicial, compra menor de insumos, retiro de efectivo, pago de mensajería), además de consultar el historial filtrado y el balance neto por rango de fechas.

A diferencia de `ShiftCashMovement` en **Kardex**:
- **No hay turnos de caja (`shiftId`) ni sucursales (`branchId`).**
- **No hay integración con módulo de gastos (`registerAsExpense`, `expenseCategory`, `expenseId`).**
- El modelo es directo y minimalista: `type` (`"in"` / `"out"`), `amount` (centavos `> 0`) y `reason` (texto obligatorio), manteniendo trazabilidad (`docNumber`, `createdBy`, timestamps Unix ms y soft delete).

---

## 1.1. Archivos de Referencia Completos (Paths para Agentes)

Consultar estos archivos verificados como referencia directa de estructura, filtros, agregaciones, policies y tests (recordando simplificar eliminando `shiftId`, `branchId` y campos de `expense`):

### A. Referencia Backend Python (`kardex_app/kardex-server`)

| Área | Archivo de referencia |
| :--- | :--- |
| **Router / Controller** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\shift_cash_movements\shift_cash_movements_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\shift_cash_movements\shift_cash_movements_controller.py` |
| **Model & FilterParams** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\shift_cash_movements\models\shift_cash_movement_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\shift_cash_movement_filter_params.py` |
| **Repository / DataSource / Collection** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\shift_cash_movements\shift_cash_movements_repository.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\shift_cash_movements\data\shift_cash_movements_datasource.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\shift_cash_movements_collection.py` |
| **Policy & Casos de uso** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\policies\cash_movements\cash_movement_policy.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\shift_cash_movement_register\process_cash_movement.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\shift_cash_movement_register\delete_cash_movement.py` |
| **Tests de referencia** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\test\test_cash_movements.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\test\test_reports_cash_movements.py` |

### B. Referencia Package Dart (`kardex_app/kardex_app_front/packages/kardex_business`)

| Área | Archivo de referencia |
| :--- | :--- |
| **Policy (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\core\policies\cash_movements\cash_movement_policy.dart` |
| **Model & QueryParams (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\shift_cash_movement_model\shift_cash_movement_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\query_params\shift_cash_movement_query_params.dart` |
| **DataSource & Repository (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\data\shift_cash_movements_data_source.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\repositories\shift_cash_movements_repository.dart` |

### C. Puntos Clave a Modificar / Consultar en `appointment_project`

| Área | Archivo en este monorepo |
| :--- | :--- |
| **Guía y reglas del proyecto** | `C:\Users\sytru\Developer\Projects\appointment_project\AGENTS.md` |
| **Scripts ONION & OpenAPI** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\onion_new_entity.ps1`<br>`C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\onion_postprocess.py`<br>`C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\export_openapi.py` |
| **Router maestro API v1** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\app\api\v1\router.py` |
| **Provisioning de índices por tenant** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\tenant\provision_tenant.py` |
| **Mapa de errores del cliente (Dart)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\src\core\errors\error_messages.dart` |

---

## 2. Reglas Arquitectónicas (Estándar OKF + `AGENTS.md`)

1. **ONION CLI obligatorio:**
   - Backend + Package Python:
     ```powershell
     cd backend
     ./scripts/onion_new_entity.ps1 -Name cash_movement
     uv run python scripts/onion_postprocess.py
     ```
   - Package Dart (`packages/dart/appointment_business`):
     ```bash
     onion dart cash_movement --reactive
     onion dart-cubit cash_movement --output-dir lib/src/domain_blocs --reactive
     onion barrel lib/src/domain_blocs --filename domain_blocs.dart
     ```
2. **Backend delgado:** Toda la lógica de negocio, modelos, repositorios, colección y policy viven en `packages/python/appointment_business`. En `backend/app/api/v1/cash_movements/` solo viven router y controller.
3. **Multi-tenant (`X-Servin`):** `CashMovementsCollection` hereda de `BaseMongoCollection` (resolución por `ContextVar` y cache por tenant) y registra su `create_indexes()` en `provision_tenant.py`.
4. **Centavos (`int`):** `amount`, `totalIn`, `totalOut` y `netBalance` en centavos (`int`). Nunca `float`.
5. **Policy Objects puros:** `CashMovementPolicy` en `core/policies/cash_movements/` (Python) y espejo 1:1 en `lib/src/core/policies/cash_movements/` (Dart).

---

## 3. Diseño de la Entidad `CashMovement` (CLI: `cash_movement`)

### 3.1. Modelos Pydantic (`repos/v1/cash_movements/models/cash_movement_model.py`)

```python
from typing import Literal
from pydantic import BaseModel, Field, field_validator
from appointment_business.repos.v1.common.models import UserInfo

CashMovementType = Literal["in", "out"]


class BaseCashMovement(BaseModel):
    docNumber: str = ""
    type: CashMovementType
    amount: int = Field(gt=0)            # Monto en centavos (> 0)
    reason: str = Field(min_length=1)    # Motivo obligatorio (no vacío)
    createdBy: UserInfo

    @field_validator("reason")
    @classmethod
    def _strip_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("La razón del movimiento no puede estar vacía")
        return cleaned


class CreateCashMovement(BaseModel):
    type: CashMovementType
    amount: int = Field(gt=0)
    reason: str = Field(min_length=1)
    createdBy: UserInfo | None = None    # El controller lo inyecta desde current_user si no viene


class UpdateCashMovement(BaseModel):
    """Solo permite corregir la razón; monto y tipo son inmutables por auditoría."""
    reason: str | None = Field(default=None, min_length=1)


class CashMovementInDb(BaseCashMovement):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
    deletedAt: int | None = None
```

### 3.2. Modelo de Totales (`repos/v1/cash_movements/models/cash_movement_totals_model.py`)

```python
class CashMovementTotals(BaseModel):
    totalIn: int = 0       # Suma de entradas ("in") en centavos
    totalOut: int = 0      # Suma de salidas ("out") en centavos
    netBalance: int = 0    # totalIn - totalOut (puede ser negativo)
    countIn: int = 0
    countOut: int = 0
    count: int = 0
```

### 3.3. Filtros (`repos/v1/common/filter_params/cash_movement_filter_params.py`)

| Parámetro | Tipo | Descripción |
| :--- | :--- | :--- |
| `type` | `Literal["in", "out"] \| None` | Filtrar solo entradas o solo salidas |
| `createdBy` | `str \| None` | Filtrar por `createdBy.id` |
| `startDate` | `int \| None` | Inicio de rango `createdAt` (Unix ms) |
| `endDate` | `int \| None` | Fin de rango `createdAt` (Unix ms) |
| `offset` | `int = 0` | Desplazamiento de paginación |
| `limit` | `int = 50` | Límite de resultados |

### 3.4. Índices en `CashMovementsCollection`
- `id` (unique)
- `docNumber` (unique) — correlativo atómico vía `CounterManager` (ej. `"MOV-000001"`)
- `createdAt desc`
- `(type, createdAt desc)`
- `(createdBy.id, createdAt desc)`
- `TextSearchIndex` sobre `searchPrefixes` (`docNumber`, `reason`, `createdBy.fullName`)

---

## 4. Policy Object (`CashMovementPolicy`)

Ubicación:
- Python: `packages/python/appointment_business/src/appointment_business/core/policies/cash_movements/cash_movement_policy.py`
- Dart: `packages/dart/appointment_business/lib/src/core/policies/cash_movements/cash_movement_policy.dart`

Reglas puras (sin I/O):
1. **`validate_creation(*, billing_enabled: bool, amount: int, reason: str) -> PolicyDecision`**
   - Si `not billing_enabled` → deniega con `BILLING_MODULE_DISABLED`.
   - Si `amount <= 0` → deniega con `CASH_MOVEMENT_INVALID_AMOUNT`.
   - Si `not reason.strip()` → deniega con `CASH_MOVEMENT_EMPTY_REASON`.
   - Si todo es válido → `PolicyDecision.allow()`.
2. **`can_modify_or_delete(*, auth_user_id: str | None, auth_user_role: str | None, created_by_id: str) -> PolicyDecision`**
   - Si `auth_user_id is None` → deniega con `CASH_MOVEMENT_AUTH_REQUIRED`.
   - Permitido únicamente si `auth_user_id == created_by_id` o `auth_user_role == "admin"`.
   - En caso contrario → deniega con `CASH_MOVEMENT_FORBIDDEN`.

> **Integridad contable:** `amount` y `type` nunca se editan. Si se cometió un error en el monto o tipo, el usuario autorizado anula el movimiento (`DELETE`, soft delete con `isDeleted = True` y `deletedAt`) y registra uno nuevo.

---

## 5. Endpoints REST v1 (`/api/v1/cash-movements`)

Todos los endpoints requieren JWT (`get_current_user`) y `X-Servin` (`require_tenant`).

| Método | Ruta | Descripción | Permisos |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/cash-movements` | Crear movimiento de caja (`in` o `out`, `amount`, `reason`). Genera `docNumber` (`MOV-`) e inyecta `createdBy` del usuario autenticado. | Usuario autenticado |
| `GET` | `/api/v1/cash-movements` | Listado paginado y filtrado (`type`, `createdBy`, `startDate`, `endDate`, `offset`, `limit`), ordenado por `createdAt desc`, excluyendo `isDeleted = True`. | Usuario autenticado |
| `GET` | `/api/v1/cash-movements/totals` | Agregación por filtros (`type`, `createdBy`, `startDate`, `endDate`) retornando `CashMovementTotals` (`totalIn`, `totalOut`, `netBalance`, conteos). | Usuario autenticado |
| `GET` | `/api/v1/cash-movements/doc/{doc_number}` | Obtener movimiento por número de documento (`MOV-...`). | Usuario autenticado |
| `GET` | `/api/v1/cash-movements/{movement_id}` | Obtener movimiento por ID. | Usuario autenticado |
| `PATCH` | `/api/v1/cash-movements/{movement_id}` | Editar únicamente `reason`. | Creador o `admin` (`CashMovementPolicy`) |
| `DELETE` | `/api/v1/cash-movements/{movement_id}` | Soft delete (`isDeleted = True`, `deletedAt = now`). | Creador o `admin` (`CashMovementPolicy`) |

---

## 6. Códigos de Error Nuevos (Backend + `defaultErrorMessages` en Dart)

| Código | Motivo |
| :--- | :--- |
| `CASH_MOVEMENT_INVALID_AMOUNT` | El monto del movimiento de caja debe ser mayor a cero. |
| `CASH_MOVEMENT_EMPTY_REASON` | La razón del movimiento de caja es obligatoria. |
| `CASH_MOVEMENT_AUTH_REQUIRED` | Se requiere un usuario autenticado para operar sobre el movimiento de caja. |
| `CASH_MOVEMENT_FORBIDDEN` | Solo el creador del movimiento o un administrador puede modificarlo o anularlo. |

*(Reutiliza `BILLING_MODULE_DISABLED` definido en Fase 2 cuando el módulo de facturación/caja está desactivado en `AppSettings`.)*

---

## 7. Checklist de Ejecución — Fase 3

### 7.1. Package Python (`packages/python/appointment_business`)
- [x] Scaffolding con `./scripts/onion_new_entity.ps1 -Name cash_movement` + `uv run python scripts/onion_postprocess.py`.
- [x] Implementar modelos (`BaseCashMovement`, `CreateCashMovement`, `UpdateCashMovement`, `CashMovementInDb`, `CashMovementTotals`) y `CashMovementFilterParams`.
- [x] Implementar `CashMovementsCollection` (CRUD, filtros por rango/tipo/usuario, agregación de totales, soft delete con `deletedAt`, índices) y registrar `create_indexes()` en `provision_tenant.py`.
- [x] Implementar `CashMovementPolicy` en `core/policies/cash_movements/cash_movement_policy.py`.
- [x] Implementar `CashMovementsRepository` con generación de `docNumber` (`MOV-` vía `CounterManager`), `searchPrefixes`, validación de `AppSettings` y delegación a `CashMovementPolicy`.
- [x] Tests de dominio (`uv run pytest -q`, `ruff`, `ty`): `CashMovementPolicy`, creación `in`/`out`, edición de `reason`, soft delete con permisos y agregación de totales.

### 7.2. Backend (`backend/`)
- [x] Completar `app/api/v1/cash_movements/cash_movements_router.py` y `cash_movements_controller.py`.
- [x] Registrar `cash_movements_router` en `app/api/v1/router.py` bajo `require_tenant`.
- [x] Regenerar `backend/openapi.json` (`uv run python scripts/export_openapi.py`).
- [x] Tests HTTP de endpoints, permisos (creador vs otro staff vs admin), códigos de error y OpenAPI (`uv run pytest -q`).

### 7.3. Package Dart (`packages/dart/appointment_business`)
- [x] Scaffolding con `onion dart cash_movement --reactive`, `onion dart-cubit cash_movement --output-dir lib/src/domain_blocs --reactive` y `onion barrel lib/src/domain_blocs --filename domain_blocs.dart`.
- [x] Implementar modelos espejo (`CashMovementType`, `CreateCashMovement`, `UpdateCashMovement`, `CashMovementInDb`, `CashMovementTotals`) y `CashMovementQueryParams`.
- [x] Implementar métodos custom en DataSource y Repository (`getTotals`, `getByDocNumber`).
- [x] Implementar `CashMovementPolicy` en `lib/src/core/policies/cash_movements/cash_movement_policy.dart` con paridad 1:1 con Python.
- [x] Agregar los 4 códigos nuevos en `lib/src/core/errors/error_messages.dart`.
- [x] Ejecutar `dart analyze` y `dart test` (modelos, policy, cubits/reactive repo y contrato contra `backend/openapi.json`).
