# AGENTS.md — CometaBox

Guía operativa para agentes de IA y desarrolladores. **CometaBox** (nombre
histórico del repositorio: `appointment_project`) es un proyecto derivado de
**kardex**, deliberadamente más simple y enfocado en menos procesos. Define la
estructura del monorepo, las convenciones acordadas y el rol de **OKF** y
**ONION CLI**.

> Los identificadores técnicos existentes (`appointment_business`,
> `appointment_client`, bases `appointment_*`) se mantienen hasta que se decida
> un rename global. **CometaBox** es el nombre de producto/proyecto.

---

## 1. Propósito

Sistema de control de citas y clientes de **CometaBox**:

- Backend FastAPI + MongoDB.
- Paquete Python de negocio reutilizable.
- Paquete Dart de negocio (Pure Dart) para la futura app Flutter.
- Documentación y estándar de ingeniería en el bundle OKF.

La regla de oro es simple:

> **El backend es delgado. La lógica de negocio vive en los packages.**

---

## 2. Estructura del monorepo

```text
appointment_project/
├── AGENTS.md                                  # Este documento
├── README.md                                  # Guía operativa del proyecto
├── PLAN_DE_IMPLEMENTACION.md                  # Plan histórico por etapas
│
├── backend/                                   # FastAPI: composition root + HTTP
│   ├── app/
│   │   ├── main.py
│   │   ├── app_lifespan.py
│   │   ├── register_exception_handlers.py
│   │   ├── api/v1/                            # Routers + Controllers
│   │   ├── middleware/depends/                # JWT, admin, API Key
│   │   ├── responses/v1/                      # ListResponse
│   │   └── core/                              # Solo wiring:
│   │       ├── auth_factory.py
│   │       └── services_initializer.py
│   ├── test/                                  # Tests de API/auth/OpenAPI
│   ├── scripts/                               # export_openapi, onion_*
│   ├── openapi.json                           # Contrato congelado
│   ├── pyproject.toml
│   └── Dockerfile
│
├── packages/
│   ├── python/
│   │   └── appointment_business/              # Paquete Python externo
│   │       ├── pyproject.toml
│   │       ├── src/appointment_business/
│   │       │   ├── repos/v1/
│   │       │   ├── services/
│   │       │   ├── core/
│   │       │   │   ├── policies/
│   │       │   │   ├── tenant/                 # ContextVar + provision_tenant
│   │       │   │   ├── appointment_requests/
│   │       │   │   ├── app_notifier/
│   │       │   │   └── exceptions/
│   │       │   └── tools/
│   │       └── tests/                         # Tests de dominio Python
│   │
│   ├── dart/
│   │   └── appointment_business/              # Paquete Dart (Pure Dart)
│   │       ├── lib/src/
│   │       │   ├── core/
│   │       │   │   ├── errors/                 # ApiError + ErrorMessageMixin
│   │       │   │   └── policies/
│   │       │   ├── data/
│   │       │   ├── domain/
│   │       │   ├── domain_blocs/
│   │       │   ├── services/
│   │       │   └── tools/
│   │       └── test/                          # Tests de dominio Dart
│   │
│   └── go/
│       └── appointment_business/              # Equivalente Go (experimental)
│           ├── core/                          # apperrors, tenant, policies
│           ├── models/
│           ├── repos/v1/                      # appointments + clients
│           ├── services/mongo/                # colecciones + índices
│           ├── tools/                         # time, uuid, search, rrule
│           └── cmd/demo/                      # smoke test CRUD
│
└── okf-style-imp/                             # Bundle OKF + onion-auth
```

### Regla de dependencia

```text
backend/app  →  backend/packages/appointment_business  →  backend/packages/onion-auth
```

El paquete Python **nunca** importa de `backend/`.

`packages/go/appointment_business` es un port **experimental** (solo Appointment
y Client) para aprender Go y preparar un futuro target `go` de ONION CLI. No
está conectado al backend, al contrato OpenAPI ni al paquete Dart.

---

## 3. Regla #1 — ONION CLI para todo el scaffolding

**No se crean a mano** routers, controllers, repositorios, datasources, modelos,
colecciones, cubits, servicios ni barrels. Todo scaffold se genera con
`onion` CLI (v0.8.0 o superior).

### Verificación

```bash
onion --help
```

Si el comando falla, instalar ONION CLI antes de continuar.

### Backend / package Python

El wrapper del proyecto encapsula el flujo correcto:

