# Fase 2 — Catálogo de Productos/Servicios, Facturación Ligera, Recibos y Devoluciones

## 1. Propósito y Contexto de Negocio

Extender el sistema de citas para negocios como **spas, salones de belleza y consultorios médicos** que, además de agendar citas y prestar servicios (masajes, tratamientos, consultas), pueden vender productos físicos complementarios (cremas, aceites, medicamentos, accesorios), emitir facturas, registrar cobros/abonos (incluyendo pagos combinados `mixed` y recibos) y procesar **devoluciones directas**.

A diferencia de un sistema **Kardex** completo:
- **No hay multi-sucursal complejo, turnos de caja (`shiftId`), notas de crédito ni flujo de confirmación/aplicación en recibos para devoluciones.**
- El objeto `Product` es compacto y contiene un objeto anidado `account` con su costo, cantidad y 3 precios en **centavos** (`int`).
- El módulo de productos físicos es **opcional y desactivable desde `AppSettings`** para establecimientos que solo desean vender servicios (sin inventario).
- La facturación (`Invoice`), los recibos (`Receipt`) y las devoluciones directas (`Devolution`) reutilizan las bases probadas de `kardex_app` (`SaleItem`, `PaymentType` con `mixed`, `PaymentDetail`, `MixedPaymentPart`, `AppliedInvoice`, políticas puras e índices), simplificadas al dominio de citas.

---

## 1.1. Archivos de Referencia Completos (Paths para Agentes)

Antes de implementar cada módulo, consultar estos archivos verificados como referencia directa de estilo, contratos, validaciones, policies e índices (recordando simplificar eliminando `branchId`, `shiftId`, `extraUnits`, `bonQuantity`, tracking de lotes/UID, notas de crédito y flujo de aprobación de cancelaciones):

### A. Referencia Backend Python (`kardex_app/kardex-server`)

