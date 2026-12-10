# Fase 4 — Multi-Sucursales (`Branch` + `branchId` + Header `X-Branch`)

## 1. Propósito y Contexto de Negocio

Preparar el sistema de citas, facturación, recibos, devoluciones y movimientos de caja para operar en **múltiples sucursales** dentro de un mismo tenant (`X-Servin`):

- Existe una entidad **`Branch`** administrable, con **su propio contador atómico de IDs** (`CounterManager`, ej. `"BR-0001"`, `"BR-0002"`, ...).
- Cada tenant nace con una sucursal por defecto garantizada e idempotente llamada **`ORIGIN_BRANCH`** (sembrada en `provision_tenant.py`).
- **Cada documento/entidad operativa lleva su propio `branchId`** explícito (`Appointment`, `AppointmentRequest`, `Invoice`, `Receipt`, `Devolution`, `CashMovement`), con default `"ORIGIN_BRANCH"` para compatibilidad con datos previos.
- El header HTTP **`X-Branch`** (alias `X-Branch-Id`) pasa a ser **exigido** en las peticiones operativas de `/api/v1` (por ahora no altera ni fuerza el filtrado automático de consultas —cada documento usa su `branchId` y los listados filtran por query param `branchId`—, pero se exige y se propaga al contexto `appointmentCtx` para usos futuros).

---

## 1.1. Archivos de Referencia Completos (Paths para Agentes)

Consultar estos archivos verificados como referencia directa (recordando simplificar eliminando `EtagTool` / `Coordinates` si no son necesarios y usando `CounterManager` para los IDs de `Branch` en vez de UUID):

### A. Referencia Backend Python (`kardex_app/kardex-server`)

| Área | Archivo de referencia |
| :--- | :--- |
| **Branches Router / Controller** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\branches\branches_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\branches\branches_controller.py` |
| **Branch Model / Repo / DS / Collection** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\branches\models\branch_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\branches\branches_repository.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\branches\data\branches_datasource.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\branches_collection.py` |
| **Sucursal por defecto (`ORIGIN_BRANCH`)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\default_values\create_default_branch.py` |
| **Referencia `ProductTransaction` (tipos/subtipos)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\product_transactions\models\product_transaction_model.py` |
| **Referencia `branchId` en documentos e índices** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\invoices\models\invoice_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\receipts\models\receipt_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\devolutions\models\devolution_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\shift_cash_movements\models\shift_cash_movement_model.py` |

### B. Referencia Package Dart (`kardex_app/kardex_app_front/packages/kardex_business`)

| Área | Archivo de referencia |
| :--- | :--- |
| **Branch Model / DS / Repo (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\branch\branch_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\data\branche_data_source.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\repositories\branch_repository.dart` |

### C. Puntos Clave a Modificar / Consultar en `appointment_project`

| Área | Archivo en este monorepo |
| :--- | :--- |
| **Guía y reglas del proyecto** | `C:\Users\sytru\Developer\Projects\appointment_project\AGENTS.md` |
| **Middleware Multi-Tenant y `X-Branch`** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\app\middleware\depends\multi_tenant.py` |
| **Router maestro API v1** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\app\api\v1\router.py` |
| **Scripts ONION & OpenAPI** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\onion_new_entity.ps1`<br>`C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\onion_postprocess.py`<br>`C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\export_openapi.py` |
| **Provisioning por tenant (sembrar `ORIGIN_BRANCH`)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\tenant\provision_tenant.py` |
| **ContextVar tenant/branch** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\tenant\__init__.py` |
| **Headers HTTP del cliente (Dart)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\src\tools\http_tool.dart`<br>`C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\appointment_client.dart`<br>`C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\appointment_client_config.dart` |
| **Pipeline de stock en facturación** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\invoices\pipeline\steps\stock_steps.py` |
| **Mapa de errores del cliente (Dart)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\src\core\errors\error_messages.dart` |

---

## 2. Reglas Arquitectónicas (Estándar OKF + `AGENTS.md`)