```powershell
cd backend
./scripts/onion_new_entity.ps1 -Name payment
./scripts/onion_new_entity.ps1 -Name payment_method -Version 2
./scripts/onion_new_entity.ps1 -Name payment -NoRouter   # solo repo + collection
```

Internamente ejecuta:

```bash
onion repo-mongo <entity> --version <n> \
  --output-dir packages/appointment_business/src/appointment_business

onion router <entity> --version <n> --output-dir app
```

Y después:

```bash
uv run python scripts/onion_postprocess.py
```

`onion_postprocess.py` adapta los imports planos que genera el CLI
(`from repos...`, `from services...`) al namespace `appointment_business.*`.
Es idempotente.

> El CLI no conoce el layout de paquete externo; el post-proceso es el único
> ajuste permitido. No reescribas el scaffold a mano.

### Dart

```bash
cd packages/dart/appointment_business

onion dart <entity> --reactive
onion dart-cubit <entity> --output-dir lib/src/domain_blocs --reactive
onion dart-service http --output-dir lib/src/services
onion dart-res --output-dir lib/src/domain/responses
onion barrel lib/src/domain_blocs --filename domain_blocs.dart
```

El paquete Dart es **Pure Dart**: solo `bloc`, `equatable` y `http`. Nunca
`flutter` ni `flutter_bloc`.

---

## 4. Regla #2 — Policy Objects

Toda decisión de negocio pura, repetida o compuesta vive en una clase
**Policy** inmutable:

- Backend/package Python: `backend/packages/appointment_business/src/appointment_business/core/policies/<dominio>/<nombre>_policy.py`
- Dart: `packages/dart/appointment_business/lib/src/core/policies/<dominio>/<nombre>_policy.dart`

Reglas:

- Sin I/O.
- Sin FastAPI, MongoDB, Flutter ni widgets.
- Sin mutar estado.
- Retornos tipados:
  - `bool` para binario.
  - `Enum` para estados excluyentes.
  - `T | None` / `T?` para “existe o no”.
  - Objeto compuesto inmutable para múltiples resultados.
  - `PolicyDecision` para validaciones con `code` y `reason`.
- Las policies se componen entre sí.
- El Repository/PipelineStep (Python) o Cubit (Dart) carga los datos y delega
  la decisión a la policy.

Prohibido dispersar bloques de `if` de negocio en routers, controllers,
repositorios, screens o cubits.

---

## 5. Arquitectura Onion

### Backend

```text
Router → Controller → Repository → DataSource → Collection → MongoService
```

- `Router`: HTTP, schemas, status codes.
- `Controller`: orquestación, 404, DTOs.
- `Repository`: reglas de negocio y coordinación.
- `DataSource`: conversión entre modelos y dicts.
- `Collection`: queries MongoDB, soft delete, timestamps.
- `MongoService`: cliente singleton.

### Dart

```text
Read/Write Cubit → ReactiveRepository → DataSource (HttpService) → API
```

- `Read*Cubit`: carga y refresco.
- `Write*Cubit`: mutaciones y reset a `Initial`.
- `ReactiveRepository`: eventos `RepoItemCreated/Updated/Deleted` después del
  éxito del servidor.
- `DataSource`: URI, headers y llamada HTTP; sin lógica de negocio.

---

## 6. Persistencia

Obligatorio en todas las entidades:

- **camelCase** en los modelos.
- **Timestamps Unix en milisegundos** (`int`): `createdAt`, `updatedAt`.
- **Soft delete**: `isDeleted: bool = False`; nunca borrado físico.
- **Búsqueda**: `searchPrefixes: list[str]` + índice `$text`.
- **Listados**: `ListResponse { count, data }` (no `items`).
- **Modelos**: cuatro clases por entidad: `Base`, `Create`, `Update`, `InDb`.
- **Índices**: únicos para IDs/campos únicos; compuestos para agenda;
  parciales para campos opcionales.
- **Claves compuestas**: las colecciones de relación pura no generan `id` UUID;
  usan una clave compuesta única. Ejemplo: `ProductAccounts` se identifica con
  `(productId, branchId)` y conserva `createdAt`, `updatedAt` e `isDeleted`.

No aplicar `gt=0` a fechas de dominio: los timestamps pueden ser negativos
(fechas anteriores a 1970).

---

## 7. Tests: ubicación y responsabilidades

Esta es una regla del proyecto:

> **Los tests de dominio viven en los packages. En backend solo quedan los tests
> de API, auth, middleware y OpenAPI.**

