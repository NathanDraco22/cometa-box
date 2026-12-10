# 04 — Plan de Implementación por Fases

Roadmap ordenado para implementar **Variantes de Producto** de forma incremental, segura y verificable, respetando la arquitectura Onion + Policy Object de `kardex-server` y `kardex_app_front`.

---

## Fase 1 — Base de Datos, `AppSettings`, Policies y Creación Matricial

**Objetivo:** Habilitar el flag en `AppSettings`, los campos de variantes en `Product`, las reglas en `ProductVariantPolicy`, el endpoint de creación en lote y la UI de configuración + alta matricial.

### Backend (`kardex-server`, rama `main`)
1. **Modelos de `AppSettings`:**
   - `kardex/repos/v1/app_settings/models/app_setting_model.py`: agregar `VariantAttributeDefinition`, `useProductVariants: bool = False`, `variantAttributes: list[VariantAttributeDefinition] = []` en `BaseAppSetting` y `UpdateAppSetting`.
2. **Modelos de `Product`:**
   - `kardex/repos/v1/products/models/product_model.py`: agregar `isVariantParent`, `parentId`, `variantAxes`, `variantAttributes` en `BaseProduct`; `children` en `ProductInDbInBranch`; DTOs `VariantChildInput`, `CreateProductWithVariantsRequest`, `AddVariantsToParentRequest`, `BulkUpdateVariantPricesRequest`.
3. **Policy:**
   - Crear `kardex/core/policies/products/product_variant_policy.py` con validaciones de ejes, atributos, unicidad de combinaciones, `build_variant_name`, `build_variant_code`, `ensure_not_variant_parent`.
4. **Colección / Índices / Repositorio / Endpoints:**
   - `kardex/services/mongo_collections/v1/products_collection.py`: índice compuesto `(parentId, isDeleted, isActive)`.
   - `app/api/v1/products/products_router.py` y `products_controller.py`: implementar `POST /products/with-variants`, `GET /products/{parent_id}/variants`, `POST /products/{parent_id}/variants` y `PATCH /products/{parent_id}/variants/bulk-prices`.
   - Guard `ensure_not_variant_parent` en `InvoiceRegister`, `OrderRegister`, `PurchaseEntryManager`, `TransferManager` y `AdjustLedger`.
5. **Tests backend:** `test/test_product_variants.py` (creación 1 eje y 2 ejes, rechazo de duplicados, rechazo de nietos, rechazo de servicios, guard en facturación, edición masiva de precios).

### Frontend (`kardex_app_front`, rama `main`)
1. **Modelos y Policies (`packages/kardex_business`):**
   - `app_setting_model.dart` + `app_settings_policy.dart`: `VariantAttributeDefinition`, `useProductVariants`, `variantAttributes`.
   - `product_model.dart`: campos nuevos + `children` en `ProductInDbInBranch` + DTOs de creación/lote.
   - `packages/kardex_business/lib/src/core/policies/products/product_variant_policy.dart` (espejo de la policy del backend + `computeParentTotalStock` + `computeParentPriceRange`).
   - `products_data_source.dart` + `products_repository.dart`: métodos `createProductWithVariants`, `getProductVariants`, `addVariantsToParent`, `bulkUpdateVariantPrices`.
2. **UI de Ajustes:**
   - `lib/src/modules/settings/app_settings/app_settings_screen.dart`: switch `Habilitar Variantes de Producto` + tile `Atributos de Variantes`.
   - Nuevo diálogo `variant_attributes_settings_dialog.dart` (con presets Ropa / Calzado / General) y confirmación al desactivar.
3. **UI de Alta Matricial:**
   - Extender `CreateProductDialog` (`lib/src/modules/product_catalog/product_list/dialogs/form_section.dart`) con el switch *"Producto con variantes"* y el editor matricial de creación en lote.
4. **Tests frontend:** `test/product_variant_policy_test.dart`.

---

## Fase 2 — Buscadores con `children`, `VariantMatrixPicker`, POS y Catálogo Agrupado