1. **ONION CLI obligatorio:**
   - Backend + Package Python:
     ```powershell
     cd backend
     ./scripts/onion_new_entity.ps1 -Name branch
     ./scripts/onion_new_entity.ps1 -Name product_movement
     uv run python scripts/onion_postprocess.py
     ```
   - Package Dart (`packages/dart/appointment_business`):
     ```bash
     onion dart branch --reactive
     onion dart product_movement --reactive
     onion dart-cubit branch --output-dir lib/src/domain_blocs --reactive
     onion dart-cubit product_movement --output-dir lib/src/domain_blocs --read-only --reactive
     onion barrel lib/src/domain_blocs --filename domain_blocs.dart
     ```
2. **Backend delgado:** Toda la lógica de negocio, modelos, repositorios, colección, provisioning y `BranchPolicy` viven en `packages/python/appointment_business`. En `backend/app/api/v1/branches/` solo viven router y controller.
3. **Multi-tenant (`X-Servin`):** `BranchesCollection` hereda de `BaseMongoCollection` (por tenant) y registra su `create_indexes()` en `MongoService.create_tenant_indexes` / `provision_tenant.py`.
4. **Soft Delete obligatorio:** A diferencia de `kardex_app` (que hacía `find_one_and_delete`), aquí `BranchesCollection` aplica **soft delete** (`isDeleted = True`, `updatedAt = now`) conforme a `AGENTS.md`.
5. **Policy Objects puros:** `BranchPolicy` en `core/policies/branches/branch_policy.py` (Python) y espejo 1:1 en `lib/src/core/policies/branches/branch_policy.dart` (Dart).

---

## 3. Diseño de la Entidad `Branch` y Sucursal por Defecto

### 3.1. Constantes y Sembrado (`core/default_values/create_default_branch.py`)

```python
ORIGIN_BRANCH_ID = "ORIGIN_BRANCH"
ORIGIN_BRANCH_NAME = "Origen"
```

- `create_default_branch(branch_name: str | None = None) -> BranchInDb`:
  - Usa `BranchesCollection.create_branch_if_absent(ORIGIN_BRANCH_ID, doc)` con `$setOnInsert` + `upsert=True` (100% idempotente: nunca sobrescribe una `ORIGIN_BRANCH` ya personalizada).
  - Se invoca dentro de `provision_tenant()` inmediatamente después de `create_tenant_indexes()`.

### 3.2. Contador Propio de IDs para `Branch`

- Las sucursales creadas manualmente vía `POST /api/v1/branches` generan su `id` usando su propio contador atómico en `CounterManager`:
  - Nombre de contador: `"branches"`
  - Formato: **`"BR-0001"`, `"BR-0002"`, ...** (`prefix="BR-"`, `width=4`, consistente con `"FAC-"`, `"REC-"`, `"DEV-"`, `"MOV-"`).
- `ORIGIN_BRANCH` mantiene su ID literal fijo `"ORIGIN_BRANCH"` sin consumir el contador.

### 3.3. Modelos Pydantic (`repos/v1/branches/models/branch_model.py`)

Inspirado en `kardex_app/branch_model.py` (ligero y con soft delete + `searchPrefixes`):

```python
class BaseBranch(BaseModel):
    name: str = Field(min_length=1)
    idCard: str = ""                 # RUC / NIT / RTN de la sucursal
    address: str = ""
    email: str = ""
    phone: str = ""
    description: str = ""
    imageUrl: str | None = None
    isActive: bool = True


class CreateBranch(BaseBranch):
    pass


class UpdateBranch(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    idCard: str | None = None
    address: str | None = None
    email: str | None = None
    phone: str | None = None
    description: str | None = None
    imageUrl: str | None = None
    isActive: bool | None = None


class BranchInDb(BaseBranch):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
```

### 3.4. Índices en `BranchesCollection`
- `id` (unique)
- `name`
- `isDeleted`
- `TextSearchIndex` sobre `searchPrefixes` (`id`, `name`, `idCard`, `phone`, `address`)

---

## 4. Header `X-Branch` Exigido (`middleware/depends/multi_tenant.py`)

