# 01 — Arquitectura, Modelos de Datos y Policies

Este documento define los cambios exactos en modelos, configuración global (`AppSettings`) y reglas de negocio (`ProductVariantPolicy`) tanto en `kardex-server` (Python/Pydantic) como en `kardex_app_front` (Dart/Flutter).

---

## 1. Configuración Global (`AppSettings`)

### 1.1. Modelo de Definición de Atributo

**Backend (`kardex/repos/v1/app_settings/models/app_setting_model.py`):**
```python
class VariantAttributeDefinition(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    values: list[str] = Field(default_factory=list)
```

**Campos nuevos en `BaseAppSetting` y `UpdateAppSetting`:**
```python
# En BaseAppSetting:
useProductVariants: bool = False
variantAttributes: list[VariantAttributeDefinition] = Field(default_factory=list)

# En UpdateAppSetting:
useProductVariants: bool | None = None
variantAttributes: list[VariantAttributeDefinition] | None = None
```

**Frontend (`packages/kardex_business/lib/src/domain/models/app_settings/app_setting_model.dart`):**
- Clase inmutable `VariantAttributeDefinition` (`name`, `values`, `fromJson`, `toJson`, `copyWith`).
- Campos `useProductVariants` (`bool`, default `false`) y `variantAttributes` (`List<VariantAttributeDefinition>`, default `const []`) en `AppSettingModel` y `UpdateAppSetting`.
- Exponer en `AppSettingsPolicy`:
  - `bool get useProductVariants`
  - `List<VariantAttributeDefinition> get variantAttributes`

### 1.2. Presets Sugeridos en UI (No hardcodeados en BD)
Al activar `useProductVariants` por primera vez (si `variantAttributes` está vacío), la UI ofrece cargar un preset con 1 clic:
- **Ropa:**
  - `Talla`: `["XS", "S", "M", "L", "XL", "XXL"]`
  - `Color`: `["Negro", "Blanco", "Azul", "Rojo", "Gris", "Beige"]`
- **Calzado:**
  - `Número`: `["35", "36", "37", "38", "39", "40", "41", "42", "43", "44"]`
  - `Color`: `["Negro", "Café", "Blanco", "Azul"]`
- **General / Personalizado:** lista vacía lista para agregar atributos propios (ej. `Capacidad`, `Sabor`, `Presentación`).

### 1.3. Comportamiento al Desactivar `useProductVariants`
Igual que `useExtraPrices`:
- **No se elimina ni modifica ningún documento en MongoDB.**
- Al intentar pasar `useProductVariants` de `true` a `false`, la UI muestra un diálogo de confirmación explicando que:
  1. No se podrán crear nuevos productos con variantes ni abrir el selector matricial.
  2. Los productos hijos existentes siguen siendo productos reales y conservan su stock, kárdex e historial fiscal intactos.
  3. Los productos padre quedan ocultos de la venta (siguen sin poder facturarse).

---

## 2. Modelo de Producto (`BaseProduct` y proyecciones)

### 2.1. Campos nuevos en `BaseProduct` (`product_model.py` / `product_model.dart`)

```python
class BaseProduct(BaseModel):
    # ... campos existentes ...
    isVariantParent: bool = False
    parentId: str | None = None
    variantAxes: list[str] = Field(default_factory=list)
    variantAttributes: dict[str, str] = Field(default_factory=dict)
```

En `UpdateProduct`:
```python
    # isVariantParent y parentId son INMUTABLES tras la creación (no se exponen en UpdateProduct)
    variantAxes: list[str] | None = None
    variantAttributes: dict[str, str] | None = None
```

### 2.2. Proyección en Sucursal (`ProductInDbInBranch`)

```python
class ProductInDbInBranch(BaseProduct):
    id: str
    isDeleted: bool = False
    createdAt: int
    updatedAt: int | None = None
    account: ProductAccountInDb
    saleProfile: ProductSaleProfileInDb
    children: list["ProductInDbInBranch"] = Field(default_factory=list)
```