**Objetivo:** Que el usuario pueda buscar por padre, ver el stock consolidado, abrir la matriz 1D/2D al instante y vender en `sale_terminal` (por texto o escaneando código de barras).

### Backend (`kardex-server`)
1. `ProductFilterParams`: agregar `includeChildren`, `onlyRootProducts`, `excludeVariantParents`, `parentId`.
2. `ProductsCollection` / `ProductsDataSource`: pipeline `$lookup` de `children` (después de `$skip`/`$limit`, solo si `includeChildren=True` y `0 < limit <= 50`).
3. Propagación controlada de cambios Padre → Hijos en `update_product` (categoría, marca, unidad, impuestos, prefijo de nombre, desactivación en cascada).
4. Tests de consultas: búsqueda paginada con `includeChildren=True`, escaneo exacto de código de hijo con `excludeVariantParents=True`.

### Frontend (`kardex_app_front`)
1. **Componente reutilizable:**
   - `lib/widgets/variants/variant_matrix_picker.dart` (auto-detección 1D vs 2D, responsivo desktop/móvil, modos `singleSelect` y `multiQuantity`).
   - `lib/widgets/variants/variant_matrix_dialog.dart`.
2. **Terminal de Venta (`sale_terminal`):**
   - Búsqueda por texto: usa `onlyRootProducts=true` + `includeChildren=true` cuando `useProductVariants` está activo. Al seleccionar un padre, abre `VariantMatrixDialog(mode: singleSelect)` usando `parent.children` sin petición adicional.
   - Escaneo exacto (`isSubmitted: true`): usa `excludeVariantParents=true` para agregar el hijo directo al carrito.
3. **Catálogo de Productos y Precios:**
   - `ProductListScreen`: vista agrupada por padre con badge de variantes y stock consolidado, expansión o modal para ver/agregar variantes y botón de **Edición Masiva de Precios**.
4. **Tests frontend:** widget tests de `VariantMatrixPicker` (1 eje, 2 ejes, matriz dispersa, sin stock, `singleSelect` y `multiQuantity`).

---

## Fase 3 — Compras, Transferencias Matriciales, Reportes y Sincronización `lite`

**Objetivo:** Completar el ciclo operativo en matriz para entradas/salidas de inventario, reportes agrupados y paridad en la edición `lite`.

### Frontend + Backend (`main`)
1. **Compras (`purchase_entries`) y Entradas (`entry_docs`):** al elegir un producto padre, abrir `VariantMatrixDialog(mode: multiQuantity)` e insertar en bloque todas las líneas con cantidad > 0.
2. **Transferencias (`create_transfer`):** mismo flujo con `VariantMatrixDialog(mode: multiQuantity)` mostrando stock disponible en origen por celda.
3. **Ajustes de inventario (`adjust_entry`, `adjust_exit`, `adjustment_request`):** soporte de selección de variante vía `VariantMatrixDialog`.
4. **Reportes:** vista/agrupación opcional de ventas y stock por `parentId` y desglose por atributo (ej. ventas por Talla / Color).

### Sincronización a `lite` (`kardex_app_front`)
1. Merge controlado de `main` → `lite` verificando invariantes de `wiki/ramas_main_vs_lite.md`.
2. Adaptar `ProductInventoryEditorScreen` (`lib/widgets/dialogs/product_inventory_editor_dialog.dart`) para editar stock y precios por variante cuando el producto seleccionado es un padre.

---

## Checklist de Verificación por Fase

- **Backend (`kardex-server`):**
  - `python -c "import main"` (verificar que no hay `Collection.get_instance()` en `__init__`)
  - `ruff check`
  - `ty check`
  - `pytest -q`
- **Frontend (`kardex_app_front`):**
  - `dart analyze packages/kardex_business`
  - `flutter analyze --no-pub`
  - `flutter test --no-pub`
- **Documentación:**
  - Actualizar `kardex-server/wiki/` y `kardex_app_front/wiki/modules/product_catalog.md` al cerrar cada fase.
  - Registrar el avance en `GEMINI.md`.