Actualmente `multi_tenant.py` ya extrae `BRANCH_HEADERS = ("x-branch", "x-branch-id")` y lo coloca en `appointmentCtx` y `request.state.branch_id`, pero devuelve `""` si falta.

En Fase 4 se agrega la dependencia **`require_branch`** (en `backend/app/middleware/depends/multi_tenant.py`):

- **Headers aceptados:** `X-Branch` (preferido) o alias `X-Branch-Id`.
- **Validación:**
  - Si falta o está vacío → **`400 BRANCH_REQUIRED`**: `"BRANCH_REQUIRED: the X-Branch header is required."`
  - Patrón válido: `^[A-Za-z0-9][A-Za-z0-9_-]{1,62}$` (acepta `"ORIGIN_BRANCH"`, `"BR-0001"`, etc.). Si no cumple → **`400 BRANCH_INVALID`**.
- **Dónde se aplica `require_branch`:**
  - **Exigido** en todos los routers operativos/de negocio de `/api/v1`: `appointments`, `appointment-requests`, `clients`, `users`, `products`, `invoices`, `receipts`, `devolutions`, `cash-movements`, `app-settings`, `api-keys` y `branches` (escritura/detalle).
  - **Exento (bootstrap/auth)** en los endpoints que se ejecutan *antes* de seleccionar sucursal:
    - `POST/PATCH /api/v1/core-settings` (activación externa desde Service Manager).
    - `/api/v1/auths/*` (`login`, `refresh-token`, `check-user`, `servin-status`).
    - `GET /api/v1/branches` (para que la app pueda listar las sucursales disponibles tras el login y seleccionar una).
- **Comportamiento actual:** Por ahora `X-Branch` **no** filtra automáticamente las consultas ni reemplaza el `branchId` del body; se exige, se valida y queda disponible en `appointmentCtx` / `request.state.branch_id` para reglas futuras.

---

## 5. Propagación de `branchId` a Entidades y Documentos

### 5.1. Matriz de `branchId` por Entidad

| Entidad | Campo `branchId` | Regla de asignación / propagación | Filtro en listados / reportes |
| :--- | :--- | :--- | :--- |
| **`Appointment`** | `branchId: str = ORIGIN_BRANCH_ID` | Se envía explícito en `CreateAppointment` (default `"ORIGIN_BRANCH"`). Actualizable en `UpdateAppointment`. | `branchId` en `GET /appointments` |
| **`AppointmentRequest`** | `branchId: str = ORIGIN_BRANCH_ID` | Se envía en la solicitud (default `"ORIGIN_BRANCH"`). Al aprobar en el pipeline, la `Appointment` creada hereda el `branchId` de la solicitud (o el indicado en el body de aprobación). | `branchId` en `GET /appointment-requests` |
| **`Invoice`** | `branchId: str = ORIGIN_BRANCH_ID` | Se pasa en `CreateInvoice` (default `"ORIGIN_BRANCH"`). Al completar con `paymentType == "mixed"`, los `Receipt` mixtos heredan `invoice.branchId`. | `branchId` en `GET /invoices`, `/totals`, `/totals/by-payment-type`, `/product-sales`, `/by-product/{id}`, `/by-product/{id}/totals`, `/pending/{clientId}` |
| **`Receipt`** | `branchId: str = ORIGIN_BRANCH_ID` | Se pasa en `CreateReceipt` (default `"ORIGIN_BRANCH"`). El pipeline valida que todas las `appliedInvoices` pertenezcan al mismo `branchId` (`BRANCH_MISMATCH`). | `branchId` en `GET /receipts`, `/totals`, `/totals/by-payment-method` |
| **`Devolution`** | `branchId: str = ORIGIN_BRANCH_ID` | Se pasa en `CreateDevolution` (default `"ORIGIN_BRANCH"`). El pipeline valida coincidencia con `originalInvoice.branchId` (`BRANCH_MISMATCH`) o lo hereda si coincide. | `branchId` en `GET /devolutions` |
| **`CashMovement`** | `branchId: str = ORIGIN_BRANCH_ID` | Se pasa en `CreateCashMovement` (default `"ORIGIN_BRANCH"`). | `branchId` en `GET /cash-movements` y `/totals` |
| **`User`** | `defaultBranchId: str = ORIGIN_BRANCH_ID` (opcional) | Indica la sucursal predeterminada del usuario al iniciar sesión (no restringe acceso todavía). | Opcional en `GET /users` |
| **`Client` / `Product`** | *(Catálogo global por tenant)* | Compartidos entre todas las sucursales del mismo tenant (como en `kardex_app`). | Sin cambios |