### 7.1 Package Python

Ubicación:

```text
backend/packages/appointment_business/tests/
```

Cubre:

- Models, tools, search, timestamps.
- Policies.
- Repositories (con datasources fake).
- Pipeline de aprobación.
- Telegram fail-safe.
- Reglas de RRULE/overlap.

Comando:

```bash
cd backend/packages/appointment_business
uv sync
uv run pytest -q
uv run ruff check tests src
uv run ty check src
```

`ty` se aplica al código de producción (`src`). Los fakes de los tests no se
type-checkean; se validan con pytest y ruff.

Prohibido en estos tests:

- Importar `api`, `middleware`, `core.auth_factory`,
  `core.services_initializer` o `responses` del backend.
- Levantar FastAPI o MongoDB real.

### 7.2 Backend

Ubicación:

```text
backend/test/
```

Solo cubre lo que no puede vivir en el package:

- Routers y controllers HTTP.
- `middleware.depends` y `core.auth_factory`.
- `/openapi.json`.
- `responses.v1.ListResponse`.

Comando:

```bash
cd backend
uv run pytest -q
```

Además, antes de cerrar cualquier cambio en `backend/` (incluyendo `backend/packages/appointment_business/`), es obligatorio verificar la importación real del entrypoint FastAPI (igual que `fastapi run` en producción):

```powershell
cd backend/app
uv run python -c "import main; print(main.app.title)"
```

El backend sí puede importar `appointment_business`.

### 7.3 Package Dart

Ubicación:

```text
packages/dart/appointment_business/test/
```

Cubre:

- Serialización de modelos.
- Query params.
- Policies espejo.
- ReactiveRepository y cubits.
- Repositories con datasources fake.
- Contrato OpenAPI.

Comando:

```bash
cd packages/dart/appointment_business
dart analyze
dart test
```

### Regla de oro de tests

```text
package tests  → solo package
backend tests  → package + capa HTTP
```

Nunca al revés: un test del package Python no debe importar `backend/`.

---

## 8. Auth, API Keys, Telegram y transacciones

- Auth con `onion-auth`: JWT HS256, Argon2, `CounterManager`.
- `POST /api/v1/auths/login`, `/refresh-token`, `/check-user`.
- API Keys con `keyHash` SHA-256 y scopes.
- El endpoint público de solicitudes acepta API Key con scope
  `requests:create` o JWT.
- Usuarios: solo admin.
- Clientes/citas/solicitudes internas: usuario autenticado.
- Aprobar/rechazar solicitud: admin.

### Multi-tenant y activación de Servin

- **Persistencia:** una base de datos MongoDB por tenant. El header
  `X-Servin` (alias `X-Tenant-Nickname`) identifica el tenant y su valor **es**
  el nombre de la DB. No hay base de control ni colección de tenants.
- **Contexto:** `appointment_business.core.tenant` expone `appointmentCtx`,
  `set_tenant`/`reset_tenant`, `current_tenant()` y `current_database()`.
- **HTTP:** `require_tenant` en `middleware/depends/multi_tenant.py` valida
  `^[a-z0-9][a-z0-9_-]{1,62}$`, rechaza `admin|local|config`, setea el
  contexto y lo resetea. Se aplica al router `/api/v1`, no a `/docs` ni
  `/openapi.json`. Sin header: `400 TENANT_REQUIRED`; slug inválido:
  `400 TENANT_INVALID`.
- **Sucursal:** `require_branch` exige `X-Branch`. `BranchResolver`
  (`core/branches/branch_resolver.py`) se inyecta en los repositorios de
  escritura: si el body trae `branchId` debe existir y coincidir con el header
  (`BRANCH_MISMATCH` / `BRANCH_NOT_FOUND`); si se omite se usa el header. En
  listados/reportes un `branchId` de query solo se valida por existencia.
  Los updates y deletes por ID son branch-scoped para todos, incluido admin:
  `assert_document_branch` exige que la sucursal del documento coincida con el
  contexto (`BRANCH_MISMATCH`) y que exista (`BRANCH_NOT_FOUND`); sin contexto
  responde `BRANCH_REQUIRED`. Un documento legacy sin `branchId` se trata como
  `ORIGIN_BRANCH`.
- **JWT:** el login emite el claim `tenant`; `get_current_user` exige que
  coincida con el tenant actual (`401 TENANT_MISMATCH`). Los routers de
  `auths` y `api-keys` también exigen `X-Servin`.
