# Planes de Implementación por Fases

Índice de documentos de diseño e implementación del **Sistema de Control de Citas y Clientes**.

| Fase | Documento | Alcance | Estado |
| :--- | :--- | :--- | :--- |
| **Fase 1** | [PLAN_DE_IMPLEMENTACION.md](../PLAN_DE_IMPLEMENTACION.md) | Core de Citas, Clientes, Usuarios, Solicitudes (`RRULE`), `onion-auth`, Multi-tenant (`X-Servin`), Telegram y Package Dart `appointment_business`. | Implementada |
| **Fase 2** | [fase2_productos_y_facturacion.md](./fase2_productos_y_facturacion.md) | Catálogo ligero de `Product` (`item`, `nonInventory`, `service` con `account` embebido e imágenes), `Invoice` (`draft`/`completed`/`cancelled` + `pending`/`paid`/`partiallyPaid`, `PaymentType` con `mixed` y `PaymentDetail`), `Receipt` (recibos de cobro/abono), `Devolution` (`pending`/`completed`/`cancelled`), configuración en `AppSettings` y espejo en Package Dart. | Implementada |
| **Fase 3** | [fase3_movimientos_de_caja.md](./fase3_movimientos_de_caja.md) | Movimientos de caja ligeros (`CashMovement`: entrada `in` / salida `out`, monto en centavos, razón, totales por rango, soft delete y permisos vía `CashMovementPolicy`) en Package Python, Backend FastAPI y Package Dart. | Implementada |
| **Fase 4** | [fase4_multi_sucursales.md](./fase4_multi_sucursales.md) | Multi-sucursales (`Branch` con contador propio de IDs y `ORIGIN_BRANCH`), `branchId` en cada entidad/documento operativo, header `X-Branch` exigido, descuento directo de stock con `QuantityAttempt`, micro `ProductMovement` (`type: in/out` + `subType`) y soporte en Package Dart. | Implementada |
| **Fase 5** | [fase5_solicitudes_de_anulacion.md](./fase5_solicitudes_de_anulacion.md) | Solicitudes de anulación de facturas (`InvoiceCancellationRequest`) y recibos (`ReceiptCancellationRequest`) con flujo `pending`/`approved`/`rejected`/`cancelled`, reversión atómica de stock (`QuantityAttempt` + `ProductMovement` `type="in"` / `subType="invoice_cancellation"`), saldos y recibos mixtos. | Implementada |
| **Alcance V1** | [alcance_v1_reservas_y_cobros.md](./alcance_v1_reservas_y_cobros.md) | Regla de negocio vigente: la cita es un calendario; reservar es factura + abono de monto libre; un recibo pertenece a una sola factura; anular factura cancela sus recibos y genera salida de caja solo por efectivo. | Acordado |