> **Retrocompatibilidad:** En todos los modelos `InDb` (Python y Dart), `branchId` tiene valor por defecto `"ORIGIN_BRANCH"` para que documentos históricos creados en Fases 1-3 sigan validando y deserializando sin migraciones destructivas.
> En filtros de MongoDB: si se filtra por `branchId == "ORIGIN_BRANCH"`, considerar `{"$or": [{"branchId": "ORIGIN_BRANCH"}, {"branchId": {"$exists": False}}]}` (o un helper común `_branch_filter(branch_id)`) para incluir documentos legacy.

### 5.2. Índices Compuestos Nuevos con `branchId`
Agregar en `create_indexes()` de cada colección:
- `AppointmentsCollection`: `("branchId", 1), ("startAt", 1)` y `("branchId", 1), ("assignedUserId", 1), ("startAt", 1)`
- `AppointmentRequestsCollection`: `("branchId", 1), ("status", 1), ("createdAt", -1)`
- `InvoicesCollection`: `("branchId", 1), ("createdAt", -1)`, `("branchId", 1), ("status", 1), ("createdAt", -1)`, `("branchId", 1), ("saleItems.product.id", 1)`
- `ReceiptsCollection`: `("branchId", 1), ("createdAt", -1)`
- `DevolutionsCollection`: `("branchId", 1), ("createdAt", -1)`
- `CashMovementsCollection`: `("branchId", 1), ("createdAt", -1)` y `("branchId", 1), ("createdBy.id", 1), ("createdAt", -1)`

### 5.3. Actualización Directa de Existencias con `QuantityAttempt` (Menos Llamadas a DB)

Criterio de diseño para producto económico: **se confía en el frontend** para las validaciones previas de inventario al facturar y se prioriza **minimizar las llamadas a MongoDB** (cero lecturas `find_one` previas por producto).

Archivo principal: `packages/python/appointment_business/src/appointment_business/core/invoices/pipeline/steps/stock_steps.py` (y reutilizable en devoluciones).

- **Modelo `QuantityAttempt`** (en `repos/v1/products/models/product_model.py` o `repos/v1/common/models/`):
  ```python
  class QuantityAttempt(BaseModel):
      """Intento de ajuste atómico de stock: positivo suma, negativo resta."""
      productId: str
      delta: int  # > 0 suma existencias, < 0 resta existencias
  ```
- **Método batch en `ProductsCollection` (`apply_quantity_attempts(attempts: list[QuantityAttempt], updated_at: int, session=None)`):**
  - Agrupa/consolida los `delta` por `productId` (omitiendo `delta == 0`).
  - Ejecuta un **único `bulk_write`** de `UpdateOne`:
    ```python
    UpdateOne(
        {"id": product_id, "productType": "item", "isDeleted": False},
        {"$inc": {"account.quantity": delta}, "$set": {"updatedAt": updated_at}},
    )
    ```
  - **1 sola llamada a MongoDB** para todos los ítems de la factura, sin `find_one`, sin verificar existencia del producto, sin lanzar `PRODUCT_NOT_FOUND` y sin validar `INSUFFICIENT_STOCK` en servidor al facturar.
- **Uso en pipelines:**
  - **`DeductStockStep` (completar factura):** genera `QuantityAttempt(productId=item.product.id, delta=-item.quantity)` para cada `saleItem` con `productType == "item"` y llama a `apply_quantity_attempts(...)`.
  - **`RestoreStockStep` (cancelar factura):** genera `QuantityAttempt(productId=item.product.id, delta=+item.quantity)` y llama al mismo `apply_quantity_attempts(...)`.
  - *(Opcional/recomendado por consistencia)* **`Devolutions`:** reutilizar el mismo `apply_quantity_attempts(...)` con `+item.quantity` al completar devolución y `-item.quantity` al cancelarla.