- **Activación:** el Service Manager externo llama:
  - `POST /api/v1/core-settings` con `Authorization: <id_token>` + `X-Servin`
    y body `{nickname, token}` (upsert, 200).
  - `PATCH /api/v1/core-settings/{nickname}` con el mismo header y body
    `{token}`.
  - `id_token`: JWT EdDSA `{sub, origin:"Service Manager", exp}`.
  - `content_token`: JWT EdDSA de configuración, **sin `exp`**.
  - Ambos se verifican con `SERVICE_PUBLIC_KEY_PATH`
    (o `app/config/service_public_key.pem`) vía
    `TokenManager.super_token_verify`.
- **Provisioning:** en `BackgroundTasks` (responde 200 inmediato tras
  persistir `CoreSettings`, igual que `serum_app_back`, para evitar HTTP 499);
  idempotente: contexto, índices del tenant, admin inicial (`ownerName` /
  `DEFAULT_ADMIN_PASSWORD`, default `12345`), `AppSettings` singleton con
  defaults (Telegram, módulos, monedas, impuestos y etiquetas de precio) y
  `CoreSettings.provisionedAt`.
- **Estado:** `GET /api/v1/auths/servin-status` devuelve `nickname`,
  `isActive`, `isMultiBranch`, `isUsingExpirationDate`. `isActive=false` se
  acepta y es solo informativo.
- **Telegram:** `AppNotifier` lee `AppSettings.generalChatId` del tenant;
  `TELEGRAM_GENERAL_CHAT_ID` es solo fallback de desarrollo.
- **AppSettings:** `GET /api/v1/app-settings` (JWT) y `PATCH` (admin) operan
  sobre el singleton del tenant. La lectura crea los defaults si faltan; el
  `PATCH` es parcial y aplanado (`priceLabels.priceN`) para no borrar etiquetas
  hermanas. El provisioning solo siembra defaults en la inserción, nunca
  sobrescribe una configuración existente.
- **Códigos:** `TENANT_REQUIRED`, `TENANT_INVALID`, `TENANT_MISMATCH`,
  `ACTIVATION_ID_TOKEN_INVALID`, `ACTIVATION_CONTENT_TOKEN_INVALID`,
  `ACTIVATION_TENANT_MISMATCH`, `CORE_SETTING_NOT_FOUND`,
  `CORE_SETTING_PROVISION_FAILED`.

### Errores y mensajes

- El backend emite errores de dominio como:
  ```json
  { "detail": "CODE: reason", "code": "CODE", "reason": "reason" }
  ```
- El cliente **no mapea por HTTP status** ni por el texto libre de `reason`.
- La clave es `code` (`APPOINTMENT_OVERLAP`, `REQUEST_NOT_PENDING`, ...).
- En Dart, `ApiError` normaliza el error y `ErrorMessageMixin` resuelve:
  ```text
  defaultErrorMessages[code] → reason → detail → mensaje genérico
  ```
- Los estados `Read*Error` / `Write*Error` usan el mixin con `ApiError`.
- Los cubits hacen `emit(XError(ApiError.fromException(error)))`; nunca
  `error.toString()`.
- Si se agrega un `code` nuevo en backend, se agrega su entrada en
  `defaultErrorMessages`.
- Patrones OKF:
  - `okf-style-imp/backend/python_fastapi/patterns/error_contract.md`
  - `okf-style-imp/frontend/flutter_dart/patterns/error_message_mapping.md`

### Productos (Fase 2)

- `ProductsCollection` es por tenant, con soft delete, `searchPrefixes` e índice
  `$text` (`TextSearchIndex`). `Product` es global del tenant y **no** persiste
  `account` en MongoDB.
- `ProductAccountsCollection` es por tenant y por sucursal. Su clave natural es
  `(productId, branchId)`, sin `id` UUID; conserva `quantity`, `cost`,
  `price1..3`, timestamps Unix ms y soft delete. Índices: único
  `(productId, branchId)` y compuesto `(branchId, productId)`.
- `ProductInDb.account` sigue existiendo en la respuesta HTTP con el mismo
  shape, resuelto con el `X-Branch` de la petición. Las listas hacen una consulta
  de productos + una consulta de cuentas para la sucursal activa.
- Crear un producto genera una cuenta por cada sucursal no eliminada con un
  solo `insert_many`; la sucursal activa recibe los valores del body y las demás
  quedan en cero. `service`/`nonInventory` fuerzan `quantity = 0`.
