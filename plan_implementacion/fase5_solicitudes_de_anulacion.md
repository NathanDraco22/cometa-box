# Fase 5 — Solicitudes de Anulación de Facturas y Recibos

## 1. Propósito y Contexto de Negocio

Incorporar un flujo controlado de **solicitud y aprobación de anulaciones** para facturas completadas (`InvoiceCancellationRequest`) y recibos (`ReceiptCancellationRequest`), de modo que un usuario operativo (`staff`) pueda solicitar la anulación con un motivo y un administrador (`admin`) la apruebe o rechace:

- **Al aprobar una `InvoiceCancellationRequest`** (transacción atómica):
  1. Revierte stock de los `saleItems` con `productType == "item"` mediante `QuantityAttempt(+quantity)` (1 solo `bulk_write`).
  2. Registra los micro `ProductMovement` con `type = "in"`, `subType = "invoice_cancellation"`, `documentId = request.docNumber` (1 solo `insert_many`).
  3. Cancela automáticamente los recibos mixtos asociados (`isMixedPayment == True`).
  4. Desvincula `Appointment.invoiceId` si la factura provenía de una cita.
  5. Marca la factura como `status = "cancelled"` con `cancellationRequestId = request.id`, `cancelledAt`, `cancelledBy`, `cancellationReason`.
  6. Marca la solicitud como `status = "approved"` con `reviewedBy`, `reviewedAt`, `reviewNotes`.
- **Al aprobar una `ReceiptCancellationRequest`** (transacción atómica):
  1. Revierte `amountApplied` en cada factura de `appliedInvoices`, recalculando `financialStatus` (`pending` / `partiallyPaid`) y limpiando `paidAt`.
  2. Marca el recibo como `isDeleted = True`, `deletedAt`, `cancelledAt`, `cancelledBy`, `cancellationReason`, `cancellationRequestId = request.id`.
  3. Marca la solicitud como `status = "approved"` con `reviewedBy`, `reviewedAt`, `reviewNotes`.
- **Opcional y configurable en `AppSettings`:** flags `useInvoiceCancellations` y `useReceiptCancellations` (igual que en `kardex_app`). Sin `shiftId` (no hay turnos en este proyecto).

---

## 1.1. Archivos de Referencia Completos (Paths para Agentes)

Consultar estos archivos verificados en `kardex_app` (recordando omitir `invoiceShiftId` / `receiptShiftId` / validación de turnos y reutilizar `QuantityAttempt` + micro `ProductMovement`):

### A. Referencia Backend Python (`kardex_app/kardex-server`)