| Área | Archivo de referencia |
| :--- | :--- |
| **AppSettings (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\app_settings\app_settings_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\app_settings\app_settings_controller.py` |
| **AppSettings (Model / Policy / Tool / Defaults)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\app_settings\models\app_setting_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\policies\app_settings\app_settings_policy.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\tools\app_settings_tool.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\default_values\create_default_app_settings.py` |
| **AppSettings (Repo / DS / Collection)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\app_settings\app_settings_repository.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\app_settings\data\app_settings_datasource.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\app_settings_collection.py` |
| **Products (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\products\products_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\products\products_controller.py` |
| **Products (Models / Filter / Collection)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\products\models\product_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\product_accounts\models\product_account_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\product_filter_params.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\products_collection.py` |
| **Common Models (SaleItem / Payment)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\models\sale_item.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\models\payment_detail.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\models\mixed_payment_part.py` |
| **Invoices (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\invoices\invoices_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\invoices\invoices_controller.py` |
| **Invoices (Models / Filter / Collection)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\invoices\models\invoice_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\invoices\models\invoice_totals_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\invoice_filter_params.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\invoices_collection.py` |
| **Mixed Payment (Policy / Process)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\policies\invoices\mixed_payment_policy.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\invoice_register\process_mixed_payment.py` |
| **Receipts (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\receipts\receipts_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\receipts\receipts_controller.py` |
| **Receipts (Models / Filter / Collection / Policy)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\receipts\models\receipt_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\receipts\models\receipt_total.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\receipt_filter_params.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\receipts_collection.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\core\policies\receipts\receipt_payment_policy.py` |
| **Devolutions (Router / Controller)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\devolutions\devolutions_router.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\app\api\v1\devolutions\devolutions_controller.py` |
| **Devolutions (Model / Filter / Collection)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\devolutions\models\devolution_model.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\common\filter_params\devolution_filter_params.py`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\services\mongo_collections\v1\devolutions_collection.py` |

### B. Referencia Package Dart (`kardex_app/kardex_app_front/packages/kardex_business`)

| Área | Archivo de referencia |
| :--- | :--- |
| **AppSettings & Monedas (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\app_setting\app_currency.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\app_setting\app_setting_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\data\app_settings_data_source.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\repositories\app_settings_repository.dart` |
| **Policies AppSettings & Moneda Secundaria (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\core\policies\app_settings\app_settings_policy.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\core\policies\app_settings\secondary_currency_availability.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\core\policies\app_settings\secondary_currency_display.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\core\policies\app_settings\secondary_currency_payment_terms.dart` |
| **Policies Pagos Mixtos (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\core\policies\invoices\mixed_payment_policy.dart` |
| **Models Common / Product / Invoice / Receipt (Dart)** | `C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\common\sale_item_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\common\payment_detail.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\common\mixed_payment_part.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\product\product_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\invoice\invoice_model.dart`<br>`C:\Users\sytru\Developer\Projects\kardex_app\kardex_app_front\packages\kardex_business\lib\src\domain\models\receipt\receipt_model.dart` |

### C. Puntos Clave a Modificar / Consultar en `appointment_project`

| Área | Archivo en este monorepo |
| :--- | :--- |
| **Guía y reglas del proyecto** | `C:\Users\sytru\Developer\Projects\appointment_project\AGENTS.md` |
| **Scripts ONION & OpenAPI** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\onion_new_entity.ps1`<br>`C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\onion_postprocess.py`<br>`C:\Users\sytru\Developer\Projects\appointment_project\backend\scripts\export_openapi.py` |
| **Router maestro API v1** | `C:\Users\sytru\Developer\Projects\appointment_project\backend\app\api\v1\router.py` |
| **Provisioning de índices por tenant** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\core\tenant\provision_tenant.py` |
| **AppSettings y Appointment actuales (Python)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\repos\v1\app_settings\models\app_setting_model.py`<br>`C:\Users\sytru\Developer\Projects\appointment_project\packages\python\appointment_business\src\appointment_business\repos\v1\appointments\models\appointment_model.py` |
| **Mapa de errores del cliente (Dart)** | `C:\Users\sytru\Developer\Projects\appointment_project\packages\dart\appointment_business\lib\src\core\errors\error_messages.dart` |

---

## 2. Reglas Arquitectónicas (Estándar OKF + `AGENTS.md`)

1. **ONION CLI obligatorio:**
   - Backend + Package Python:
     ```powershell
     cd backend
     ./scripts/onion_new_entity.ps1 -Name product
     ./scripts/onion_new_entity.ps1 -Name invoice
     ./scripts/onion_new_entity.ps1 -Name receipt
     ./scripts/onion_new_entity.ps1 -Name devolution
     uv run python scripts/onion_postprocess.py
     ```
   - Package Dart (`packages/dart/appointment_business`):
     ```bash
     onion dart product --reactive
     onion dart invoice --reactive
     onion dart receipt --reactive
     onion dart devolution --reactive
     onion dart-cubit product --output-dir lib/src/domain_blocs --reactive
     onion dart-cubit invoice --output-dir lib/src/domain_blocs --reactive
     onion dart-cubit receipt --output-dir lib/src/domain_blocs --reactive
     onion dart-cubit devolution --output-dir lib/src/domain_blocs --reactive
     onion barrel lib/src/domain_blocs --filename domain_blocs.dart
     ```
2. **Backend delgado:** Toda la lógica de negocio, repositorios, colecciones, policies y pipelines viven en `packages/python/appointment_business`. En `backend/app/api/v1/` solo viven routers, controllers y schemas HTTP.
3. **Multi-tenant (`X-Servin`):** `ProductsCollection`, `InvoicesCollection`, `ReceiptsCollection` y `DevolutionsCollection` heredan de `BaseMongoCollection` (resolución por `ContextVar` y cache por tenant) y registran su `create_indexes()` dentro de `provision_tenant`.
4. **Centavos (`int`):** Todos los costos, precios, subtotales, descuentos, IVA, totales, abonos y vueltos se almacenan como enteros en centavos (`>= 0`). Nunca `float` para dinero.
5. **Policy Objects puros:** Reglas de negocio en `core/policies/products/`, `core/policies/invoices/` y `core/policies/receipts/` (Python) con espejo exacto en `lib/src/core/policies/` (Dart).
6. **Contratos de error estables:** Todo error de dominio emite `code` estable en backend y su mensaje correspondiente en `defaultErrorMessages` en Dart.

---

## 3. Configuración Opcional en `AppSettings`

Referencia directa: `C:\Users\sytru\Developer\Projects\kardex_app\kardex-server\packages\kardex-business\src\kardex\repos\v1\app_settings\models\app_setting_model.py`.

Se extiende `AppSetting` (`app_setting_model.py` en Python y su espejo en Dart) conservando los campos de Telegram de Fase 1 e incorporando módulos opcionales, monedas primaria/secundaria con símbolos configurables, conversión/tasa de cambio, impuestos, pagos y etiquetas de los 3 precios:

```python
CurrencyCode = Literal["NIO", "USD", "HNL", "GTQ", "CRC", "COP", "MXN", "EUR"]


class PriceLabelsSettings(BaseModel):
    price1: str = "Precio 1"
    price2: str = "Precio 2"
    price3: str = "Precio 3"


class UpdatePriceLabelsSettings(BaseModel):
    price1: str | None = None
    price2: str | None = None
    price3: str | None = None


class BaseAppSetting(BaseModel):
    # Fase 1 — Telegram
    generalChatId: str = ""

    # Fase 2 — Módulos opcionales
    enableProductsModule: bool = False  # Habilita productos físicos (productType="item") y control de stock
    enableBillingModule: bool = True    # Habilita facturación, recibos y devoluciones
    allowNegativeStock: bool = False    # Solo aplica a productType="item"

    # Moneda primaria, secundaria, símbolos configurables y conversión
    currency: CurrencyCode = "NIO"
    currencySymbol: str = Field(default="C$", min_length=1, max_length=8)
    secondaryCurrency: CurrencyCode = "USD"
    secondaryCurrencySymbol: str = Field(default="$", min_length=1, max_length=8)
    exchangeRate: float = Field(default=0.0, ge=0)
    showInvoiceTotalInSecondaryCurrency: bool = False
    allowSecondaryCurrencyPayment: bool = False

    # Impuestos configurables
    taxIdLabel: str = Field(default="RUC", min_length=1, max_length=32)
    taxName: str = Field(default="IVA", min_length=1, max_length=24)
    taxRate: float = Field(default=15.0, ge=0, le=100)

    # Reglas de cobro, descuentos y presentación
    useMixedPayments: bool = False
    useDiscounts: bool = False
    useAbonoReceivedAmount: bool = False
    roundUpInvoiceTotals: bool = False
    companyLogoUrl: str | None = None
    priceLabels: PriceLabelsSettings = Field(default_factory=PriceLabelsSettings)
```

### Comportamiento de los flags en `AppSettings`
- **`enableProductsModule == False`:** El tenant opera en modo **solo servicios** (`service`) y/o `nonInventory`. Crear o facturar `productType == "item"` retorna `PRODUCTS_MODULE_DISABLED`. En el cliente (Flutter/Dart), la UI oculta el catálogo/stock físico.
- **`enableBillingModule == False`:** Crear/completar facturas, registrar recibos o crear devoluciones retorna `BILLING_MODULE_DISABLED`.
- **`useMixedPayments == False`:** Rechaza facturas con `paymentType == "mixed"` (`MIXED_PAYMENT_INVALID`).
- **Moneda secundaria (`allowSecondaryCurrencyPayment`, `exchangeRate`, `currencySymbol`, `secondaryCurrencySymbol`):**
  - `ReceiptPaymentPolicy` e `InvoicePolicy` validan `PaymentDetail` contra `currency`, `secondaryCurrency`, `allowSecondaryCurrencyPayment` y `exchangeRate > 0`.
  - `currencySymbol` y `secondaryCurrencySymbol` permiten formatear importes en la app y comprobantes sin hardcodear símbolos por código ISO.
  - `showInvoiceTotalInSecondaryCurrency` indica al cliente/comprobante mostrar la equivalencia convertida en moneda secundaria.
- **Impuestos (`taxIdLabel`, `taxName`, `taxRate`):** Los cálculos de IVA sobre ítems con `hasIva == True` usan `taxRate` configurado por tenant (y `taxName`/`taxIdLabel` para etiquetas fiscales).

---

## 4. Diseño de Entidades

### 4.1. `Product` (CLI: `product`)

Tipos soportados:
```python
ProductType = Literal["item", "nonInventory", "service"]
```

Objeto anidado `ProductAccount`:
```python
class ProductAccount(BaseModel):
    cost: int = Field(default=0, ge=0)      # Costo unitario en centavos
    quantity: int = Field(default=0, ge=0)  # Stock actual; siempre 0 para "service" y "nonInventory"
    price1: int = Field(default=0, ge=0)    # Precio nivel 1 (centavos)
    price2: int = Field(default=0, ge=0)    # Precio nivel 2 (centavos)
    price3: int = Field(default=0, ge=0)    # Precio nivel 3 (centavos)
```

> **Invariante de `account.quantity`:** Si `productType` es `"service"` o `"nonInventory"`, `account.quantity` se normaliza siempre a `0` al crear o actualizar, y las ventas/cancelaciones **nunca** modifican su stock.

Modelo `Product` (`BaseProduct`, `CreateProduct`, `UpdateProduct`, `ProductInDb`):

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `name` | `str` | Nombre del producto o servicio |
| `description` | `str \| None` | Descripción opcional |
| `code` | `str` | Código interno / SKU (default `""`) |
| `altCode` | `str` | Código alterno / barra (default `""`) |
| `productType` | `ProductType` | `"item"`, `"nonInventory"` o `"service"` |
| `brandName` | `str` | Marca opcional (default `""`) |
| `unitName` | `str` | Unidad (ej. `"unidad"`, `"sesión"`, `"ml"`, default `"unidad"`) |
| `categoryName` | `str \| None` | Categoría opcional (ej. `"Masajes"`, `"Cremas"`) |
| `tags` | `list[str]` | Etiquetas para búsqueda/filtrado |
| `hasIva` | `bool` | Aplica impuesto (default `False`) |
| `isActive` | `bool` | Disponible para venta/selección (default `True`) |
| `durationMinutes` | `int \| None` | Opcional: duración sugerida cuando `productType == "service"` |
| `mainImage` | `str` | URL/path de imagen principal (default `""`) |
| `extraImages` | `list[str]` | Arreglo de URLs/paths de imágenes adicionales |
| `account` | `ProductAccount` | Costo, cantidad y 3 precios en centavos |
| `searchPrefixes` | `list[str]` | Prefijos para búsqueda `$text` |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría (Unix ms) y soft delete |

#### Índices en `ProductsCollection`
Basados en `kardex_app/products_collection.py` (sin `branchId`):
- `id` (unique)
- `name`
- `code`
- `altCode`
- `productType`
- `isDeleted`
- `TextSearchIndex` (`$text` con pesos: `name: 7`, `brandName: 10`, `tags: 7`, `unitName: 5`, `searchPrefixes: 5`, `code: 3`, `altCode: 3`, `categoryName: 3`) con recreación idempotente si cambian los pesos.

---

### 4.2. Modelos Comunes de Venta y Pago (`repos/v1/common/models/`)

Tomados de `kardex_app` y simplificados al dominio:

```python
PaymentType = Literal["cash", "credit", "transfer", "card", "check", "other", "mixed"]
PaymentMethod = Literal["cash", "transfer", "card", "check", "other"]
MixedPaymentMethod = Literal["cash", "card", "transfer"]
DiscountType = Literal["percentage", "amount"]


class PaymentDetail(BaseModel):
    """Detalle de pago en efectivo (moneda primaria o secundaria + vuelto en centavos)."""
    paidCurrency: CurrencyCode
    tenderedAmount: int = Field(ge=0)
    exchangeRate: float = Field(gt=0)
    changeAmount: int = Field(default=0, ge=0)


class MixedPaymentPart(BaseModel):
    """Tramo individual dentro de un pago combinado (efectivo, tarjeta o transferencia)."""
    method: MixedPaymentMethod
    amount: int = Field(gt=0)
    bankReference: str = ""
    paymentDetail: PaymentDetail | None = None


class ProductItem(BaseModel):
    """Snapshot ligero del producto dentro de una factura."""
    id: str
    name: str
    code: str = ""
    unitName: str = "unidad"
    brandName: str = ""
    categoryName: str | None = None
    tags: list[str] = Field(default_factory=list)
    productType: ProductType = "item"
    mainImage: str = ""


class SaleItem(BaseModel):
    product: ProductItem
    selectedPrice: Literal[1, 2, 3] = 1
    quantity: int = Field(gt=0)
    cost: int = Field(ge=0)              # Costo unitario en centavos
    price: int = Field(ge=0)             # Precio unitario en centavos
    subTotal: int = Field(ge=0)          # quantity * price (centavos)
    discountType: DiscountType | None = None
    discountValue: int = Field(default=0, ge=0)
    totalDiscount: int = Field(default=0, ge=0)
    iva: int = Field(default=0, ge=0)
    total: int = Field(ge=0)             # subTotal - totalDiscount + iva (centavos)
    invoiceItemIndex: int | None = None  # Posición en la factura
```

Modelos de referencia ligera:
- `ClientInfo`: `id`, `fullName`, `phone`, `email`
- `UserInfo`: `id`, `username`, `fullName`

> **Diferencia clave vs Kardex:** En `SaleItem` se omiten `bonQuantity`, `conversionFactor`, `priceUnitFactor`, `extraUnits`, `batchCode`, `expirationDate` y `uniqueId`.

---

### 4.3. `Invoice` (CLI: `invoice`)

Estados independientes:
```python
InvoiceStatus = Literal["draft", "completed", "cancelled"]
FinancialStatus = Literal["pending", "paid", "partiallyPaid"]
```

Modelo `Invoice` (`BaseInvoice`, `CreateInvoice`, `UpdateInvoice`, `InvoiceInDb`):

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `docNumber` | `str` | Correlativo atómico vía `CounterManager` (ej. `"FAC-000001"`), único |
| `clientId` | `str` | Referencia a `Client` |
| `clientInfo` | `ClientInfo` | Snapshot del cliente |
| `appointmentId` | `str \| None` | Opcional: cita asociada a esta factura |
| `saleItems` | `list[SaleItem]` | Detalle de productos/servicios facturados (no vacío al completar) |
| `description` | `str` | Nota/concepto general (default `""`) |
| `status` | `InvoiceStatus` | Estado operativo: `"draft"`, `"completed"`, `"cancelled"` (default `"draft"`) |
| `financialStatus` | `FinancialStatus` | Estado financiero: `"pending"`, `"paid"`, `"partiallyPaid"` (default `"pending"`) |
| `paymentType` | `PaymentType` | `"cash"`, `"credit"`, `"transfer"`, `"card"`, `"check"`, `"other"`, `"mixed"` |
| `bankReference` | `str` | Referencia bancaria opcional (obligatoria en `card`/`transfer` al completar) |
| `paymentDetail` | `PaymentDetail \| None` | Detalle de efectivo/vuelto/moneda (cuando `paymentType == "cash"`) |
| `mixedPayments` | `list[MixedPaymentPart]` | Tramos de pago cuando `paymentType == "mixed"` |
| `discountType` | `DiscountType \| None` | Descuento global opcional |
| `discountValue` | `int` | Valor del descuento global |
| `itemDiscounts` | `int` | Suma de descuentos por ítem (centavos) |
| `invoiceDiscount` | `int` | Descuento global aplicado (centavos) |
| `subTotal` | `int` | Suma de `item.subTotal` (centavos) |
| `totalIva` | `int` | Suma de `item.iva` (centavos) |
| `totalCost` | `int` | Costo total `sum(item.cost * item.quantity)` (centavos) |
| `total` | `int` | Total neto a pagar (centavos) |
| `amountPaid` | `int` | Monto pagado acumulado (centavos, default `0`) |
| `paidAt` | `int \| None` | Timestamp Unix ms cuando `financialStatus == "paid"` |
| `createdBy` | `UserInfo` | Usuario creador |
| `completedBy` | `UserInfo \| None` | Usuario que completó la factura |
| `completedAt` | `int \| None` | Timestamp Unix ms de completado |
| `cancelledAt` | `int \| None` | Timestamp Unix ms de cancelación |
| `cancelledBy` | `UserInfo \| None` | Usuario que canceló |
| `cancellationReason` | `str \| None` | Motivo de cancelación |
| `searchPrefixes` | `list[str]` | Prefijos (`docNumber`, `clientInfo.fullName`, `clientInfo.phone`) |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría (Unix ms) y soft delete |

Propiedades calculadas (Python y getter en Dart):
- `totalDiscount` = `itemDiscounts + invoiceDiscount`
- `totalRemaining` = `max(0, total - amountPaid)`

#### Índices en `InvoicesCollection`
Inspirados en `kardex_app/invoices_collection.py` (sin `branchId` ni `shiftId`, agregando `financialStatus` y `appointmentId`):
- `id` (unique)
- `docNumber` (unique)
- `status`
- `financialStatus`
- `(clientId, status, createdAt desc)`
- `(clientId, financialStatus, createdAt desc)`
- `appointmentId` (índice parcial `{appointmentId: {$type: "string"}}`)
- `paymentType`
- `saleItems.product.id`
- `createdAt desc`
- `paidAt desc`
- `createdBy.id`
- `TextSearchIndex` sobre `searchPrefixes`

---

### 4.4. `Receipt` (CLI: `receipt`)

Inspirado en `kardex_app/receipt_model.py`, conservando lo esencial para registrar pagos/abonos a facturas y tramos de pagos combinados (`isMixedPayment`), sin devoluciones, notas de crédito, sucursales ni turnos:

```python
class AppliedInvoice(BaseModel):
    invoiceId: str
    docNumber: str
    amountApplied: int = Field(gt=0)  # Centavos aplicados a esa factura
```

Modelo `Receipt` (`BaseReceipt`, `CreateReceipt`, `UpdateReceipt`, `ReceiptInDb`):

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `docNumber` | `str` | Correlativo atómico vía `CounterManager` (ej. `"REC-000001"`), único |
| `clientId` | `str` | Referencia a `Client` |
| `clientInfo` | `ClientInfo` | Snapshot del cliente |
| `appliedInvoices` | `list[AppliedInvoice]` | Facturas a las que se aplica el cobro/abono |
| `paymentMethod` | `PaymentMethod` | `"cash"`, `"transfer"`, `"card"`, `"check"`, `"other"` |
| `bankReference` | `str` | Referencia bancaria (obligatoria si `paymentMethod in {"card", "transfer"}`) |
| `paymentDetail` | `PaymentDetail \| None` | Detalle de efectivo/moneda/vuelto (solo para `paymentMethod == "cash"`) |
| `total` | `int` | Monto total del recibo en centavos (`== sum(appliedInvoices.amountApplied)`) |
| `isMixedPayment` | `bool` | `True` si fue generado automáticamente por un pago `mixed` de factura |
| `createdBy` | `UserInfo` | Usuario que registró el recibo |
| `cancelledAt` | `int \| None` | Timestamp Unix ms de cancelación |
| `cancelledBy` | `UserInfo \| None` | Usuario que canceló |
| `cancellationReason` | `str \| None` | Motivo de cancelación |
| `searchPrefixes` | `list[str]` | Prefijos (`docNumber`, `clientInfo.fullName`, `clientInfo.phone`) |
| `createdAt`, `updatedAt`, `isDeleted`, `deletedAt` | `int`, `int \| None`, `bool`, `int \| None` | Auditoría (Unix ms) y soft delete |

#### Índices en `ReceiptsCollection`
Basados en `kardex_app/receipts_collection.py` (sin `branchId` ni `shiftId`):
- `id` (unique)
- `docNumber` (unique)
- `(clientId, createdAt desc)`
- `appliedInvoices.invoiceId`
- `createdBy.id`
- `paymentMethod`
- `isMixedPayment`
- `createdAt desc`

---

### 4.5. `Devolution` — Devolución Directa (CLI: `devolution`)

Devolución **ligera y directa** sobre una factura completada (sin notas de crédito ni aplicación a recibos), con flujo simple de tres estados por seguridad operativa:

```python
DevolutionStatus = Literal["pending", "completed", "cancelled"]
```

- **`pending`:** registrada pero aún no afecta stock (se puede editar/revisar o cancelar sin tocar inventario).
- **`completed`:** ejecutada; reingresa `account.quantity` de los ítems con `productType == "item"`. Puede crearse directamente en `completed` o pasar desde `pending` vía `/complete`.
- **`cancelled`:** anulada; si estaba `completed`, revierte el reingreso de stock de los `item`.

Modelo `Devolution` (`BaseDevolution`, `CreateDevolution`, `UpdateDevolution`, `DevolutionInDb`):

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `docNumber` | `str` | Correlativo atómico vía `CounterManager` (ej. `"DEV-000001"`), único |
| `clientId` | `str` | Referencia a `Client` |
| `clientInfo` | `ClientInfo` | Snapshot del cliente |
| `originalInvoiceId` | `str` | ID de la factura origen (`status == "completed"`) |
| `originalInvoiceDocNumber` | `str` | `docNumber` de la factura origen |
| `returnedItems` | `list[SaleItem]` | Ítems devueltos (no vacío, cantidades `> 0` dentro del saldo retornable) |
| `description` | `str` | Motivo/observación de la devolución |
| `status` | `DevolutionStatus` | `"pending"`, `"completed"` (default directo) o `"cancelled"` |
| `totalCost` | `int` | Costo total devuelto en centavos |
| `total` | `int` | Monto total devuelto en centavos |
| `createdBy` | `UserInfo` | Usuario que registró la devolución |
| `completedAt` | `int \| None` | Timestamp Unix ms al completarse |
| `completedBy` | `UserInfo \| None` | Usuario que completó la devolución |
| `cancelledAt` | `int \| None` | Timestamp Unix ms si se cancela |
| `cancelledBy` | `UserInfo \| None` | Usuario que canceló |
| `cancellationReason` | `str \| None` | Motivo de cancelación |
| `searchPrefixes` | `list[str]` | Prefijos (`docNumber`, `originalInvoiceDocNumber`, `clientInfo.fullName`) |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría (Unix ms) y soft delete |

#### Índices en `DevolutionsCollection`
- `id` (unique)
- `docNumber` (unique)
- `originalInvoiceId`
- `(clientId, createdAt desc)`
- `status`
- `createdBy.id`
- `createdAt desc`

---

### 4.6. Vínculo ligero con `Appointment` (opcional)
- En `Appointment` se añade opcionalmente:
  - `invoiceId: str | None = None` (para identificar si la cita ya fue facturada y evitar duplicados).

---

## 5. Policy Objects y Pipeline-Steps

### 5.1. Policy Objects (`core/policies/` en Python + espejo en Dart)

1. **`products/product_policy.py` (`ProductPolicy`)**
   - `tracks_inventory() -> bool`: `productType == "item"`
   - `effective_quantity(quantity: int) -> int`: retorna `quantity` si `item`, si no `0`.
   - `validate_creation(app_settings) -> PolicyDecision`: deniega `item` si `not app_settings.enableProductsModule` (`PRODUCTS_MODULE_DISABLED`).
   - `validate_stock_adjustment(delta: int) -> PolicyDecision`: deniega si no es `item` (`PRODUCT_NOT_INVENTORY`) o si `quantity + delta < 0` (`INSUFFICIENT_STOCK`).
   - `price_for_level(level: int) -> int`: devuelve `price1`, `price2` o `price3`.

2. **`invoices/invoice_policy.py` (`InvoicePolicy`)**
   - `can_edit() -> PolicyDecision`: solo permitido en `status == "draft"` (`INVOICE_NOT_DRAFT`).
   - `can_complete() -> PolicyDecision`: solo desde `draft`, con `len(saleItems) > 0` (`INVOICE_EMPTY_ITEMS`, `INVOICE_NOT_DRAFT`).
   - `can_cancel() -> PolicyDecision`: permitido desde `draft` o `completed`; denegado si ya está `cancelled` (`INVOICE_ALREADY_CANCELLED`).
   - `can_receive_payment(amount: int) -> PolicyDecision`: solo en `status == "completed"`, `financialStatus != "paid"`, `amount > 0` y `amount <= totalRemaining`.
   - `compute_financial_status(total: int, amount_paid: int) -> FinancialStatus`:
     - `amount_paid <= 0` → `"pending"` (salvo `total == 0` → `"paid"`)
     - `0 < amount_paid < total` → `"partiallyPaid"`
     - `amount_paid >= total` → `"paid"`
   - `should_affect_stock(item: SaleItem) -> bool`: `item.product.productType == "item"`.

3. **`invoices/mixed_payment_policy.py` (`MixedPaymentPolicy`)** — basado en `kardex_app`:
   - Si `paymentType != "mixed"`, rechaza cualquier `mixedPayments` no vacío.
   - Si `paymentType == "mixed"`: exige al menos 2 métodos distintos dentro de `{"cash", "card", "transfer"}`, montos `> 0`, `sum(parts) >= total`.
   - Si hay excedente (`change_amount > 0`), solo se permite si existe un tramo `cash` y `cash.amount > excess`.
   - Retorna `MixedPaymentDecision(allowed, code, reason, change_amount, applied_amounts)`.

4. **`receipts/receipt_payment_policy.py` (`ReceiptPaymentPolicy`)** — basado en `kardex_app`:
   - Valida `total > 0`, `appliedInvoices` no vacío y `sum(amountApplied) == total`.
   - Exige `bankReference` no vacía cuando `paymentMethod in {"card", "transfer"}`.
   - Valida `paymentDetail` (solo para `cash`, moneda habilitada en `AppSettings`, tasa válida, `converted_tendered >= total` y `changeAmount == converted_tendered - total` con redondeo `half_up` igual que Dart).

5. **`devolutions/devolution_policy.py` (`DevolutionPolicy`):**
   - `validate_devolution_items(invoice, returned_items, previously_returned_by_product) -> PolicyDecision`:
     - Exige `invoice.status == "completed"` (`DEVOLUTION_INVOICE_NOT_COMPLETED`).
     - Exige `returned_items` no vacío (`DEVOLUTION_EMPTY_ITEMS`).
     - Verifica que cada producto exista en la factura origen y que la cantidad a devolver no supere `cantidad_facturada - cantidad_ya_devuelta_completed` (`DEVOLUTION_QTY_EXCEEDS_SOLD`).
   - `can_complete() -> PolicyDecision`: solo desde `"pending"` (`DEVOLUTION_NOT_PENDING`).
   - `can_cancel() -> PolicyDecision`: permitido desde `"pending"` o `"completed"`; denegado si ya está `"cancelled"` (`DEVOLUTION_ALREADY_CANCELLED`).
   - `should_restore_stock(item: SaleItem) -> bool`: `item.product.productType == "item"`.

---

### 5.2. Pipeline-Steps Transaccionales (`core/invoices/` y `core/receipts/`)

Todas las escrituras multi-documento usan transacciones MongoDB (`session` en contexto):

1. **Completar Factura (`core/invoices/complete_invoice.py`):**
   - `ValidateBillingEnabledStep` (valida `AppSettings.enableBillingModule`)
   - `ValidateInvoiceDraftStep` (`InvoicePolicy.can_complete()`)
   - `ValidateInvoicePaymentStep` (`MixedPaymentPolicy` si `paymentType == "mixed"`; `bankReference` / `PaymentDetail` si aplica)
   - `ValidateAndDeductStockStep` (para cada `saleItem` con `productType == "item"`: verifica `enableProductsModule`, stock `>= quantity` y descuenta `account.quantity` en `session`; omite `service` y `nonInventory`)
   - `FinalizeInvoiceStep` (calcula totales, `amountPaid`, `financialStatus`, `paidAt`, `completedAt`, `completedBy`, `status = "completed"`)
   - `CreateMixedReceiptsStep` (`should_execute`: solo si `paymentType == "mixed"`; genera un `Receipt` por cada tramo con `isMixedPayment = True` y `appliedInvoices = [invoice]` en la misma `session`)
   - `LinkAppointmentStep` (`should_execute`: solo si `appointmentId` está presente; setea `appointment.invoiceId` en `session`)
   - `BuildCompleteInvoiceResultStep`

2. **Cancelar Factura (`core/invoices/cancel_invoice.py`):**
   - `ValidateInvoiceCancellationStep` (`InvoicePolicy.can_cancel()`)
   - `RestoreStockStep` (`should_execute`: solo si `status == "completed"`; restaura `account.quantity` únicamente de `saleItems` con `productType == "item"`)
   - `CancelMixedReceiptsStep` (`should_execute`: si tenía recibos mixtos activos, marca `isDeleted = True` y metadatos de cancelación en la misma `session`)
   - `MarkInvoiceCancelledStep` (`status = "cancelled"`, `cancelledAt`, `cancelledBy`, `cancellationReason`)
   - `UnlinkAppointmentStep` (`should_execute`: si tenía `appointmentId`, limpia `appointment.invoiceId`)
   - `BuildCancelInvoiceResultStep`

3. **Registrar Recibo de Cobro/Abono (`core/receipts/create_receipt.py`):**
   - `ValidateBillingEnabledStep`
   - `ValidateReceiptPaymentStep` (`ReceiptPaymentPolicy.evaluate(...)`)
   - `LoadAndValidateInvoicesStep` (carga cada factura de `appliedInvoices`, valida `status == "completed"`, mismo `clientId` y `amountApplied <= totalRemaining`)
   - `ApplyPaymentsToInvoicesStep` (incrementa `amountPaid`, recalcula `financialStatus` y asigna `paidAt` si queda `"paid"`, en `session`)
   - `PersistReceiptStep` (genera `docNumber` con `CounterManager` e inserta `Receipt` en `session`)
   - `BuildCreateReceiptResultStep`

4. **Cancelar Recibo (`core/receipts/cancel_receipt.py`):**
   - `ValidateReceiptCancellationStep` (rechaza si ya está eliminado o si `isMixedPayment == True` — los recibos mixtos solo se cancelan al cancelar su factura)
   - `RevertInvoicesPaymentStep` (descuenta `amountApplied` de `amountPaid`, recalcula `financialStatus` y limpia `paidAt` si deja de estar `"paid"`, en `session`)
   - `MarkReceiptCancelledStep` (`isDeleted = True`, `deletedAt`, `cancelledAt`, `cancelledBy`, `cancellationReason`)
   - `BuildCancelReceiptResultStep`

5. **Completar Devolución (`core/devolutions/complete_devolution.py` — directo al crear en `completed` o desde `pending`):**
   - `ValidateBillingEnabledStep`
   - `ValidateDevolutionPendingStep` (`should_execute`: cuando viene de una devolución existente en `"pending"`; delega a `DevolutionPolicy.can_complete()`)
   - `LoadOriginalInvoiceAndPriorDevolutionsStep` (carga factura origen y suma cantidades ya devueltas en devoluciones `"completed"` de esa factura)
   - `ValidateDevolutionItemsStep` (`DevolutionPolicy.validate_devolution_items(...)`)
   - `RestoreReturnedStockStep` (reingresa `account.quantity` únicamente de `returnedItems` con `productType == "item"`, en `session`; omite `service` y `nonInventory`)
   - `PersistCompletedDevolutionStep` (genera `docNumber` si es nueva, asigna `status = "completed"`, `completedAt`, `completedBy` en `session`)
   - `BuildCompleteDevolutionResultStep`

6. **Cancelar Devolución (`core/devolutions/cancel_devolution.py`):**
   - `ValidateDevolutionCancellationStep` (`DevolutionPolicy.can_cancel()`)
   - `RevertRestoredStockStep` (`should_execute`: solo si `status == "completed"`; descuenta nuevamente `account.quantity` solo de `returnedItems` con `productType == "item"`, validando stock suficiente en `session`)
   - `MarkDevolutionCancelledStep` (`status = "cancelled"`, `cancelledAt`, `cancelledBy`, `cancellationReason`)
   - `BuildCancelDevolutionResultStep`

> **Nota:** Crear una factura directamente como `completed` reutiliza el pipeline de `complete_invoice`. Crear en `draft` solo persiste la factura sin tocar stock ni crear recibos.

---

## 6. Endpoints REST v1

### 6.1. Products (`/api/v1/products`) — autenticados con JWT
- `POST /api/v1/products` — Crear producto/servicio (admin).
- `GET /api/v1/products` — Listar paginado (`offset`, `limit`, `productType`, `onlyInventory`, `isActive`, `categoryName`).
- `GET /api/v1/products/search/{text_query}` — Búsqueda `$text` (`productType`, `onlyInventory`).
- `POST /api/v1/products/by-ids` — Obtener lote de productos por IDs.
- `GET /api/v1/products/{product_id}` — Obtener detalle.
- `PATCH /api/v1/products/{product_id}` — Actualizar datos, imágenes o `account` (admin).
- `PATCH /api/v1/products/{product_id}/stock` — Ajuste directo de stock (`delta`) solo para `productType == "item"` (admin).
- `DELETE /api/v1/products/{product_id}` — Soft delete (admin).

### 6.2. Invoices (`/api/v1/invoices`) — autenticados con JWT
- `POST /api/v1/invoices` — Crear factura (en `draft` o directamente `completed`).
- `GET /api/v1/invoices` — Listado filtrado (`status`, `financialStatus`, `clientId`, `appointmentId`, `paymentType`, `startDate`, `endDate`, `byPaidAt`, `excludeCancelled`, `offset`, `limit`).
- `GET /api/v1/invoices/totals` — Totales agregados (`count`, `total`, `totalCost`, `amountPaid`, `totalRemaining`).
- `GET /api/v1/invoices/totals/by-payment-type` — Totales agrupados por `paymentType`.
- `GET /api/v1/invoices/product-sales` — Resumen de ventas por producto.
- `GET /api/v1/invoices/by-product/{product_id}` — Facturas que contienen un producto.
- `GET /api/v1/invoices/by-product/{product_id}/totals` — Resumen de ventas de un producto específico.
- `GET /api/v1/invoices/doc/{doc_number}` — Buscar por número de documento.
- `GET /api/v1/invoices/client/{client_id}` — Historial de facturas de un cliente.
- `GET /api/v1/invoices/pending/{client_id}` — Facturas del cliente con `status == "completed"` y `financialStatus in {"pending", "partiallyPaid"}`.
- `GET /api/v1/invoices/{invoice_id}` — Obtener por ID.
- `PATCH /api/v1/invoices/{invoice_id}` — Editar factura (solo en `draft`).
- `POST /api/v1/invoices/{invoice_id}/complete` — Pasar de `draft` a `completed` (descuenta stock de `item` y genera recibos si es `mixed`).
- `POST /api/v1/invoices/{invoice_id}/cancel` — Cancelar factura (revierte stock y cancela recibos mixtos si estaba `completed`).

### 6.3. Receipts (`/api/v1/receipts`) — autenticados con JWT
Inspirados en `kardex_app/receipts_router.py`:
- `POST /api/v1/receipts` — Registrar cobro/abono contra una o más facturas completadas pendientes/parcialmente pagadas.
- `GET /api/v1/receipts` — Listado filtrado (`clientId`, `paymentMethod`, `isMixedPayment`, `startDate`, `endDate`, `excludeCancelled`, `offset`, `limit`).
- `GET /api/v1/receipts/invoice/{invoice_id}` — Recibos aplicados a una factura.
- `GET /api/v1/receipts/totals` — Total recaudado en el rango.
- `GET /api/v1/receipts/totals/by-payment-method` — Totales agrupados por `paymentMethod`.
- `GET /api/v1/receipts/doc/{doc_number}` — Buscar por número de documento.
- `GET /api/v1/receipts/{receipt_id}` — Obtener por ID.
- `POST /api/v1/receipts/{receipt_id}/cancel` — Cancelar recibo y revertir saldo en facturas aplicadas (admin).

### 6.4. Devolutions (`/api/v1/devolutions`) — autenticados con JWT
Flujo `pending` / `completed` / `cancelled`:
- `POST /api/v1/devolutions` — Crear devolución (en `pending` sin tocar stock, o directamente en `completed` reingresando stock de `item` al instante).
- `GET /api/v1/devolutions` — Listado filtrado (`clientId`, `originalInvoiceId`, `status`, `startDate`, `endDate`, `excludeCancelled`, `offset`, `limit`).
- `GET /api/v1/devolutions/invoice/{invoice_id}` — Devoluciones asociadas a una factura.
- `GET /api/v1/devolutions/doc/{doc_number}` — Buscar por número de documento.
- `GET /api/v1/devolutions/{devolution_id}` — Obtener por ID.
- `POST /api/v1/devolutions/{devolution_id}/complete` — Pasar de `pending` a `completed` (reingresa stock de `item` en transacción).
- `POST /api/v1/devolutions/{devolution_id}/cancel` — Cancelar devolución (`pending` o `completed`; si estaba `completed`, revierte el reingreso de stock) (admin).

---

## 7. Códigos de Error Nuevos (Backend + `defaultErrorMessages` en Dart)

| Código | Motivo |
| :--- | :--- |
| `PRODUCTS_MODULE_DISABLED` | El módulo de productos físicos está desactivado en `AppSettings`. |
| `BILLING_MODULE_DISABLED` | El módulo de facturación y recibos está desactivado en `AppSettings`. |
| `PRODUCT_NOT_INVENTORY` | No se puede ajustar stock de un servicio o producto no contable. |
| `INSUFFICIENT_STOCK` | Stock insuficiente para completar la factura, el ajuste o cancelar una devolución. |
| `INVOICE_NOT_DRAFT` | Solo se pueden editar o completar facturas en estado borrador (`draft`). |
| `INVOICE_EMPTY_ITEMS` | No se puede completar una factura sin ítems. |
| `INVOICE_ALREADY_CANCELLED` | La factura ya se encuentra cancelada. |
| `INVOICE_NOT_COMPLETED` | Solo se pueden aplicar pagos/recibos a facturas completadas. |
| `INVOICE_ALREADY_PAID` | La factura ya se encuentra pagada en su totalidad. |
| `PAYMENT_EXCEEDS_REMAINING` | El monto aplicado supera el saldo pendiente de la factura. |
| `MIXED_PAYMENT_INVALID` | Los tramos del pago combinado no cumplen las reglas de validación. |
| `RECEIPT_PAYMENT_INVALID` | El pago del recibo (referencia bancaria, moneda o cambio) es inválido. |
| `RECEIPT_ALREADY_CANCELLED` | El recibo ya se encuentra cancelado. |
| `RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY` | Un recibo de pago combinado solo se cancela al cancelar su factura origen. |
| `DEVOLUTION_INVOICE_NOT_COMPLETED` | Solo se pueden devolver ítems de una factura completada. |
| `DEVOLUTION_EMPTY_ITEMS` | La devolución debe incluir al menos un ítem. |
| `DEVOLUTION_QTY_EXCEEDS_SOLD` | La cantidad a devolver supera la cantidad disponible para devolución en la factura. |
| `DEVOLUTION_NOT_PENDING` | Solo se pueden completar devoluciones en estado pendiente (`pending`). |
| `DEVOLUTION_ALREADY_CANCELLED` | La devolución ya se encuentra cancelada. |

---

## 8. Checklist de Ejecución — Fase 2

### 8.1. Package Python (`packages/python/appointment_business`)
- [ ] Scaffolding con `./scripts/onion_new_entity.ps1 -Name product`, `-Name invoice`, `-Name receipt`, `-Name devolution` + `onion_postprocess.py`.
- [ ] Extender `AppSetting` (`enableProductsModule`, `enableBillingModule`, `allowNegativeStock`, `currency`, `currencySymbol`, `secondaryCurrency`, `secondaryCurrencySymbol`, `exchangeRate`, `showInvoiceTotalInSecondaryCurrency`, `allowSecondaryCurrencyPayment`, `taxIdLabel`, `taxName`, `taxRate`, `useMixedPayments`, `useDiscounts`, `useAbonoReceivedAmount`, `roundUpInvoiceTotals`, `companyLogoUrl`, `priceLabels`) y `Appointment` (`invoiceId`).
- [ ] Implementar modelos comunes (`ProductItem`, `SaleItem`, `PaymentDetail`, `MixedPaymentPart`, `ClientInfo`, `UserInfo`, `AppliedInvoice`, `InvoiceTotals`, `ProductSalesSummary`, `ProductSalesTotal`, `ReceiptTotal`).
- [ ] Implementar modelos `Product` (`ProductAccount`, `mainImage`, `extraImages`, normalización `quantity = 0` para `service`/`nonInventory`), `Invoice` (`status` + `financialStatus`), `Receipt` y `Devolution` directa.
- [ ] Implementar índices en `ProductsCollection`, `InvoicesCollection`, `ReceiptsCollection` y `DevolutionsCollection`, y registrarlos en `provision_tenant`.
- [ ] Implementar `ProductPolicy`, `InvoicePolicy`, `MixedPaymentPolicy`, `ReceiptPaymentPolicy` y `DevolutionPolicy` en `core/policies/`.
- [ ] Implementar Pipeline-Steps transaccionales (`core/invoices/`: `complete_invoice`, `cancel_invoice`; `core/receipts/`: `create_receipt`, `cancel_receipt`; `core/devolutions/`: `complete_devolution`, `cancel_devolution`) y correlativos `docNumber` en `CounterManager`.
- [ ] Tests de dominio (`pytest`, `ruff`, `ty`): policies, invariantes de stock, pagos mixtos, recibos con `PaymentDetail`, devoluciones directas y cancelaciones, cálculos en centavos.

### 8.2. Backend (`backend/`)
- [ ] Completar `products_router.py`/`controller`, `invoices_router.py`/`controller`, `receipts_router.py`/`controller`, `devolutions_router.py`/`controller` y schemas de request (`AdjustStockRequest`, `CancelDocumentRequest`, `ProductsByIdsRequest`).
- [ ] Registrar routers en `app/api/v1/router.py` bajo `require_tenant`.
- [ ] Regenerar `backend/openapi.json` (`uv run python scripts/export_openapi.py`).
- [ ] Tests HTTP de routers, permisos, códigos de error y contrato OpenAPI (`uv run pytest`).

### 8.3. Package Dart (`packages/dart/appointment_business`)
- [ ] Scaffolding con `onion dart product/invoice/receipt/devolution --reactive`, `onion dart-cubit product/invoice/receipt/devolution --output-dir lib/src/domain_blocs --reactive`, `onion barrel`.
- [ ] Extender `AppSetting` y `Appointment` en Dart.
- [ ] Implementar modelos espejo (`ProductAccount`, `ProductInDb`, `ProductItem`, `SaleItem`, `PaymentDetail`, `MixedPaymentPart`, `InvoiceInDb`, `AppliedInvoice`, `ReceiptInDb`, `DevolutionInDb`, totales) y `QueryParams` (`ProductQueryParams`, `InvoiceQueryParams`, `ReceiptQueryParams`, `DevolutionQueryParams`).
- [ ] Implementar métodos custom en DataSources y Repositories (`search`, `byIds`, `adjustStock`, `complete`, `cancel`, `totals`, `pendingByClient`, `byInvoiceId`).
- [ ] Implementar `ProductPolicy`, `InvoicePolicy`, `MixedPaymentPolicy`, `ReceiptPaymentPolicy` y `DevolutionPolicy` en `lib/src/core/policies/` con paridad 1:1.
- [ ] Agregar los nuevos códigos en `defaultErrorMessages`.
- [ ] Ejecutar `dart analyze` y `dart test` (modelos, policies, cubits/reactive repos y contrato contra `backend/openapi.json`).