### 5.4. Micro `ProductMovement` (Historial Ultraligero de Movimientos de Producto)

Bitácora mínima de movimientos de inventario (sin saldo histórico ni costos de un Kardex completo), generada automáticamente en **1 sola operación `insert_many`** a partir de los `saleItems` con `productType == "item"` dentro de la misma transacción:

- **Tipos y subtipos:**
  - `type: Literal["in", "out"]` — dirección del movimiento (**entrada** o **salida**).
  - `subType: Literal["add", "remove", "invoice", "invoice_cancellation", "devolution", "devolution_cancellation"]` — **subtipo / tipo de documento** origen (`"add"` / `"remove"` para ajustes directos de existencias y el tipo de documento para operaciones documentales).
- **Modelo (`repos/v1/product_movements/models/product_movement_model.py`):**
  ```python
  ProductMovementType = Literal["in", "out"]
  ProductMovementSubType = Literal[
      "add",
      "remove",
      "invoice",
      "invoice_cancellation",
      "devolution",
      "devolution_cancellation",
  ]


  class BaseProductMovement(BaseModel):
      branchId: str = ORIGIN_BRANCH_ID     # Rama / sucursal
      documentId: str | None = None        # Opcional: correlativo del contador (ej. "FAC-000001"); None en "add"/"remove"
      productId: str
      productName: str = ""
      type: ProductMovementType            # "in" (entrada) o "out" (salida)
      subType: ProductMovementSubType      # "add", "remove" o tipo de documento origen
      quantity: int = Field(gt=0)          # Cantidad positiva; el sentido lo define `type`


  class CreateProductMovement(BaseProductMovement):
      pass


  class UpdateProductMovement(BaseModel):
      pass  # Append-only (los movimientos de producto no se editan)


  class ProductMovementInDb(BaseProductMovement):
      id: str
      createdAt: int                       # Datetime en Unix ms
      updatedAt: int | None = None
      isDeleted: bool = False
  ```
- **Tabla de mapeo por operación (1 solo `insert_many` en la misma `session`):**

| Operación | `type` | `subType` | `documentId` | `QuantityAttempt.delta` |
| :--- | :--- | :--- | :--- | :--- |
| Completar factura | `"out"` | `"invoice"` | `invoice.docNumber` | `-item.quantity` |
| Anular factura (directa o solicitud aprobada) | `"in"` | `"invoice_cancellation"` | `cancellationRequest.docNumber` o `invoice.docNumber` | `+item.quantity` |
| Completar devolución | `"in"` | `"devolution"` | `devolution.docNumber` | `+item.quantity` |
| Cancelar devolución | `"out"` | `"devolution_cancellation"` | `devolution.docNumber` | `-item.quantity` |
| Ajuste manual de stock (sumar) | `"in"` | `"add"` | `None` | `+delta` |
| Ajuste manual de stock (restar) | `"out"` | `"remove"` | `None` | `-delta` |

- **Índices en `ProductMovementsCollection`** (registrados en `provision_tenant.py`; **`documentId` NO lleva índice** por ser opcional):
  - `id` (unique)
  - `(branchId, productId, createdAt desc)`
  - `(productId, createdAt desc)`
  - `(type, subType, createdAt desc)`
  - `(branchId, createdAt desc)`
- **Endpoints de lectura (`GET /api/v1/product-movements`, exige JWT + `X-Branch`):**
  - Filtros: `branchId`, `productId`, `documentId`, `type`, `subType`, `startDate`, `endDate`, `offset`, `limit`, ordenado por `createdAt desc`.
  - `GET /api/v1/product-movements/product/{product_id}`: historial rápido de un producto (con filtros opcionales `branchId`, `type`, `subType`, `startDate`, `endDate`, `offset`, `limit`).

---

## 6. Policy Object (`BranchPolicy`)