| Área | Archivo de referencia |
| :--- | :--- |
| **Invoice Cancellation (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\invoice_cancellation_requests\invoice_cancellation_requests_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\invoice_cancellation_requests\invoice_cancellation_requests_controller.py` |
| **Invoice Cancellation (Model / Repo / DS / Collection / Filter)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\invoice_cancellation_requests\models\invoice_cancellation_request_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\invoice_cancellation_requests\invoice_cancellation_requests_repository.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\invoice_cancellation_requests\data\invoice_cancellation_requests_datasource.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\invoice_cancellation_requests_collection.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\invoice_cancellation_request_filter_params.py` |
| **Receipt Cancellation (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\receipt_cancellation_requests\receipt_cancellation_requests_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\receipt_cancellation_requests\receipt_cancellation_requests_controller.py` |
| **Receipt Cancellation (Model / Repo / DS / Collection / Filter)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\receipt_cancellation_requests\models\receipt_cancellation_request_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\receipt_cancellation_requests\receipt_cancellation_requests_repository.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\receipt_cancellation_requests\data\receipt_cancellation_requests_datasource.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\receipt_cancellation_requests_collection.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\receipt_cancellation_request_filter_params.py` |
| **Casos de uso / Orquestadores** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\invoice_cancellation_register\create_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\invoice_cancellation_register\approve_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\invoice_cancellation_register\reject_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\invoice_cancellation_register\cancel_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\receipt_cancellation_register\create_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\receipt_cancellation_register\approve_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\receipt_cancellation_register\reject_cancellation_request.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\receipt_cancellation_register\cancel_cancellation_request.py` |
| **Tests de referencia** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\test\test_invoice_cancellation_requests.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\test\test_receipt_cancellation_requests.py` |

### B. Referencia Package Dart (`kardex_app/kardex_app_front/packages/kardex_business`)

| Área | Archivo de referencia |
| :--- | :--- |
| **Models (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\invoice_cancellation_request\invoice_cancellation_request_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\receipt_cancellation_request\receipt_cancellation_request_model.dart` |
| **QueryParams / DataSources / Repositories (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\query_params\invoice_cancellation_request_query_params.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\query_params\receipt_cancellation_request_query_params.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\data\invoice_cancellation_requests_data_source.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\data\receipt_cancellation_requests_data_source.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\repositories\invoice_cancellation_requests_repository.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\repositories\receipt_cancellation_requests_repository.dart` |

### C. Puntos Clave a Modificar / Consultar en `appointment_project`

| Área | Archivo en este monorepo |
| :--- | :--- |
| **Guía y reglas del proyecto** | `C:\Users\sytru\Developer\Projects\appointment_project\AGENTS.md` |
| **Pipelines de cancelación existentes** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\invoices\cancel_invoice.py`<br>`C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\invoices\pipeline\steps\stock_steps.py` |
| **Router maestro API v1** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\app\api\v1\router.py` |
| **Provisioning de índices por tenant** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\tenant\provision_tenant.py` |
| **AppSettings (Python)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\repos\v1\app_settings\models\app_setting_model.py` |
| **Mapa de errores del cliente (Dart)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\src\core\errors\error_messages.dart` |

---

## 2. Reglas Arquitectónicas (Estándar OKF + `AGENTS.md`)

1. **ONION CLI obligatorio:**
   - Backend + Package Python:
     ```powershell
     cd backend
     ./scripts/onion_new_entity.ps1 -Name invoice_cancellation_request
     ./scripts/onion_new_entity.ps1 -Name receipt_cancellation_request
     uv run python scripts/onion_postprocess.py
     ```
   - Package Dart (`packages/dart/appointment_business`):
     ```bash
     onion dart invoice_cancellation_request --reactive
     onion dart receipt_cancellation_request --reactive
     onion dart-cubit invoice_cancellation_request --output-dir lib/src/domain_blocs --reactive
     onion dart-cubit receipt_cancellation_request --output-dir lib/src/domain_blocs --reactive
     onion barrel lib/src/domain_blocs --filename domain_blocs.dart
     ```
2. **Multi-tenant + Multi-sucursal:** Todas las rutas exigen `X-Servin` y `X-Branch`; cada solicitud hereda el `branchId` de la factura o recibo origen.
3. **Correlativos propios (`CounterManager`):**
   - `InvoiceCancellationRequest`: contador `"invoice_cancellation_requests"`, prefijo `"ANF-"` (`ANF-000001`).
   - `ReceiptCancellationRequest`: contador `"receipt_cancellation_requests"`, prefijo `"ANR-"` (`ANR-000001`).
4. **AppSettings opcionales:** Agregar `useInvoiceCancellations: bool = False` y `useReceiptCancellations: bool = False` en `AppSetting` (Python + Dart).

---

## 3. Diseño de Entidades

### 3.1. `InvoiceCancellationRequest` (CLI: `invoice_cancellation_request`)

```python
CancellationRequestStatus = Literal["pending", "approved", "rejected", "cancelled"]


class BaseInvoiceCancellationRequest(BaseModel):
    docNumber: str = ""
    branchId: str = ORIGIN_BRANCH_ID
    invoiceId: str
    invoiceDocNumber: str
    invoiceTotal: int
    invoicePaymentType: PaymentType
    invoiceStatus: InvoiceStatus
    clientId: str
    clientInfo: ClientInfo
    reason: str = Field(min_length=3)
    requestedBy: UserInfo


class CreateInvoiceCancellationRequest(BaseModel):
    invoiceId: str
    reason: str = Field(min_length=3)
    requestedBy: UserInfo | None = None  # Inyectado desde current_user si se omite


class ApproveCancellationRequestBody(BaseModel):
    reviewNotes: str = ""


class RejectCancellationRequestBody(BaseModel):
    reviewNotes: str = Field(min_length=3)


class InvoiceCancellationRequestInDb(BaseInvoiceCancellationRequest):
    id: str
    status: CancellationRequestStatus = "pending"
    reviewedBy: UserInfo | None = None
    reviewedAt: int | None = None
    reviewNotes: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
```

### 3.2. `ReceiptCancellationRequest` (CLI: `receipt_cancellation_request`)

```python
class BaseReceiptCancellationRequest(BaseModel):
    docNumber: str = ""
    branchId: str = ORIGIN_BRANCH_ID
    receiptId: str
    receiptDocNumber: str
    receiptTotal: int
    receiptPaymentMethod: PaymentMethod
    clientId: str
    clientInfo: ClientInfo
    reason: str = Field(min_length=3)
    requestedBy: UserInfo


class CreateReceiptCancellationRequest(BaseModel):
    receiptId: str
    reason: str = Field(min_length=3)
    requestedBy: UserInfo | None = None


class ReceiptCancellationRequestInDb(BaseReceiptCancellationRequest):
    id: str
    status: CancellationRequestStatus = "pending"
    reviewedBy: UserInfo | None = None
    reviewedAt: int | None = None
    reviewNotes: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
```

### 3.3. Campo de trazabilidad en `Invoice` y `Receipt`
- Agregar `cancellationRequestId: str | None = None` en `BaseInvoice` y `BaseReceipt` (y sus espejos Dart) para enlazar el documento anulado con la solicitud aprobada.

### 3.4. Índices en Colecciones (registrados en `provision_tenant.py`)
- `InvoiceCancellationRequestsCollection`: `id` (unique), `docNumber` (unique), `(branchId, status, createdAt desc)`, `(invoiceId, status)`, `requestedBy.id`.
- `ReceiptCancellationRequestsCollection`: `id` (unique), `docNumber` (unique), `(branchId, status, createdAt desc)`, `(receiptId, status)`, `requestedBy.id`.

---

## 4. Policy Object (`CancellationRequestPolicy`)

Ubicación:
- Python: `packages/python/appointment_business/src/appointment_business/core/policies/cancellations/cancellation_request_policy.py`
- Dart: `packages/dart/appointment_business/lib/src/core/policies/cancellations/cancellation_request_policy.dart`

Reglas puras (sin I/O):
1. **`can_create_invoice_request(*, enabled: bool, invoice_status: str, has_pending_request: bool, has_active_receipts: bool) -> PolicyDecision`**
   - Si `not enabled` → `INVOICE_CANCELLATIONS_DISABLED`.
   - Solo facturas `"completed"` → `INVOICE_NOT_COMPLETED`.
   - Si ya existe una solicitud `"pending"` para esa factura → `CANCELLATION_REQUEST_ALREADY_PENDING`.
   - Si la factura tiene recibos de abono no-mixtos activos, exigir anular los recibos primero → `INVOICE_HAS_ACTIVE_RECEIPTS`.
2. **`can_create_receipt_request(*, enabled: bool, is_deleted: bool, is_mixed_payment: bool, has_pending_request: bool) -> PolicyDecision`**
   - Si `not enabled` → `RECEIPT_CANCELLATIONS_DISABLED`.
   - Si ya está cancelado/eliminado → `RECEIPT_ALREADY_CANCELLED`.
   - Si `is_mixed_payment` → `RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY` (se cancela al anular su factura).
   - Si ya existe una solicitud `"pending"` → `CANCELLATION_REQUEST_ALREADY_PENDING`.
3. **`can_review(*, current_status: str, reviewer_role: str) -> PolicyDecision`**
   - Exige `current_status == "pending"` (`CANCELLATION_REQUEST_NOT_PENDING`) y `reviewer_role == "admin"` (`CANCELLATION_REVIEW_FORBIDDEN`).
4. **`can_cancel_own_request(*, current_status: str, requester_id: str, actor_id: str, actor_role: str) -> PolicyDecision`**
   - Exige `current_status == "pending"` (`CANCELLATION_REQUEST_NOT_PENDING`) y `actor_id == requester_id or actor_role == "admin"` (`CANCELLATION_CANCEL_FORBIDDEN`).

---

## 5. Pipelines Transaccionales y Notificación Post-Commit

1. **Aprobar `InvoiceCancellationRequest` (`core/cancellations/approve_invoice_cancellation.py`):**
   - Abre transacción MongoDB (`session`):
     - Valida la solicitud con `CancellationRequestPolicy.can_review(...)` y carga la factura.
     - Reutiliza el flujo de cancelación de factura dentro de la misma `session`:
       - `QuantityAttempt(+item.quantity)` en `bulk_write` sobre `ProductsCollection`.
       - `ProductMovement` (`type="in"`, `subType="invoice_cancellation"`, `documentId=request.docNumber`, `branchId=invoice.branchId`) en `insert_many` sobre `ProductMovementsCollection`.
       - Cancela recibos mixtos asociados (`cancellationRequestId = request.id`).
       - Desvincula `Appointment.invoiceId` si aplica.
       - Marca `invoice.status = "cancelled"`, `cancellationRequestId = request.id`.
     - Actualiza la solicitud a `status = "approved"`, `reviewedBy`, `reviewedAt`, `reviewNotes`.
   - **Post-commit:** `AppNotifier` envía alerta opcional a Telegram (`generalChatId`).

2. **Aprobar `ReceiptCancellationRequest` (`core/cancellations/approve_receipt_cancellation.py`):**
   - Abre transacción MongoDB (`session`):
     - Valida la solicitud con `CancellationRequestPolicy.can_review(...)` y carga el recibo.
     - Revierte `amountApplied` en cada factura de `appliedInvoices` (recalculando `financialStatus` y limpiando `paidAt`).
     - Marca el recibo como cancelado (`isDeleted = True`, `cancellationRequestId = request.id`).
     - Actualiza la solicitud a `status = "approved"`, `reviewedBy`, `reviewedAt`, `reviewNotes`.
   - **Post-commit:** `AppNotifier` envía alerta opcional a Telegram (`generalChatId`).

---

## 6. Endpoints REST v1 (exigen JWT + `X-Servin` + `X-Branch`)

### 6.1. `/api/v1/invoice-cancellation-requests`
- `POST /api/v1/invoice-cancellation-requests` — Crear solicitud (usuario autenticado).
- `GET /api/v1/invoice-cancellation-requests` — Listar con filtros (`branchId`, `status`, `invoiceId`, `requestedBy`, `startDate`, `endDate`, `offset`, `limit`).
- `GET /api/v1/invoice-cancellation-requests/pending/count` — Conteo de pendientes (`branchId` opcional).
- `GET /api/v1/invoice-cancellation-requests/{request_id}` — Obtener por ID.
- `POST /api/v1/invoice-cancellation-requests/{request_id}/approve` — Aprobar y revertir factura/stock/movimientos (admin).
- `POST /api/v1/invoice-cancellation-requests/{request_id}/reject` — Rechazar con `reviewNotes` (admin).
- `POST /api/v1/invoice-cancellation-requests/{request_id}/cancel` — Cancelar solicitud pendiente (solicitante o admin).

### 6.2. `/api/v1/receipt-cancellation-requests`
- `POST /api/v1/receipt-cancellation-requests` — Crear solicitud (usuario autenticado).
- `GET /api/v1/receipt-cancellation-requests` — Listar con filtros (`branchId`, `status`, `receiptId`, `requestedBy`, `startDate`, `endDate`, `offset`, `limit`).
- `GET /api/v1/receipt-cancellation-requests/pending/count` — Conteo de pendientes (`branchId` opcional).
- `GET /api/v1/receipt-cancellation-requests/{request_id}` — Obtener por ID.
- `POST /api/v1/receipt-cancellation-requests/{request_id}/approve` — Aprobar y revertir recibo/saldos (admin).
- `POST /api/v1/receipt-cancellation-requests/{request_id}/reject` — Rechazar con `reviewNotes` (admin).
- `POST /api/v1/receipt-cancellation-requests/{request_id}/cancel` — Cancelar solicitud pendiente (solicitante o admin).

---

## 7. Códigos de Error Nuevos (Backend + `defaultErrorMessages` en Dart)

| Código | Motivo |
| :--- | :--- |
| `INVOICE_CANCELLATIONS_DISABLED` | Las solicitudes de anulación de facturas están desactivadas en `AppSettings`. |
| `RECEIPT_CANCELLATIONS_DISABLED` | Las solicitudes de anulación de recibos están desactivadas en `AppSettings`. |
| `INVOICE_HAS_ACTIVE_RECEIPTS` | La factura tiene recibos de abono activos; anula los recibos antes de anular la factura. |
| `CANCELLATION_REQUEST_ALREADY_PENDING` | Ya existe una solicitud de anulación pendiente para este documento. |
| `CANCELLATION_REQUEST_NOT_PENDING` | La solicitud de anulación ya fue resuelta o cancelada. |
| `CANCELLATION_REVIEW_FORBIDDEN` | Solo un administrador puede aprobar o rechazar solicitudes de anulación. |
| `CANCELLATION_CANCEL_FORBIDDEN` | Solo quien creó la solicitud o un administrador puede cancelarla. |

---

## 8. Checklist de Ejecución — Fase 5

### 8.1. Package Python (`packages/python/appointment_business`)
- [ ] Scaffolding con `./scripts/onion_new_entity.ps1 -Name invoice_cancellation_request` y `-Name receipt_cancellation_request` + `onion_postprocess.py`.
- [ ] Extender `AppSetting` (`useInvoiceCancellations`, `useReceiptCancellations`), `Invoice` y `Receipt` (`cancellationRequestId`).
- [ ] Implementar modelos, filter params, colecciones (con índices en `provision_tenant.py`) y repositorios con correlativos `ANF-` y `ANR-`.
- [ ] Implementar `CancellationRequestPolicy` en `core/policies/cancellations/cancellation_request_policy.py`.
- [ ] Implementar pipelines transaccionales `approve_invoice_cancellation` (reutilizando `QuantityAttempt` + micro `ProductMovement` `type="in"`, `subType="invoice_cancellation"`) y `approve_receipt_cancellation`, más `reject` y `cancel`.
- [ ] Conectar notificaciones opcionales en `AppNotifier` post-commit.
- [ ] Tests de dominio (`uv run pytest -q`, `ruff`, `ty`): policies, aprobación atómica, reversión de stock + `ProductMovement`, reversión de saldos de facturas y rechazo/cancelación.

### 8.2. Backend (`backend/`)
- [ ] Completar routers y controllers de `invoice_cancellation_requests` y `receipt_cancellation_requests` y registrarlos en `app/api/v1/router.py` bajo `require_tenant` + `require_branch`.
- [ ] Regenerar `backend/openapi.json` (`uv run python scripts/export_openapi.py`).
- [ ] Tests HTTP de endpoints, permisos (`staff` vs `admin`), códigos de error y OpenAPI (`uv run pytest -q`).

### 8.3. Package Dart (`packages/dart/appointment_business`)
- [ ] Scaffolding con `onion dart invoice_cancellation_request/receipt_cancellation_request --reactive`, `onion dart-cubit ... --output-dir lib/src/domain_blocs --reactive`, `onion barrel`.
- [ ] Extender `AppSetting`, `Invoice` y `Receipt` en Dart.
- [ ] Implementar modelos, `QueryParams`, métodos custom (`approve`, `reject`, `cancel`, `pendingCount`), `CancellationRequestPolicy` espejo y agregar los 7 códigos nuevos en `error_messages.dart`.
- [ ] Ejecutar `dart analyze` y `dart test` (modelos, policy, cubits/reactive repos y contrato contra `backend/openapi.json`).
