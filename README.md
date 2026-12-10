# Appointment Project

Monorepo de gestión de citas: API FastAPI (Python), paquete de negocio Python
compartido y paquete de negocio Dart.

## Estructura

```text
.
├── backend/                                  # API FastAPI (rutas, controllers, wiring)
│   ├── app/                                  # api/, core/, middleware/, responses/
│   ├── test/
│   ├── scripts/                              # export_openapi.py, onion_*.py/ps1
│   ├── openapi.json                          # contrato OpenAPI (72 paths)
│   └── Dockerfile
├── packages/python/appointment_business/     # lógica de negocio Python (repos, services, core, tools)
│   └── src/appointment_business/
├── packages/dart/appointment_business/       # lógica de negocio Dart (models, repos, services, cubits)
└── okf-style-imp/                            # paquetes compartidos (onion-auth)
```

La app `backend/` consume la lógica de negocio mediante el paquete externo
`appointment_business`; no hay copia de `repos/`, `services/`, `core/` ni
`tools/` dentro de `backend/`.

## Backend (Python)

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.13+.

```bash
cd backend
uv sync
uv run pytest -q          # tests de API/auth/OpenAPI que viven en backend/test
uv run uvicorn app.main:app --reload
```

Calidad y contrato:

```bash
uv run ruff check app test ../packages/python/appointment_business/src
uv run ty check app ../packages/python/appointment_business/src
uv run python scripts/export_openapi.py   # regenera backend/openapi.json
```

`backend/openapi.json` es el contrato de la API: debe regenerarse y revisarse
cuando cambien rutas, schemas o códigos de respuesta.

## Paquete Python de negocio

Los tests de dominio (policies, repos, pipeline, tools, Telegram) viven dentro
del paquete, no en `backend/test`.

```bash
cd packages/python/appointment_business
uv sync
uv run pytest -q
uv run ruff check tests src
uv run ty check src
```

## Paquete Dart

```bash
cd packages/dart/appointment_business
dart pub get
dart analyze
dart test
```

## Resumen de tests

| Suite | Ubicación | Comando |
|---|---|---|
| Dominio Python | `packages/python/appointment_business/tests/` | `uv run pytest -q` desde el paquete |
| API FastAPI | `backend/test/` | `uv run pytest -q` desde `backend/` |
| Dominio Dart | `packages/dart/appointment_business/test/` | `dart test` desde el paquete |

## Errores y mensajes

- Backend: los errores de dominio responden `{detail, code, reason}`; `code` es la clave estable.
- Dart: `ApiError` + `ErrorMessageMixin` mapean `code → mensaje` con fallback a `reason`, `detail` y mensaje genérico.
- No se mapea por HTTP status ni se muestra `detail` crudo en la UI.
- Patrones OKF: `error_contract.md` (backend) y `error_message_mapping.md` (Flutter/Dart).

## Multi-tenant y activación de Servin

Cada tenant tiene su propia base de datos MongoDB. El header `X-Servin` (alias
`X-Tenant-Nickname`) identifica el tenant y su valor **es** el nombre de la DB;
no existe base de control. El contexto se propaga con `ContextVar` y se aplica
a todo `/api/v1` mediante `require_tenant` (sin afectar `/docs`,
`/openapi.json` ni `/redoc`).

Variables relevantes en `backend/.env`:

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=appointment_db
SERVICE_PUBLIC_KEY_PATH=app/config/service_public_key.pem
DEFAULT_ADMIN_PASSWORD=12345
TELEGRAM_BOT_TOKEN=
TELEGRAM_GENERAL_CHAT_ID=   # solo fallback de desarrollo
```

Copia la **llave pública** Ed25519 del Service Manager en
`backend/app/config/service_public_key.pem` (o ajusta `SERVICE_PUBLIC_KEY_PATH`).
La llave privada nunca se copia al Servin.

El Service Manager externo activa un Servin con:

```http
POST /api/v1/core-settings
Authorization: <id_token>    # JWT EdDSA {sub, origin:"Service Manager", exp}
X-Servin: <nickname>