- `PATCH /products/{id}` actualiza campos globales y, si trae `account`, solo la
  cuenta de la sucursal activa. Convertir a `service`/`nonInventory` pone
  `quantity = 0` en todas las cuentas.
- `ProductPolicy` centraliza `PRODUCTS_MODULE_DISABLED`,
  `PRODUCT_NOT_INVENTORY` e `INSUFFICIENT_STOCK`. El ajuste manual
  `PATCH /products/{id}/stock` (admin) es atómico con `$inc` y piso cero; nunca
  deja stock negativo. `allowNegativeStock` se ignora para stock.
- La facturación puede dejar `quantity` negativa por sobregiro; es un estado
  legible. La creación de producto sigue rechazando cantidad inicial negativa.
- Casos de uso transaccionales en `core/products/` (`create_product`,
  `update_product`, `adjust_stock`) con `session_factory`; los controllers no
  abren transacciones. Requiere replica set como facturación/devoluciones.
- Al crear una sucursal se hace backfill de cuentas en cero. No es
  transaccional: si falla, la sucursal permanece y se registra el error; el
  reintento es idempotente vía `backfill_branch_accounts(branch_id)`, que
  devuelve el número real de cuentas insertadas. Las escrituras usan upsert
  perezoso como fallback.
- Migración: `backend/scripts/migrate_product_accounts.py`. Crea y verifica el
  índice único, copia el `account` legacy a `ORIGIN_BRANCH`, crea cuentas en cero
  para las demás sucursales y hace `$unset account`. Conserva `quantity`
  negativa, normaliza costos/precios inválidos y reporta productos, cuentas y
  campos normalizados. `--all-tenants` exige `--yes`.
- `X-Branch` es obligatorio. Un `branchId` de body debe existir y coincidir con
  el header (`BRANCH_MISMATCH` / `BRANCH_NOT_FOUND`); si se omite se usa el
  header. En listados/reportes un `branchId` de query solo valida existencia.
- Endpoint admin de lectura: `GET /api/v1/product-accounts/product/{productId}`.
- `GET/POST /products`, `GET /products/search/{text}`, `POST /products/by-ids`,
  `PATCH/DELETE /products/{id}`; escritura solo admin.
- Riesgos aceptados: no se valida producto inexistente/tipo en facturación ni
  devoluciones; las cuentas sobreviven al soft delete; las llamadas internas sin
  contexto usan `ORIGIN_BRANCH` como fallback.

### Facturación (Fase 2)

- `Invoice` separa `status` (`draft`/`completed`/`cancelled`) de
  `financialStatus` (`pending`/`paid`/`partiallyPaid`).
- `SaleItem`, `PaymentDetail`, `MixedPaymentPart`, `ClientInfo` y `UserInfo`
  viven en `repos/v1/common/models/`; los importes están en centavos.
- `InvoiceTotalsPolicy` recalcula líneas y totales; el cliente no fija los
  totales finales. `InvoicePolicy` controla transiciones y pagos;
  `MixedPaymentPolicy` valida tramos; `InvoicePaymentPolicy` valida referencia
  bancaria, moneda y vuelto.
- `complete_invoice` y `cancel_invoice` son transaccionales (stock, todos los
  recibos asociados, salida de caja por la porción en efectivo y vínculo con la
  cita). `create_invoice` persiste primero un borrador y, si se pide
  `completed`, ejecuta el pipeline de completado.
- Solo `paymentType: "credit"` acepta abonos; `cash`, `card`, `transfer`,
  `check`, `other` y `mixed` quedan liquidados al completar
  (`INVOICE_NOT_ON_CREDIT`).
- `docNumber` se genera con `CounterManager` (`FAC-` y `REC-`); los recibos
  mixtos también generan `REC-`.
- Stock: solo `item`; se descuenta al completar y se restaura al cancelar. Si el
  módulo está apagado se deniega. La facturación puede dejar `quantity`
  negativa por sobregiro; no valida stock ni la existencia/tipo del producto.
- `Appointment.invoiceId` vincula la cita con su factura.
- Endpoints: `GET/POST /invoices`, `/doc/{docNumber}`, `/client/{clientId}`,
  `/pending/{clientId}`, `GET/PATCH /invoices/{id}`, `/complete` y `/cancel`.
- Reportes: `GET /invoices/totals`, `/totals/by-payment-type`,
  `/product-sales`, `/by-product/{productId}` y
  `/by-product/{productId}/totals`.

### Recibos (Fase 2)