Ubicación:
- Python: `packages/python/appointment_business/src/appointment_business/core/policies/branches/branch_policy.py`
- Dart: `packages/dart/appointment_business/lib/src/core/policies/branches/branch_policy.dart`

Reglas puras (sin I/O):
1. **`is_origin_branch(branch_id: str) -> bool`**: `branch_id == ORIGIN_BRANCH_ID`.
2. **`can_delete(branch_id: str) -> PolicyDecision`**:
   - Si `branch_id == ORIGIN_BRANCH_ID` → deniega con `ORIGIN_BRANCH_CANNOT_DELETE`.
   - En otro caso → `PolicyDecision.allow()`.
3. **`can_deactivate(branch_id: str) -> PolicyDecision`**:
   - Si `branch_id == ORIGIN_BRANCH_ID` → deniega con `ORIGIN_BRANCH_CANNOT_DEACTIVATE`.
   - En otro caso → `PolicyDecision.allow()`.
4. **`validate_branch_match(*, document_branch_id: str, related_branch_id: str) -> PolicyDecision`**:
   - Si `document_branch_id != related_branch_id` → deniega con `BRANCH_MISMATCH`.
   - En otro caso → `PolicyDecision.allow()`.

---

## 7. Endpoints REST v1 (`/api/v1/branches`)