{"nickname": "<nickname>", "token": "<content_token>"}
```

`PATCH /api/v1/core-settings/{nickname}` actualiza solo `{"token": ...}`. El
`content_token` es un JWT EdDSA de configuración **sin `exp`**. `POST` es
upsert y responde 200. El provisioning es síncrono e idempotente: índices del
tenant, admin inicial, `AppSettings` y `CoreSettings.provisionedAt`.

Provisionar manualmente un tenant (sin pasar por el Service Manager):

```bash
cd backend
uv run python -c "import asyncio; from appointment_business.core.tenant.provision_tenant import provision_tenant; asyncio.run(provision_tenant('mi-tenant', 'Owner', 'telegram-chat-id'))"
```

El estado se consulta en `GET /api/v1/auths/servin-status` con `X-Servin`.
`isActive=false` se acepta y es solo informativo.

Patrones OKF:
`backend/python_fastapi/patterns/multi_tenant_db_per_tenant.md` y
`backend/python_fastapi/patterns/servin_activation.md`.

## Configuración del tenant (`AppSettings`)

Cada tenant tiene un documento singleton `AppSettings` con la configuración
operativa: Telegram, módulos opcionales, monedas, impuestos y etiquetas de
precio. Se gestiona con:

- `GET /api/v1/app-settings` — usuario autenticado; devuelve la configuración
  vigente y crea los defaults si el tenant aún no tiene el documento.
- `PATCH /api/v1/app-settings` — solo admin; actualización parcial (incluye
  `priceLabels` anidado sin borrar las etiquetas hermanas).

Ambos endpoints requieren `X-Servin`. Los flags `enableProductsModule`,
`enableBillingModule`, `useMixedPayments`, la moneda secundaria/tasa y los
impuestos alimentan las policies de productos, facturación y devoluciones de la
Fase 2. Los defaults se siembran en el provisioning sin sobrescribir una
configuración ya existente.

## Catálogo de productos

El catálogo es opcional y se controla con `AppSettings.enableProductsModule`.
Los tres tipos son `item` (inventario), `nonInventory` (venta sin stock) y
`service` (servicio).

`Product` es global del tenant y ya **no** persiste `account` en MongoDB. El
stock, costo y precios viven en `ProductAccounts`, una colección por sucursal
con clave natural `(productId, branchId)` y sin `id` UUID. La respuesta HTTP
conserva `ProductInDb.account` con el mismo shape, resuelto para el `X-Branch`
de la petición. Los importes (`cost`, `price1..3`) y el stock se expresan en
centavos.

- `POST /api/v1/products` — admin. Crea el producto global y una cuenta por
  cada sucursal no eliminada con un solo `insert_many`. La sucursal activa
  recibe los valores del body; las demás quedan en cero. Para `service` y
  `nonInventory`, `quantity` siempre es cero.
- `GET /api/v1/products` — filtros `productType`, `onlyInventory`, `isActive`,
  `categoryName`, `limit`, `offset`.
- `GET /api/v1/products/search/{text_query}` — búsqueda `$text` + código.
- `POST /api/v1/products/by-ids` — lote de productos.
- `GET/PATCH/DELETE /api/v1/products/{id}` — detalle, edición y soft delete. El
  `PATCH` actualiza campos globales y, si trae `account`, solo la cuenta de la
  sucursal activa. Convertir el producto a `service`/`nonInventory` pone
  `quantity = 0` en todas las cuentas.
- `PATCH /api/v1/products/{id}/stock` — ajuste manual solo para `item`
  (admin). Es atómico y nunca deja stock negativo (`INSUFFICIENT_STOCK`).
- `GET /api/v1/product-accounts/product/{productId}` — admin; devuelve todas
  las cuentas por sucursal de un producto.

La facturación **sí** puede dejar `quantity` negativa por sobregiro; ese valor
es legible. El ajuste manual no permite negativos y `allowNegativeStock` se
ignora para stock (no relaja el `PATCH` de stock). La creación de producto sigue
rechazando una cantidad inicial negativa.

### Backfill y migración

- Al crear una sucursal se ejecuta un backfill de cuentas en cero para todos
  los productos no eliminados. No es transaccional: si falla, la sucursal se
  crea igual y el error se registra. El reintento es idempotente con
  `backfill_branch_accounts(branch_id)` y devuelve el número real de cuentas
  insertadas. Las escrituras usan un upsert perezoso como fallback.
- La migración desde el `account` embebido está en
  `backend/scripts/migrate_product_accounts.py`. Crea/verifica el índice único
  de `ProductAccounts`, copia el estado legacy a `ORIGIN_BRANCH`, crea cuentas
  en cero para las demás sucursales y hace `$unset account` en `Products`.
  Conserva `quantity` negativa y normaliza a cero costos/precios inválidos.
  Debe ejecutarse antes de desplegar la nueva versión.
  - `uv run python scripts/migrate_product_accounts.py --tenant <nickname>`
  - `uv run python scripts/migrate_product_accounts.py --all-tenants --yes`
  - `--dry-run` solo cuenta productos/cuentas/campos normalizados.
  - `--all-tenants` lista las bases y exige `--yes` para escribir.

### Validación de sucursal

`X-Branch` es obligatorio. Si el body incluye `branchId`, debe existir y
coincidir con el header; si no coincide responde `BRANCH_MISMATCH` y si no
existe `BRANCH_NOT_FOUND`. Si el body lo omite se usa `X-Branch`. En listados y
reportes, un `branchId` de query solo se valida por existencia, no por
coincidencia con el header.

Los updates y deletes por ID son **branch-scoped para todos, incluido admin**:
la sucursal del documento existente debe coincidir con `X-Branch`; si no,
responde `BRANCH_MISMATCH`, y sin contexto responde `BRANCH_REQUIRED`. Un
documento legacy sin `branchId` se trata como `ORIGIN_BRANCH`. El admin debe
cambiar su `X-Branch` para operar otra sucursal.

### Riesgos aceptados

- No se valida la existencia ni el tipo del producto en facturación y
  devoluciones; se confía en el frontend. Un `productId` inválido puede no
  descontar stock y no se rechaza.
- Las cuentas sobreviven al soft delete del producto.
- Las llamadas internas sin contexto de sucursal usan `ORIGIN_BRANCH` como
  fallback.

## Facturación

Las facturas tienen estado operativo `draft` / `completed` / `cancelled` y un
estado financiero independiente `pending` / `paid` / `partiallyPaid`. Los
importes se guardan en centavos y el servidor recalcula subtotales, descuentos,
IVA y total.

Solo las facturas con `paymentType: "credit"` aceptan abonos. Las de contado
(`cash`, `card`, `transfer`, `check`, `other`) y las `mixed` quedan liquidadas al
completar; intentar abonarlas responde `INVOICE_NOT_ON_CREDIT`.

- `POST /api/v1/invoices` — crea en `draft` o directamente `completed`.
- `GET /api/v1/invoices` — filtros `status`, `financialStatus`, `clientId`,
  `appointmentId`, `paymentType`, `startDate`, `endDate`, `byPaidAt`,
  `excludeCancelled`.
- `GET /api/v1/invoices/doc/{docNumber}`, `/client/{clientId}` y
  `/pending/{clientId}`.
- `GET/PATCH /api/v1/invoices/{id}` — el `PATCH` solo aplica a borradores.
- `POST /api/v1/invoices/{id}/complete` — descuenta stock de `item`, genera
  recibos si el pago es `mixed` y vincula la cita (`Appointment.invoiceId`).
- `POST /api/v1/invoices/{id}/cancel` — revierte stock, cancela los recibos
  asociados, registra la salida de caja por la porción en efectivo y desvincula
  la cita.

Los pagos combinados solo se permiten si `AppSettings.useMixedPayments` está
activo. Los pagos con tarjeta o transferencia exigen `bankReference`. El detalle
de efectivo valida moneda, tasa y vuelto contra `AppSettings`.

Reportes:

- `GET /api/v1/invoices/totals` — totales agregados.
- `GET /api/v1/invoices/totals/by-payment-type` — desglose por tipo de pago.
- `GET /api/v1/invoices/product-sales` — ventas por producto.
- `GET /api/v1/invoices/by-product/{productId}` — facturas que incluyen el
  producto.
- `GET /api/v1/invoices/by-product/{productId}/totals` — resumen del producto.

## Recibos

Registran cobros y abonos aplicados a una sola factura completada con
`paymentType: "credit"`. Los importes están en centavos y el servidor genera el
`docNumber` (`REC-`). Un recibo con más de una factura, o con un monto distinto
al total aplicado, se rechaza.

- `POST/GET /api/v1/receipts` — registro y listado filtrado (`clientId`,
  `paymentMethod`, `isMixedPayment`, `startDate`, `endDate`, `excludeCancelled`).
- `GET /api/v1/receipts/invoice/{invoiceId}` — recibos de una factura.
- `GET /api/v1/receipts/doc/{docNumber}` y `/receipts/{id}`.
- `GET /api/v1/receipts/totals` y `/totals/by-payment-method`.
- `POST /api/v1/receipts/{id}/cancel` — admin; revierte el saldo aplicado en las
  facturas y registra la salida de caja si el cobro fue en efectivo.

Los recibos de pago combinado (`isMixedPayment`) se generan al completar una
factura `mixed` y solo se cancelan junto con su factura origen.

Al cancelar una factura se cancelan todos sus recibos asociados y quedan fuera
de los reportes. Solo los recibos con `paymentMethod: "cash"` generan un
`CashMovement` de salida; tarjeta, transferencia y cheque no.

## Devoluciones

Devuelven ítems de una factura completada con un flujo `pending` / `completed` /
`cancelled`. Al completar se reingresa stock de los productos `item` y al
cancelar una devolución completada se revierte el reingreso.

- `POST/GET /api/v1/devolutions` — creación y listado filtrado (`clientId`,
  `originalInvoiceId`, `status`, `startDate`, `endDate`, `excludeCancelled`).
- `GET /api/v1/devolutions/invoice/{invoiceId}` — devoluciones de una factura.
- `GET /api/v1/devolutions/doc/{docNumber}` y `/devolutions/{id}`.
- `PATCH /api/v1/devolutions/{id}` — solo `returnedItems` y `description`.
- `POST /api/v1/devolutions/{id}/complete` — reingresa stock.
- `POST /api/v1/devolutions/{id}/cancel` — admin; revierte stock si ya estaba
  completada.

## Movimientos de caja

Registran entradas (`in`) y salidas (`out`) manuales de efectivo. Los importes
están en centavos, `reason` es obligatorio, el servidor genera el `docNumber`
(`MOV-`) e inyecta `createdBy` desde el usuario autenticado. El módulo requiere
`AppSettings.enableBillingModule`; si está apagado responde
`BILLING_MODULE_DISABLED`.

- `POST/GET /api/v1/cash-movements` — registro y listado filtrado (`type`,
  `createdBy`, `startDate`, `endDate`, `offset`, `limit`).
- `GET /api/v1/cash-movements/totals` — agregados (`totalIn`, `totalOut`,
  `netBalance`, conteos) con los mismos filtros.
- `GET /api/v1/cash-movements/doc/{docNumber}` y `/cash-movements/{id}`.
- `PATCH /api/v1/cash-movements/{id}` — solo `reason`; monto y tipo son
  inmutables. Permitido al creador o a un `admin`.
- `DELETE /api/v1/cash-movements/{id}` — soft delete; permitido al creador o a
  un `admin`.

## Cuentas bancarias

Módulo base del tenant controlado por `AppSettings.useBankAccounts` (apagado por
defecto). Una cuenta guarda `bankCode`, `bankName`, `countryCode`, `accountName`
(alias), `holderName` y `accountNumber` opcional. No pertenece a una sucursal:
no exige `X-Branch`.

- `GET /api/v1/bank-accounts` — autenticado; filtros `onlyActive`, `limit`,
  `offset`.
- `GET /api/v1/bank-accounts/{id}` — autenticado.
- `POST/PATCH/DELETE /api/v1/bank-accounts` — solo `admin`; el delete es soft
  delete y deja `isActive=false`.
- `BankAccountPolicy` decide cuándo un pago por `card`/`transfer` exige cuenta y
  valida los campos obligatorios. Códigos: `BANK_ACCOUNT_REQUIRED`,
  `BANK_ACCOUNT_NOT_FOUND`, `BANK_ACCOUNT_INACTIVE`, `BANK_ACCOUNT_INVALID`.
- El catálogo estático de bancos de Centroamérica (+ `OTHER`) vive en
  `core/constants/central_america_banks.py` y su espejo Dart; no usa MongoDB.
- Facturas, recibos y tramos de pago mixto aceptan `bankAccountId`. El cliente
  solo envía el id; el servidor valida la cuenta activa y persiste
  `bankAccountSnapshot` en facturas y recibos. Con `useBankAccounts=True`,
  `card` y `transfer` exigen cuenta; `cash`, `credit`, `check`, `other` y los
  tramos `cash` limpian ambos campos. Con el flag apagado se ignoran.
- El snapshot es inmutable: renombrar o desactivar la cuenta no altera el
  historial contable.

## Generar una entidad con ONION CLI

El wrapper genera repositorio, modelos, datasource y colección MongoDB dentro
de `packages/python/appointment_business/src/appointment_business`, y el router
dentro de `backend/app/api/v<Version>`. Después reescribe los imports planos de ONION
(`from repos...`, `from services...`, ...) al namespace
`appointment_business.*`.

```powershell
cd backend
./scripts/onion_new_entity.ps1 -Name payment
./scripts/onion_new_entity.ps1 -Name payment_method -Version 2
./scripts/onion_new_entity.ps1 -Name payment -NoRouter   # solo repositorio
```

El script es idempotente en su post-proceso; también puede ejecutarse solo:

```bash
cd backend
uv run python scripts/onion_postprocess.py
```

Tras generar, implementa los métodos del repositorio/controller, registra la
colección en `MongoService.create_indexes()` si define índices y revisa el
`app/api/v<Version>/router.py` (el CLI lo actualiza; si creas una versión nueva,
incluye su router en `app/main.py`).

## Docker

El contexto de build es la raíz del monorepo, porque el `pyproject.toml` del
backend referencia paquetes por ruta relativa:

```bash
docker build -f backend/Dockerfile -t appointment-backend .
docker run --rm -p 80:80 --env-file backend/.env appointment-backend
```

No copies `.venv` ni caches: el Dockerfile solo copia `backend/app`, el
`pyproject.toml`, el lockfile y los paquetes locales necesarios.

## MongoDB

La aplicación usa transacciones de MongoDB; el servidor debe ejecutarse como
**replica set** (incluso en local, de un solo nodo). Configura la conexión en
`backend/.env`:

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=appointment_db
```

Ejemplo de replica set local:

```bash
mongod --dbpath ./data --replSet rs0
mongosh --eval "rs.initiate()"
```

Sin replica set, las operaciones que usan sesiones/transacciones fallarán.
