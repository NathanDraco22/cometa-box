# 02 — Consultas MongoDB, Índices y Endpoints HTTP

Este documento detalla cómo funcionan las búsquedas (listados paginados con `children`, escaneo exacto de códigos de barras) y todos los endpoints necesarios en `kardex-server`.

---

## 1. Las Dos Reglas de Consulta

El sistema distingue claramente entre **búsqueda/navegación humana** y **escaneo exacto / operación transaccional**:

| Contexto | Filtro base sobre `Products` | ¿Incluye `children`? | Resultado |
| :--- | :--- | :--- | :--- |
| **Listados y búsqueda por texto** (POS buscador, Catálogo, Compras, Transferencias) | `parentId: null` (solo simples + padres) | `includeChildren=true` (cuando `useProductVariants == true`) | Lista limpia sin 20 filas repetidas por modelo; cada padre ya trae sus hijos con `account` y `saleProfile` listos para abrir la matriz en 0 ms. |
| **Escaneo exacto de código de barras** (`code` / `altCode` en POS o buscador rápido) | `isVariantParent: false` (simples + hijos) | `false` | Encuentra directamente el hijo (`POLO01-M-AZU` o EAN `750123...`) y lo agrega al carrito sin abrir la matriz. |
| **Consultas masivas / exportaciones / reportes por SKU** | `isVariantParent: false` | `false` | Solo productos reales con movimiento en kárdex; nunca duplica ni incluye padres vacíos. |
| **Consulta directa de hijos de un padre** | `parentId: <padreId>` | N/A | Devuelve todos los hijos del padre con su `account` y `saleProfile` de la sucursal. |

---

## 2. Pipeline de Agregación MongoDB (`includeChildren`)

En `ProductsCollection` / `ProductsDataSource`, las consultas que ya devuelven `ProductInDbInBranch` hacen `$lookup` hacia `ProductAccounts` y `ProductSaleProfiles` para la `branchId` actual.

Cuando `includeChildren=True` (y el filtro base ya restringió a `parentId: None` con paginación `limit` pequeña, ej. 10–30):

```python
# Después del $match (con parentId: None), $sort, $skip y $limit:
# Solo se ejecuta el $lookup de children sobre los documentos de la página actual (10-30 docs máx.)
{
    "$lookup": {
        "from": "Products",
        "let": {"pid": "$_id"},
        "pipeline": [
            {
                "$match": {
                    "$expr": {"$eq": ["$parentId", "$$pid"]},
                    "isDeleted": False,
                    "isActive": True,  # Opcional: en catálogo admin puede incluir inactivos
                }
            },
            # Lookup de stock en la sucursal actual
            {
                "$lookup": {
                    "from": "ProductAccounts",
                    "let": {"childId": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$productId", "$$childId"]},
                                        {"$eq": ["$branchId", branch_id]},
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "accountArr",
                }
            },
            # Lookup de perfil de venta (precios) en la sucursal actual
            {
                "$lookup": {
                    "from": "ProductSaleProfiles",
                    "let": {"childId": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$productId", "$$childId"]},
                                        {"$eq": ["$branchId", branch_id]},
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "saleProfileArr",
                }
            },
            # Desenvolver account y saleProfile (con fallback default si aún no existe)
            {
                "$addFields": {
                    "account": {"$arrayElemAt": ["$accountArr", 0]},
                    "saleProfile": {"$arrayElemAt": ["$saleProfileArr", 0]},
                }
            },
            {"$project": {"accountArr": 0, "saleProfileArr": 0}},
        ],
        "as": "children",
    }
}
```

### Puntos críticos de rendimiento
1. **Siempre después de `$skip` y `$limit`:** el `$lookup` de `children` solo corre sobre los 10–20 documentos visibles de la página actual, nunca sobre toda la colección.
2. **Solo cuando `includeChildren=True`:** si `useProductVariants == False` o el caller no lo pide, no se agrega esta etapa al pipeline.
3. **Búsqueda por código de hijo desde la barra del POS:**
   - En `sale_terminal`, cuando el usuario presiona `Enter` o escanea (`isSubmitted: true`), el POS ya intenta primero coincidencia exacta por `code` / `altCode`.
   - Esa consulta exacta debe buscar con `isVariantParent: False` (sin filtrar `parentId: None`). Si encuentra un hijo, lo agrega directo al carrito. Si no encuentra coincidencia exacta, cae a la búsqueda por texto normal (`parentId: None`, `includeChildren: True`).

---

## 3. Índices en MongoDB (`ProductsCollection`)

Agregar índice compuesto en `Products` para que el `$lookup` de `children` sea instantáneo (`IXSCAN`):

```python
[
    ("parentId", 1),
    ("isDeleted", 1),
    ("isActive", 1),
]
```

Y mantener los índices existentes de `code`, `altCode` y el índice de texto (`name`, `name2`, `code`, `altCode`, `brandName`, `tags`).

---

## 4. Endpoints HTTP (`/api/v1/products/...`)

### 4.1. Parámetros nuevos en endpoints existentes de listado/búsqueda
En `ProductFilterParams`:
- `includeChildren: bool = False` — adjunta `children` a los padres en `ProductInDbInBranch`.
- `onlyRootProducts: bool = False` (o `excludeVariantChildren: bool = False`) — filtra `parentId: None` para listados agrupados.
- `excludeVariantParents: bool = False` — filtra `isVariantParent: False` para búsquedas estrictamente vendibles/escaneo.
- `parentId: str | None = None` — filtra hijos de un padre específico.

### 4.2. Endpoints nuevos para gestión de variantes

| Método | Ruta | Propósito |
| :--- | :--- | :--- |
| `POST` | `/api/v1/products/with-variants` | Crea atómicamente el **Producto Padre + lista de Hijos** (validando `ProductVariantPolicy`, unicidad de códigos y creando `ProductAccount`/`ProductSaleProfile` iniciales si aplica). Devuelve el padre con sus `children`. |
| `GET` | `/api/v1/products/{parent_id}/variants` | Devuelve los hijos de un padre con `account` y `saleProfile` para `branchId` (útil al recargar detalle o cuando se navega directo por ID). |
| `POST` | `/api/v1/products/{parent_id}/variants` | Agrega nuevas combinaciones (ej. llegó una talla nueva `XXL` o un color nuevo `Verde`) a un padre existente sin recrear las anteriores. |
| `PATCH` | `/api/v1/products/{parent_id}/variants/bulk-prices` | Aplica `salePrice1..6` en lote a todos los hijos del padre (o a un subconjunto `onlyVariantIds`) en la sucursal indicada. |

### 4.3. Validación de Guard en Procesos Transaccionales (`kardex/core/`)
Para blindar la integridad incluso si un cliente antiguo o petición directa intenta usar un padre:
- En `InvoiceRegister`, `OrderRegister`, `PurchaseEntryManager`, `TransferManager`, `AdjustLedger` y `ProductLedger`:
  - Validar `ProductVariantPolicy.ensure_not_variant_parent(product)` → si `product.isVariantParent` es `True`, lanzar `KardexBadRequestException("No se puede operar directamente sobre un producto padre; seleccione una variante.")`.