| Método | Ruta | Descripción | Permisos | `X-Branch` |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/branches` | Listar todas las sucursales activas del tenant (incluye `ORIGIN_BRANCH`). | Usuario autenticado | Exento (bootstrap) |
| `GET` | `/api/v1/branches/{branch_id}` | Obtener detalle de una sucursal. | Usuario autenticado | Exigido |
| `POST` | `/api/v1/branches` | Crear sucursal nueva (ID secuencial `"BR-0001"`, `"BR-0002"`, ...). | Admin | Exigido |
| `PATCH` | `/api/v1/branches/{branch_id}` | Actualizar datos de la sucursal (`ORIGIN_BRANCH` no puede desactivarse). | Admin | Exigido |
| `DELETE` | `/api/v1/branches/{branch_id}` | Soft delete (`ORIGIN_BRANCH` protegida por `BranchPolicy`). | Admin | Exigido |

---

## 8. Códigos de Error Nuevos (Backend + `defaultErrorMessages` en Dart)

| Código | Motivo |
| :--- | :--- |
| `BRANCH_REQUIRED` | Falta el header `X-Branch` en la petición HTTP (`400`). |
| `BRANCH_INVALID` | El valor del header `X-Branch` tiene un formato inválido (`400`). |
| `BRANCH_NOT_FOUND` | La sucursal especificada no existe o está eliminada (`404`). |
| `BRANCH_MISMATCH` | El documento referencia una factura o entidad de otra sucursal (`422`). |
| `ORIGIN_BRANCH_CANNOT_DELETE` | No se puede eliminar la sucursal por defecto `ORIGIN_BRANCH`. |
| `ORIGIN_BRANCH_CANNOT_DEACTIVATE` | No se puede desactivar la sucursal por defecto `ORIGIN_BRANCH`. |

---

## 9. Checklist de Ejecución — Fase 4

### 9.1. Package Python (`packages/python/appointment_business`)
- [ ] Scaffolding con `./scripts/onion_new_entity.ps1 -Name branch` + `uv run python scripts/onion_postprocess.py`.
- [ ] Crear `core/default_values/create_default_branch.py` (`ORIGIN_BRANCH_ID = "ORIGIN_BRANCH"`) e invocarlo en `provision_tenant.py`.
- [ ] Implementar `Branch` (`BaseBranch`, `CreateBranch`, `UpdateBranch`, `BranchInDb`), `BranchesCollection` (con `create_branch_if_absent`, soft delete e índices) y `BranchesRepository` (usando `CounterManager` con contador `"branches"` y prefijo `"BR-"`).
- [ ] Implementar `BranchPolicy` en `core/policies/branches/branch_policy.py`.
- [ ] Agregar `branchId: str = ORIGIN_BRANCH_ID` en modelos, filtros, colecciones (índices compuestos + helper legacy para `ORIGIN_BRANCH`) y pipelines de `Appointment`, `AppointmentRequest`, `Invoice`, `Receipt`, `Devolution` y `CashMovement` (y `defaultBranchId` opcional en `User`).
- [ ] Validar coincidencia de `branchId` en pipelines `create_receipt` (vs `appliedInvoices`) y `complete_devolution` (vs `originalInvoice`), y propagar `branchId` en `approve_appointment_request` y `complete_invoice` (recibos mixtos).
- [ ] Agregar modelo `QuantityAttempt(productId, delta)` (+ suma / - resta) y método `apply_quantity_attempts` (`bulk_write` con `$inc` en 1 sola llamada a DB) en `ProductsCollection` / `ProductsRepository`, y usarlo en `core/invoices/pipeline/steps/stock_steps.py` (`DeductStockStep` con `-quantity`, `RestoreStockStep` con `+quantity`, confiando en el frontend sin verificar existencia ni stock previo).
- [ ] Implementar micro `ProductMovement` (`ProductMovementsCollection` con `insert_many` e índices en `provision_tenant.py`, `ProductMovementsRepository`, y registro en lote desde `DeductStockStep`/`RestoreStockStep` y devoluciones usando `branchId`, `documentId` = `docNumber`, `quantity` y `createdAt` en Unix ms).
- [ ] Tests de dominio (`uv run pytest -q`, `ruff`, `ty`): contador `"branches"`, `ORIGIN_BRANCH` idempotente, `BranchPolicy`, propagación/validación de `branchId`, filtros por sucursal, `QuantityAttempt` (`+` suma / `-` resta en batch sin `PRODUCT_NOT_FOUND`) y generación en lote de `ProductMovement`.

### 9.2. Backend (`backend/`)
- [ ] Agregar `require_branch` en `app/middleware/depends/multi_tenant.py` (`BRANCH_REQUIRED`, `BRANCH_INVALID`) y aplicarlo a todos los routers operativos de `/api/v1` (dejando exentos `core-settings`, `auths` y `GET /branches`).
- [ ] Completar `app/api/v1/branches/branches_router.py`, `branches_controller.py`, `app/api/v1/product_movements/product_movements_router.py` y `product_movements_controller.py`, y registrarlos en `app/api/v1/router.py`.
- [ ] Actualizar tests HTTP existentes en `backend/test/` para enviar `X-Branch: ORIGIN_BRANCH` y agregar tests específicos de `require_branch` (sin header → `400 BRANCH_REQUIRED`, inválido → `400 BRANCH_INVALID`, exentos pasan sin header).
- [ ] Regenerar `backend/openapi.json` (`uv run python scripts/export_openapi.py`) y ejecutar `uv run pytest -q`.

### 9.3. Package Dart (`packages/dart/appointment_business`)
- [ ] Scaffolding con `onion dart branch --reactive`, `onion dart product_movement --reactive`, `onion dart-cubit branch --output-dir lib/src/domain_blocs --reactive`, `onion dart-cubit product_movement --output-dir lib/src/domain_blocs --read-only --reactive` y `onion barrel lib/src/domain_blocs --filename domain_blocs.dart`.
- [ ] Extender `AppointmentClientConfig` y `AppointmentClient` con `branchId` (default `"ORIGIN_BRANCH"` + setter para cambiar sucursal activa) y enviar `'X-Branch': branchId` desde `HttpTools.generateAuthHeaders()`.
- [ ] Agregar `branchId` (default `'ORIGIN_BRANCH'`) en los modelos y `QueryParams` Dart de `Appointment`, `AppointmentRequest`, `Invoice`, `Receipt`, `Devolution` y `CashMovement` (y `defaultBranchId` opcional en `User`).
- [ ] Implementar `BranchPolicy` en `lib/src/core/policies/branches/branch_policy.dart` con paridad 1:1.
- [ ] Agregar los 6 códigos nuevos en `lib/src/core/errors/error_messages.dart`.
- [ ] Ejecutar `dart analyze` y `dart test` (incluyendo contrato contra `backend/openapi.json` y verificación de header `X-Branch`).