> **Nota sobre `ProductInDbInBranch`:** cuando `isVariantParent == True` y la consulta se hace con `includeChildren=True`, el backend puebla `children` con los hijos activos de ese padre (cada uno ya con su propio `account` y `saleProfile` de la sucursal actual). En productos simples o cuando `includeChildren=False`, `children` es `[]`.

### 2.3. DTOs para Creación y Gestión en Lote

```python
class VariantChildInput(BaseModel):
    code: str = ""
    altCode: str = ""
    variantAttributes: dict[str, str]  # Ej: {"Talla": "M", "Color": "Azul"}
    image: str = ""                    # Opcional; si vacío hereda imagen del padre en UI
    isActive: bool = True
    # Opcional: si se crea con inventario inicial (flujo CreateProductWithData / Lite)
    initialQuantity: int = 0
    initialCost: int = 0
    initialPrice: int = 0


class CreateProductWithVariantsRequest(BaseModel):
    parent: CreateProduct              # Debe venir con isVariantParent=True y variantAxes (1..2)
    variants: list[VariantChildInput]  # Mínimo 1 variante
    branchId: str | None = None        # Si se proveen precios/stock iniciales
    defaultSalePrice1: int | None = None  # Precio base opcional a aplicar a todos los hijos


class AddVariantsToParentRequest(BaseModel):
    variants: list[VariantChildInput]
    branchId: str | None = None
    copyPricesFromSiblingId: str | None = None


class BulkUpdateVariantPricesRequest(BaseModel):
    branchId: str
    salePrice1: int | None = None
    salePrice2: int | None = None
    salePrice3: int | None = None
    salePrice4: int | None = None
    salePrice5: int | None = None
    salePrice6: int | None = None
    onlyVariantIds: list[str] | None = None  # None = aplica a TODOS los hijos del padre
```

---

## 3. Ejemplos de Documentos en MongoDB

### 3.1. Producto Padre (2 ejes: Talla × Color)
```json
{
  "_id": "p_polo_01",
  "name": "Camisa Polo Clásica",
  "name2": "",
  "code": "POLO01",
  "altCode": "",
  "brandName": "Lacoste",
  "categoryName": "Camisas",
  "unitName": "Unidad",
  "productType": "item",
  "isActive": true,
  "isVariantParent": true,
  "parentId": null,
  "variantAxes": ["Talla", "Color"],
  "variantAttributes": {}
}
```

### 3.2. Producto Hijo (celda M / Azul)
```json
{
  "_id": "p_polo_01_m_azul",
  "name": "Camisa Polo Clásica - M / Azul",
  "name2": "",
  "code": "POLO01-M-AZU",
  "altCode": "7501234567890",
  "brandName": "Lacoste",
  "categoryName": "Camisas",
  "unitName": "Unidad",
  "productType": "item",
  "isActive": true,
  "isVariantParent": false,
  "parentId": "p_polo_01",
  "variantAxes": [],
  "variantAttributes": {
    "Talla": "M",
    "Color": "Azul"
  }
}
```

### 3.3. Producto Padre (1 eje: Sabor)
```json
{
  "_id": "p_prot_01",
  "name": "Proteína Whey 2lb",
  "code": "WHEY2LB",
  "isVariantParent": true,
  "parentId": null,
  "variantAxes": ["Sabor"],
  "variantAttributes": {}
}
```

---

## 4. `ProductVariantPolicy` (Reglas de Negocio Puras)

Ubicación obligatoria según la regla transversal de `Policy Object`:
- **Backend:** `kardex-server/packages/kardex-business/src/kardex/core/policies/products/product_variant_policy.py`
- **Frontend:** `kardex_app_front/packages/kardex_business/lib/src/core/policies/products/product_variant_policy.dart`

### 4.1. Invariantes que valida la Policy

