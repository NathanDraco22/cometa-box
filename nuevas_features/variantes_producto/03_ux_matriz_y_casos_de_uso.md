# 03 — UX del Componente Matriz y Casos de Uso Detallados

Este documento especifica el diseño del componente reutilizable de matriz (1D y 2D) y el flujo paso a paso de todos los casos de uso de la aplicación.

---

## 1. Componente Reutilizable: `VariantMatrixPicker`

Ubicación sugerida en `kardex_app_front`:
`lib/widgets/variants/variant_matrix_picker.dart` (y su diálogo `variant_matrix_dialog.dart`).

### 1.1. Detección automática de ejes (1D vs 2D)

El componente recibe:
- `ProductInDbInBranch parent` (que contiene `variantAxes` y `children`)
- `VariantMatrixMode mode`:
  - `VariantMatrixMode.singleSelect` → **POS / Terminal de Venta / Cotizaciones**
  - `VariantMatrixMode.multiQuantity` → **Compras / Entradas / Transferencias / Ajustes**
- `bool allowOutOfStockSelection` (respeta `negative_stock_policy` en POS; siempre `true` en Compras/Entradas)
- `int activePriceLevel` (para mostrar el precio correspondiente en cada celda si varía)

**Cómo renderiza automáticamente:**
1. **Si `parent.variantAxes.length == 1`** (ej. `["Talla"]` o `["Sabor"]`):
   - Dibuja una **grilla/lista 1D** de tarjetas compactas ordenadas por el orden de los valores.
   - Cada tarjeta muestra:
     - Valor del atributo (ej. `M` o `Vainilla`)
     - Badge de stock actual (verde si > 0, gris/rojo si ≤ 0)
     - Precio (si difiere entre variantes o en modo POS)
     - En `singleSelect`: tap selecciona y devuelve el `ProductInDbInBranch` hijo.
     - En `multiQuantity`: campo numérico compacto (`- [ 0 ] +`) para ingresar cantidad.

2. **Si `parent.variantAxes.length == 2`** (ej. `["Talla", "Color"]`):
   - Dibuja una **matriz 2D estilo PSCloud**:
     - **Filas:** valores únicos del eje 0 (`variantAxes[0]`, ej. `S, M, L, XL`)
     - **Columnas:** valores únicos del eje 1 (`variantAxes[1]`, ej. `Negro, Blanco, Azul`)
     - **Encabezado:** nombre del padre, rango de precio, y stock total consolidado.
     - **Cada celda `(fila, columna)`:**
       - Si **existe el hijo** para esa combinación:
         - En `singleSelect` (POS): botón interactivo mostrando `Stock: X` (y precio si difiere del base). Deshabilitado visualmente si `stock <= 0` y no se permite stock negativo.
         - En `multiQuantity` (Compras/Transferencias): input numérico de cantidad + subtexto `Disp: X`. Incluye fila/columna de totales (`Total unidades a ingresar: 24`).
       - Si **no existe el hijo** para esa combinación (matriz dispersa, ej. no fabrican `XL / Rojo`): celda vacía/deshabilitada (`—`).

### 1.2. Responsividad (Desktop/Web vs Móvil)
- **Desktop / Tablet:** tabla matricial con scroll horizontal si hay muchas columnas (> 6) y primera columna fija (sticky).
- **Móvil:**
  - En 1 eje: lista vertical de tarjetas.
  - En 2 ejes: selector de chips arriba para el eje 1 (ej. elegir `Color: Negro | Blanco | Azul`) y debajo la lista 1D de tallas (`S, M, L, XL`) con stock y botón/cantidad. Así nunca se rompe en pantallas angostas.

---

## 2. Casos de Uso End-to-End