- `Receipt` registra cobros/abonos aplicados a **una sola** factura completada
  con `paymentType: "credit"`; `appliedInvoices` conserva `invoiceId`,
  `docNumber` y `amountApplied` (centavos).
- `ReceiptPaymentPolicy` valida método, referencia bancaria, moneda/tasa y que
  el recibo aplique a exactamente una factura con
  `amountApplied == total`.
- Los recibos `mixed` los genera el pipeline de facturación y solo se cancelan
  junto con su factura origen
  (`RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY`).
- Al cancelar un recibo (directo, por factura o por solicitud aprobada) se
  revierte su saldo y, si `paymentMethod` es `cash`, se registra un
  `CashMovement` de salida. Tarjeta, transferencia y cheque no generan caja.
- `docNumber` usa `CounterManager` (`REC-`).
- Endpoints: `GET/POST /receipts`, `/invoice/{invoiceId}`, `/doc/{docNumber}`,
  `/receipts/{id}`, `GET /receipts/totals`, `/totals/by-payment-method` y
  `POST /receipts/{id}/cancel` (admin).

### Devoluciones (Fase 2)

- `Devolution` opera sobre una factura completada con
  `status` (`pending`/`completed`/`cancelled`).
- `DevolutionPolicy` valida la factura origen, que haya ítems y que las
  cantidades no superen lo vendido menos lo ya devuelto; además decide
  `can_complete`, `can_cancel` y qué ítems `item` reingresan stock.
- `complete_devolution` reingresa stock y `cancel_devolution` lo revierte si la
  devolución estaba completada; ambos flujos son transaccionales.
- `docNumber` usa `CounterManager` (`DEV-`).
- Endpoints: `GET/POST /devolutions`, `/invoice/{invoiceId}`,
  `/doc/{docNumber}`, `GET/PATCH /devolutions/{id}`, `/complete` y `/cancel`
  (admin). El `PATCH` solo acepta `returnedItems` y `description`.

### Movimientos de caja (Fase 3)

- `CashMovement` registra entradas (`type: "in"`) y salidas (`type: "out"`) de
  efectivo; `amount` va en centavos (`int > 0`) y `reason` es obligatorio.
- `CashMovementPolicy` valida `BILLING_MODULE_DISABLED` (módulo apagado),
  `CASH_MOVEMENT_INVALID_AMOUNT` y `CASH_MOVEMENT_EMPTY_REASON`; además decide
  `can_modify_or_delete` con `CASH_MOVEMENT_AUTH_REQUIRED` /
  `CASH_MOVEMENT_FORBIDDEN`.
- Solo el creador o un `admin` puede `PATCH` (solo `reason`) o `DELETE` (soft
  delete). `amount` y `type` son inmutables: un error se anula y se registra de
  nuevo.
- `docNumber` usa `CounterManager` (`MOV-`); el repositorio inyecta `createdBy`
  desde el usuario autenticado y genera `searchPrefixes`.
- `CashMovementsCollection` es por tenant y su `create_indexes()` se ejecuta en
  el provisioning (`MongoService.create_tenant_indexes`, invocado por
  `provision_tenant`).
- Filtros de listado/totales: `type`, `createdBy`, `startDate`, `endDate`;
  `CashMovementTotals` devuelve `totalIn`, `totalOut`, `netBalance`, `countIn`,
  `countOut` y `count`.
- Endpoints: `GET/POST /cash-movements`, `/totals`, `/doc/{docNumber}`,
  `GET/PATCH/DELETE /cash-movements/{id}`.

### Cuentas bancarias (Fase 1)

- Módulo opcional del tenant: `AppSettings.useBankAccounts` (default `False`).
  No depende de sucursal; el router de `/bank-accounts` no usa `require_branch`.
- `BankAccountsCollection` es por tenant, con soft delete (`isDeleted=True` +
  `isActive=False`), timestamps Unix ms, `searchPrefixes` e índice `$text`
  `TextSearchIndex`. Los listados excluyen borrados y aceptan `onlyActive`.
- Solo `admin` crea, edita y elimina; cualquier usuario autenticado consulta.
- `BankAccountPolicy` decide `requires_bank_account` (solo `card`/`transfer` con
  el flag activo), valida pagos, tramos mixtos y campos obligatorios. Códigos:
  `BANK_ACCOUNT_REQUIRED`, `BANK_ACCOUNT_NOT_FOUND`, `BANK_ACCOUNT_INACTIVE`,
  `BANK_ACCOUNT_INVALID`.
