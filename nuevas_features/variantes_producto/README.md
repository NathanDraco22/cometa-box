# Variantes de Producto (Matriz de Atributos / Ejes)

Especificación técnica y funcional completa para soportar **variantes de producto** (ideal para ropa y calzado por Talla × Color, y extensible a cualquier rubro con 1 o 2 ejes de atributos) en **Kardex App** (`kardex-server` + `kardex_app_front`).

---

## 1. Resumen Ejecutivo

La estrategia adoptada es **Producto Padre (Agrupador) + Productos Hijos como `Product` reales (SKUs independientes)**:

- **Producto Padre (`isVariantParent = true`, `parentId = null`):** representa el modelo comercial (ej. *"Camisa Polo Clásica"*). Define el orden de los ejes (`variantAxes`, ej. `["Talla", "Color"]`), agrupa a sus hijos en búsquedas/catálogo y **no se vende ni tiene stock propio**.
- **Productos Hijos (`isVariantParent = false`, `parentId = "<id_padre>"`):** representan cada combinación física (ej. *"Camisa Polo Clásica - M / Azul"*). Son documentos reales en la colección `Products`, con su propio `id`, `code` (código de barras), `ProductAccount` (stock por sucursal), `ProductSaleProfile` (4–6 niveles de precio por sucursal) y movimientos en `ProductLedger` (kárdex).
- **Activación opcional:** controlada por `AppSettings.useProductVariants: bool = False`. Los negocios que no activan la función no ven ningún cambio en UI ni costo extra en consultas.
- **Genérico por atributos (1 o 2 ejes):** los atributos y valores sugeridos se configuran en `AppSettings.variantAttributes` (con presets listos para **Ropa**, **Calzado** y **General**). El mismo componente UI detecta automáticamente si el producto tiene **1 eje** (lista/grilla 1D) o **2 ejes** (matriz 2D estilo PSCloud).

### ¿Por qué esta arquitectura y no variantes embebidas?
Todo el motor transaccional de Kardex App (`ProductAccount`, `ProductLedger`, `InventoryEngine`, `InvoiceRegister`, `PurchaseEntry`, `TransferManager`, `AdjustEntry/Exit`, `CreditNote`, `Devolution`, `negative_stock_policy`, facturación fiscal SAR/DTE y `LITE_MODE`) opera sobre un `productId` atómico. Modelar cada variante como un `Product` real garantiza **cero reescritura del motor contable/inventario** y compatibilidad inmediata con impresión térmica, PDFs, escáner de códigos de barras y reportes.

---

## 2. Índice de Documentación

| Documento | Contenido |
| :--- | :--- |
| [`01_arquitectura_y_modelos.md`](./01_arquitectura_y_modelos.md) | Modelos de datos (`AppSettings`, `BaseProduct`, `ProductInDbInBranch`, DTOs de lote), `ProductVariantPolicy`, invariantes de negocio, desactivación segura y compatibilidad `main`/`lite`. |
| [`02_consultas_y_endpoints.md`](./02_consultas_y_endpoints.md) | Reglas de consulta (listados vs escaneo exacto), pipeline MongoDB con `$lookup` de `children` (`includeChildren`), índices, endpoints CRUD/lote y actualización masiva de precios. |
| [`03_ux_matriz_y_casos_de_uso.md`](./03_ux_matriz_y_casos_de_uso.md) | Diseño del widget reutilizable `VariantMatrixPicker` (1D/2D, modo `single` y `multiQuantity`), todos los casos de uso end-to-end y manejo de casos borde. |
| [`04_plan_implementacion_por_fases.md`](./04_plan_implementacion_por_fases.md) | Plan de ejecución dividido en 3 fases, mapa exacto de archivos a crear/modificar en backend y frontend, y matriz de pruebas. |

---

## 3. Reglas de Oro del Diseño

1. **Un solo nivel de jerarquía:** un Padre tiene Hijos; un Hijo **nunca** puede ser Padre (no existen nietos).
2. **Solo artículos inventariables (`ProductType.item`):** servicios y no inventariables no pueden tener variantes.
3. **Máximo 2 ejes por producto:** `1 <= len(variantAxes) <= 2` para garantizar que siempre exista una representación visual limpia (1D o matriz 2D).
4. **Sin referencias frágiles a `AppSettings`:** en cada hijo se guarda el texto de sus atributos (`{"Talla": "M", "Color": "Azul"}`), no IDs de configuración. Editar o borrar presets en Ajustes nunca rompe productos ni facturas históricas.
5. **Dos reglas de consulta:**
   - **Listados y búsqueda por texto:** filtran `parentId == null` (simples + padres) y, cuando `includeChildren=true`, adjuntan `children` al padre en la misma respuesta paginada.
   - **Escaneo exacto (`code`/`altCode`) y documentos transaccionales:** operan sobre `isVariantParent == false` (simples + hijos reales).
6. **Toda decisión pura vive en `Policy Object`:**
   - Backend: `kardex-server/packages/kardex-business/src/kardex/core/policies/products/product_variant_policy.py`
   - Frontend: `kardex_app_front/packages/kardex_business/lib/src/core/policies/products/product_variant_policy.dart`