### CU-01: Activar y Configurar Variantes en Ajustes (`AppSettingsScreen`)
1. El administrador abre **Configuración → Ajustes Generales**.
2. Activa el switch **"Habilitar Variantes de Producto"** (`useProductVariants = true`).
3. Si `variantAttributes` está vacío, aparece un diálogo rápido: *"¿Deseas cargar un preset inicial?"* (`Ropa (Talla × Color)`, `Calzado (Número × Color)`, `Empezar vacío`).
4. Desde el tile **"Atributos de Variantes"** puede:
   - Agregar un nuevo atributo (ej. `Material` o `Capacidad`).
   - Agregar/eliminar/reordenar valores sugeridos (chips).
   - Eliminar un atributo (solo afecta sugerencias futuras; no toca productos ya creados).
5. Si intenta **desactivar** `useProductVariants` cuando ya existen productos con variantes, se muestra un diálogo de confirmación (patrón `extra_prices_disable_confirmation_dialog.dart`).

### CU-02: Crear Producto con Variantes (Alta Matricial)
1. En **Catálogo de Productos → Crear Producto** (`CreateProductDialog`), si `useProductVariants == true` y `productType == ProductType.item`, aparece el switch **"Producto con variantes"**.
2. El usuario llena los datos del padre: Nombre (*"Camisa Polo Clásica"*), Código base (`POLO01`), Categoría, Marca, Unidad, Impuesto, Foto.
3. Enciende **"Producto con variantes"**:
   - Selecciona 1 o 2 atributos desde los presets de `AppSettings` (ej. `Talla` y `Color`).
   - Marca los valores que aplican (ej. Tallas `S, M, L` y Colores `Negro, Blanco`). Puede escribir valores nuevos al vuelo si no están en el preset.
   - Se genera la **tabla/matriz de vista previa** con las 6 combinaciones:
     - Permite **desmarcar** combinaciones que no existen (ej. no hay `S / Blanco`).
     - Muestra el **código sugerido** (`POLO01-S-NEG`, `POLO01-M-NEG`, ...) editable manualmente o escaneable con `BarcodeScannerIconButton` para pegar el código de barras real de cada prenda.
     - Permite definir un **precio de venta base** opcional que se aplica a todas las variantes al crearlas.
4. Al pulsar **Guardar**, se invoca `POST /api/v1/products/with-variants`. El backend crea Padre + Hijos atómicamente y el listado se actualiza mostrando el nuevo modelo agrupado.

### CU-03: Agregar Más Variantes a un Producto Existente
1. Meses después llega la misma *"Camisa Polo Clásica"* en talla `XXL` o en color `Verde`.
2. Desde el detalle o menú del padre en Catálogo, el usuario abre **"Gestionar Variantes" → "Agregar combinaciones"**.
3. El formulario muestra los ejes bloqueados (`Talla`, `Color`), marca en gris las combinaciones ya existentes y permite agregar las nuevas.
4. Se invoca `POST /api/v1/products/{parentId}/variants`, heredando datos maestros (y opcionalmente precios de un hermano).

### CU-04: Edición Masiva de Precios
1. El usuario abre el editor de precios de un **Producto Padre**.
2. Puede:
   - **Aplicar precio a todas las variantes** (actualiza `salePrice1..6` de todos los hijos en la sucursal vía `PATCH /api/v1/products/{parentId}/variants/bulk-prices`).
   - **Ajustar excepciones puntuales** (ej. marcar solo `XXL` y ponerle un precio superior).

### CU-05: Venta en Terminal POS (`sale_terminal`) — Búsqueda por Texto
1. El cajero escribe `"Camisa Polo"` en el buscador del POS.
2. El POS consulta con `onlyRootProducts=true` e `includeChildren=true`.
3. Aparece una sola fila: **"Camisa Polo Clásica"** con badge `6 variantes` y `Stock total: 42`.
4. El cajero toca esa fila → **sin nueva petición HTTP** (porque `children` ya vino en la respuesta), se abre `VariantMatrixDialog(mode: singleSelect)`.
5. El cajero toca la celda **`M / Azul`** → se cierra el diálogo y se agrega el hijo `"Camisa Polo Clásica - M / Azul"` al carrito (respetando `allowPriceLevelChange`, condiciones de precio, impuesto y stock negativo).
6. En el ticket térmico y factura PDF aparece la línea normal: `1 x Camisa Polo Clásica - M / Azul`.