- Catálogo estático de bancos de Centroamérica + `OTHER` en
  `core/constants/central_america_banks.py` y su espejo Dart.
- `BankAccountSnapshot` y `resolve_snapshot` existen desde Fase 1, pero la
  integración en facturas, recibos y `MixedPaymentPart` es Fase 2.
- Endpoints: `GET /api/v1/bank-accounts` (`onlyActive`, `limit`, `offset`),
  `GET /{id}`, `POST`, `PATCH /{id}` y `DELETE /{id}` (soft delete).

### Cuentas bancarias (Fase 2)

- `Invoice`, `Receipt` y cada `MixedPaymentPart` aceptan `bankAccountId`
  opcional. La factura y el recibo además persisten `bankAccountSnapshot`
  generado por el servidor.
- El cliente envía **solo** `bankAccountId`. El servidor lo valida contra
  `BankAccounts`, exige que la cuenta exista y esté activa y construye el
  snapshot con `resolve_snapshot`. Cualquier `bankAccountSnapshot` enviado por
  el cliente se descarta en el repositorio y en el pipeline.
- Con `useBankAccounts=True`, `paymentType`/`paymentMethod` `card` y `transfer`
  exigen cuenta. En pagos mixtos, cada tramo `card`/`transfer` lleva su propia
  cuenta y snapshot.
- Con `useBankAccounts=False` no se exige cuenta y se limpian `bankAccountId` y
  el snapshot. Los métodos `cash`, `credit`, `check`, `other` y los tramos
  `cash` también limpian ambos campos.
- `ResolveInvoiceBankAccountsStep` corre después de cargar `AppSettings` y antes
  de validar el pago; `ValidateInvoicePaymentStep` revalida con
  `BankAccountPolicy` como defensa adicional. `FinalizeInvoiceStep` persiste la
  cuenta y el snapshot, y `CreateMixedReceiptsStep` los propaga a cada recibo
  mixto sin volver a consultar la cuenta.
- Los recibos directos de abono (`POST /receipts`) resuelven la cuenta en
  `ReceiptsRepository` antes de persistir. Los recibos mixtos usan el snapshot
  explícito que entrega el pipeline.
- El snapshot es inmutable: renombrar o desactivar la cuenta después no altera
  facturas ni recibos históricos. Los documentos anteriores a Fase 2 siguen
  siendo válidos porque todos los campos nuevos son opcionales.

### Transacciones

La transacción se usa en tres flujos multi-documento:

1. **Aprobación de una solicitud:** `Client` (crear o reutilizar),
   `Appointment` y `AppointmentRequest` (estado `approved` + referencias).
2. **Facturación:** al completar/cancelar una `Invoice` se actualizan stock,
   todos los recibos asociados (con salida de caja por la porción en efectivo al
   anular) y `Appointment.invoiceId`.
3. **Devoluciones:** al completar/cancelar una `Devolution` se reingresa o
   revierte el stock de los ítems `item`.

Reglas:

- La transacción vive en el orquestador, no en los steps.
- Los steps reciben `session` por contexto y no hacen commit/abort.
- Las notificaciones Telegram se envían **después del commit**.
- MongoDB debe ejecutarse con **replica set**.
- La transacción no sustituye un lock de concurrencia: para evitar doble
  reserva bajo concurrencia hace falta un lock por `assignedUserId` o una
  restricción única. Está documentado como pendiente.

---

## 9. Comandos del proyecto

### Backend

```bash
cd backend
uv sync
uv run pytest -q
uv run ruff check app test packages/appointment_business/src
uv run ty check app packages/appointment_business/src
uv run python scripts/export_openapi.py
uv run uvicorn app.main:app --reload
```

### Package Python

```bash
cd backend/packages/appointment_business
uv sync
uv run pytest -q
```

### Package Dart

```bash
cd packages/dart/appointment_business
dart pub get
dart analyze
dart test
```

### Docker

El contexto de build es la raíz del monorepo por las dependencias de ruta:

```bash
docker build -f backend/Dockerfile -t appointment-backend .
docker run --rm -p 80:80 --env-file backend/.env appointment-backend
```

---

## 10. Contrato OpenAPI

- `backend/openapi.json` es el contrato congelado.
- No se edita a mano.
- Se regenera con:

```bash
cd backend
uv run python scripts/export_openapi.py
```

- Si cambian rutas, schemas, query params o códigos de respuesta, hay que
  regenerarlo y ejecutar el test de contrato Dart.