| Regla | Descripción |
| :--- | :--- |
| **Sin jerarquía multinivel** | `isVariantParent == True` y `parentId is not None` está **prohibido**. |
| **Solo `ProductType.item`** | Servicios (`service`) y no inventariables (`non_inventory`) no pueden tener `isVariantParent=True` ni `parentId`. |
| **Ejes válidos en Padre** | Si `isVariantParent == True`: `1 <= len(variantAxes) <= 2`, nombres no vacíos, trimmeados y sin duplicados (case-insensitive). `variantAttributes` debe estar vacío. |
| **Atributos válidos en Hijo** | Si `parentId is not None`: `variantAttributes` debe contener exactamente las claves definidas en `parent.variantAxes`, con valores no vacíos. `variantAxes` debe estar vacío. |
| **Sin combinaciones duplicadas** | Dentro de un mismo `parentId`, no pueden existir dos hijos activos con el mismo par normalizado de `variantAttributes`. |
| **Padre no transaccional** | Un producto con `isVariantParent == True` **no puede** entrar en `Invoice`, `Order`, `PurchaseEntry`, `EntryDoc`, `ExitDoc`, `Transfer`, `AdjustEntry`, `AdjustExit`, `CreditNote` ni `Devolution`. |
| **Generación de nombre de hijo** | `build_variant_name(parent_name, variant_axes, variant_attributes)` → `"Camisa Polo - M / Azul"` (respeta el orden de `variant_axes`). |
| **Generación de código sugerido** | `build_variant_code(parent_code, variant_axes, variant_attributes)` → `"POLO01-M-AZU"` (slug ASCII en mayúsculas, truncado a 3–4 chars por atributo, editable por el usuario). |
| **Cálculo de stock consolidado** | `compute_parent_total_stock(children)` → suma de `child.account.quantity` de hijos activos (`isActive && !isDeleted`). |
| **Rango de precios del padre** | `compute_parent_price_range(children, price_level)` → `(minPrice, maxPrice)` para mostrar en catálogo/POS (ej. `L 350.00` si todos valen igual, o `L 350.00 - L 420.00` si difieren). |

---

## 5. Herencia y Sincronización Padre → Hijos

Cuando el usuario edita datos compartidos del **Padre** (desde `EditProductDialog`), el backend propaga opcionalmente los campos maestros a todos sus hijos:
- **Se propagan siempre:** `categoryName`, `brandName`, `unitName`, `taxCategory`, `customTaxRate`, `fiscalProps`, `hasIva`.
- **Se propagan si cambian:** si cambia `parent.name`, se recalcula el prefijo del `name` de cada hijo usando `build_variant_name(...)`.
- **No se sobrescriben:** `code`, `altCode`, `variantAttributes`, `account` (stock) y `saleProfile` (precios) de cada hijo permanecen independientes salvo acción explícita (*Edición masiva de precios*).
- **Archivado/Eliminación del Padre:** si se desactiva (`isActive = false`) o elimina lógicamente (`isDeleted = true`) un Padre, se desactivan/eliminan en cascada sus Hijos (validando primero que ninguno tenga restricciones bloqueantes si aplica).

---

## 6. Compatibilidad con `main`, `lite` y Facturación Fiscal

- **Facturación Fiscal (Honduras SAR / El Salvador DTE):** al facturar un hijo, `SaleItem` recibe su `productId`, `name` (*"Camisa Polo - M / Azul"*), `code`, `taxCategory` y precio. **No requiere ningún cambio en `HondurasSarProvider`, `FiscalPolicy` ni templates PDF/Ticket.**
- **Edición `lite`:**
  - En `lite`, `ProductInventoryEditorScreen` puede editar stock y precios por variante usando la misma matriz o tabla de hijos.
  - La implementación se desarrolla primero en **`main`** y se sincroniza a **`lite`** en Fase 3 respetando las invariantes de `wiki/ramas_main_vs_lite.md`.