### CU-06: Venta en Terminal POS — Escaneo de Código de Barras
1. El cajero escanea la etiqueta de la prenda (`7501234567890` o `POLO01-M-AZU`) con pistola USB o `mobile_scanner`.
2. El POS ejecuta búsqueda exacta por `code` / `altCode` con `excludeVariantParents=true` (incluye hijos).
3. Encuentra directamente el hijo `"Camisa Polo Clásica - M / Azul"` y **lo agrega al carrito al instante sin abrir la matriz**.

### CU-07: Compras (`purchase_entries`) y Entradas de Inventario
1. El encargado de compras busca `"Camisa Polo"` en el formulario de compra.
2. Al seleccionar el padre, se abre `VariantMatrixDialog(mode: multiQuantity)`.
3. Captura la curva de tallas en la cuadrícula (ej. `S/Negro: 2`, `M/Negro: 5`, `L/Negro: 5`, `M/Azul: 4`) y el costo unitario común (editable por línea después si varía).
4. Al confirmar, se insertan 4 líneas normales en la compra (una por cada hijo con cantidad > 0). Al aprobar la compra, cada hijo actualiza su `ProductAccount` y `ProductLedger` normalmente.

### CU-08: Transferencias entre Sucursales (`transfers`)
1. Mismo flujo que Compras: al elegir `"Camisa Polo"` se abre `VariantMatrixDialog(mode: multiQuantity)` mostrando el stock disponible en la sucursal origen en cada celda.
2. El usuario ingresa cuántas unidades de cada talla/color envía a la sucursal destino.
3. Al confirmar, se insertan las líneas de cada hijo en la transferencia.

### CU-09: Devoluciones, Notas de Crédito y Cambios de Talla
- Como cada factura registra el `productId` del hijo (`M / Azul`), una devolución o nota de crédito devuelve exactamente el stock a la talla `M / Azul` sin lógica especial.
- Si un cliente viene a cambiar talla `M` por `L`: se hace la nota de crédito/devolución de `M` y la venta de `L`.

### CU-10: Reportes
- **Reportes actuales (por SKU):** siguen funcionando sin cambios y muestran ventas/stock por variante exacta.
- **Reporte consolidado (Fase 3):** agrupación opcional por `parentId` para ver ventas totales por modelo (*"Camisa Polo: 120 unidades"*) y desglose por atributo (*"Talla M: 45%, Talla L: 30%"*).

---

## 3. Casos Borde y Reglas de Seguridad

| Caso borde | Comportamiento esperado |
| :--- | :--- |
| **Todos los hijos sin stock (`totalStock == 0`)** | En POS aparece el padre con badge `Sin stock`. Al abrir la matriz, las celdas están deshabilitadas (salvo que `negative_stock_policy` permita vender sin stock). |
| **Un hijo está inactivo (`isActive == false`)** | No aparece en el POS ni en Compras; en el Catálogo admin sí puede verse atenuado para reactivarlo. |
| **Cambio de `productType` en un padre o hijo** | Bloqueado mientras tenga variantes activas o pertenezca a un padre. |
| **Eliminación de un hijo con movimientos en kárdex** | Soft-delete (`isDeleted = true`) o desactivación (`isActive = false`), preservando integridad histórica en facturas y kárdex. |
| **Unidades extra (`extraUnits`) / UID / Lote** | Se pueden combinar con variantes si el negocio los usa, pero por defecto en ropa las variantes usan unidad base (`Unidad`). Si un hijo usa `trackUniqueIdInSale`, aplica la regla existente de UID. |
| **Paginación con `includeChildren=true`** | Limitar `includeChildren` a consultas paginadas (`limit > 0` y `limit <= 50`). Si `limit == 0`, ignorar `includeChildren` para proteger memoria/latencia. |