---

## 11. Importancia de OKF

`okf-style-imp/` no es documentación decorativa: es la **fuente de verdad** de
patrones, estilo y decisiones.

Antes de planificar o codificar, el agente debe leer:

1. `okf-style-imp/AGENTS.md`
2. `okf-style-imp/INDEX.md`
3. `okf-style-imp/backend/python_fastapi/INDEX.md`
4. `okf-style-imp/backend/python_fastapi/style/INDEX.md`
5. `okf-style-imp/backend/python_fastapi/patterns/INDEX.md`
6. `okf-style-imp/frontend/flutter_dart/INDEX.md`
7. `okf-style-imp/frontend/flutter_dart/style/INDEX.md`
8. `okf-style-imp/frontend/flutter_dart/patterns/INDEX.md`

Patrones clave:

- `onion_flow.md`
- `policy_object.md`
- `pipeline_steps.md`
- `mongo_transactions.md`
- `soft_delete.md`
- `timestamps.md`
- `search_pattern.md`
- `list_response.md`
- `reactive_repository.md`
- `read_write_cubits.md`
- `query_params.md`
- `error_contract.md`
- `error_message_mapping.md`
- `multi_tenant_db_per_tenant.md`
- `servin_activation.md`

### Por qué importa

- Evita que cada agente invente una arquitectura distinta.
- Mantiene frontend y backend alineados.
- Hace que las decisiones sean explicables y testeables.
- Permite reutilizar el conocimiento en otros proyectos.
- Reduce el “código que funciona pero no sigue el estándar”.

---

## 12. Importancia de ONION CLI

ONION CLI es la herramienta oficial de scaffolding.

### Por qué importa

- Genera la estructura Onion completa de forma consistente.
- Mantiene barrels, routers y colecciones sincronizados.
- Evita errores humanos al copiar/pegar capas.
- Hace reproducible la creación de entidades.
- Permite que un agente genere código sin inventar rutas.

### Regla

```text
Si es scaffold → ONION CLI.
Si es lógica de negocio → código manual guiado por OKF.
```

El único ajuste permitido al output del CLI es el post-proceso de imports
(`onion_postprocess.py`), porque el proyecto usa un paquete externo con
namespace `appointment_business`.

---

## 13. Checklist para agentes

Antes de implementar:

- [ ] Leer `AGENTS.md` raíz + `okf-style-imp/AGENTS.md`.
- [ ] Leer los `INDEX.md` y patrones de la tecnología.
- [ ] Identificar si el cambio es scaffold o lógica de negocio.
- [ ] Confirmar en qué package/backend va cada archivo.

Al implementar:

- [ ] Usar ONION CLI para scaffold.
- [ ] No crear `repos/`, `services/`, `core/` ni `tools/` dentro de `backend/app`.
- [ ] Policies en `core/policies/`, sin I/O.
- [ ] Persistencia con camelCase, Unix ms, soft delete, `searchPrefixes`,
      `ListResponse {count, data}`.
- [ ] Tests de dominio en el package; tests de API en backend.
- [ ] No agregar Flutter al package Dart.
- [ ] Errores nuevos: `code` estable en backend + entrada en
      `defaultErrorMessages` del cliente.
- [ ] En HTTP `/api/v1`, exigir `X-Servin` y no permitir fallback silencioso
      a la DB por defecto.
- [ ] Colecciones con `_collection` resuelto por contexto y cache por tenant.

Antes de cerrar:

- [ ] `uv run pytest -q` en package Python.
- [ ] `uv run pytest -q` en backend.
- [ ] `uv run ruff check ...` y `uv run ty check ...`.
- [ ] `dart analyze` y `dart test`.
- [ ] Regenerar `backend/openapi.json` si cambió la API.
- [ ] Actualizar `README.md`/`AGENTS.md` si cambió la estructura.

---

## 14. Pendientes conocidos

- Integración real con MongoDB replica set (transacciones, `$text`, retry 112).
- Seed del primer usuario admin.
- Lock/restricción única para evitar doble reserva bajo concurrencia.
- Build Docker no ejecutado en esta máquina (Docker no instalado).
- Contrato Dart podría moverse a un fixture del package para desacoplarlo del
  path `backend/openapi.json`.
- Service Manager: falta agregar el nuevo `type` en `ServinType`,
  `telegramChatId` opcional en el schema remoto, timeout explícito y el flujo
  de desactivar/eliminar enviando `isActive=false`.
