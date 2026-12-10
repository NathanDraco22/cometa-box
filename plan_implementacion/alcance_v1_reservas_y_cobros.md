# Alcance V1 — Reservas, Abonos y Anulación

## 1. Propósito

Este documento fija la regla de negocio acordada para el V1 y corrige la lectura
de las fases 2–5 en tres puntos:

1. **La cita es un calendario**, no una venta. El `reason` es libre y el vínculo
   con la factura es opcional.
2. **Reservar es facturar y abonar**: se crea la factura y un recibo por el
   abono, con el monto libre que cobre recepción.
3. **Un recibo pertenece a una sola factura.** Se elimina el recibo
   multi-factura.

No introduce entidades nuevas. Corrige el contrato del recibo y completa la
anulación de factura para que revierta los abonos y registre la salida de caja
correspondiente.

---

## 2. Decisiones de negocio

| # | Decisión | Consecuencia |
| :--- | :--- | :--- |
| 1 | Cita = calendario de recordatorios | `reason` libre; `invoiceId` opcional; sin catálogo de servicios, horarios ni recursos |
| 2 | Reservar siempre factura y abona | La UI encadena factura + recibo; el abono es obligatorio |
| 3 | El abono es de monto libre | Recepción escribe cuánto se abona; lo limita el saldo de la factura |
| 4 | Un recibo = una factura | `invoiceId` + `amountApplied` planos; sin `appliedInvoices` |
| 5 | Anular factura cancela sus recibos | Los recibos quedan cancelados y fuera de reportes |
| 6 | Salida de caja solo por efectivo | Tarjeta, transferencia y cheque no generan `CashMovement` |
| 7 | No-show retiene el abono | La cita se marca `no_show`; la factura no se anula |
| 8 | `branchId` explícito | Se envía en body/query; el header `X-Branch` solo valida |
| 9 | Comisiones futuras | `SaleItem.staffId` se agrega desde ahora |

---

## 3. Modelo de documentos

### 3.1. Cita

Sin cambios de estructura. `Appointment.reason` sigue siendo obligatorio y
libre; `Appointment.invoiceId` sigue siendo opcional y solo sirve para el
recordatorio. No se agregan `serviceId`, `resourceId` ni horarios.

### 3.2. Recibo (regla 1:1, contrato estable)

Se mantiene `appliedInvoices` en el contrato para no romper OpenAPI ni Dart,
pero la regla es estricta:

- Exactamente una factura por recibo (`len(appliedInvoices) == 1`).
- `amountApplied == total`.
- La factura debe estar `completed` y tener `paymentType: "credit"`.
- `clientId` y `branchId` deben coincidir con la factura.
- Los **recibos mixtos** siguen siendo uno por tramo, todos sobre la misma
  factura.

El paso a campos planos (`invoiceId`, `invoiceDocNumber`, `amountApplied`) queda
como cambio de contrato posterior; la validación ya garantiza el
comportamiento.

### 3.3. Factura

- `appointmentId` sigue opcional.
- `amountPaid` se deriva de los recibos activos; al anular se reinicia a 0.
- `SaleItem` agrega `staffId: str | None = None` en
  `repos/v1/common/models/sale_item.py` y su espejo Dart.

---

## 4. Flujos

### 4.1. Reservar

1. Crear la factura (líneas de servicio/producto) con
   `paymentType: "credit"` y completarla. Es la única modalidad que acepta
   abonos; el resto queda liquidado al completar.
2. Registrar un recibo por el abono sobre esa única factura, con
   `amountApplied = total = abono` y el método de pago usado.
3. Crear o actualizar la cita con `invoiceId` para el recordatorio.

Los tres pasos son documentos independientes; no se exige una transacción
única. Si el abono falla, queda una factura sin abono, recuperable.

### 4.2. Cobrar saldo

Un segundo recibo sobre la misma factura, por el saldo restante. El recibo
valida `amountApplied <= invoice.totalRemaining`.

### 4.3. Anular factura

Pipeline `core/invoices/pipeline/build_pipeline.py` (`build_cancel_invoice_pipeline`):

1. `LoadInvoiceForCancelStep`: valida que exista y no esté cancelada.
2. **Nuevo `CancelInvoiceReceiptsStep`**:
   - Carga los recibos activos por `invoiceId`.
   - Los no mixtos revierten `invoice.amountPaid`; los mixtos solo se marcan
     cancelados (su importe ya estaba en `amountPaid`).
   - Marca cada recibo como cancelado (`isDeleted`, `cancelledAt`,
     `cancelledBy`, `cancellationReason`).
   - Si `paymentMethod == "cash"`, acumula el monto para la salida de caja.
3. `RestoreStockStep`: restaura stock de los ítems `item`.
4. **Nuevo `RegisterRefundCashMovementStep`**:
   - Si hubo porción en efectivo, crea un `CashMovement` `out` con
     `amount = porción efectivo`, `reason = "Anulación factura {docNumber}"`,
     `createdBy = usuario que anula`, `branchId = invoice.branchId` y
     `docNumber` (`MOV-`) vía `CounterManager`.
   - Si solo hubo tarjeta/transferencia/cheque, no crea movimiento.
5. `MarkInvoiceCancelledStep`: `status = "cancelled"`, `amountPaid = 0`,
   `financialStatus = "pending"`, `paidAt = None`, `cancelledAt`,
   `cancellationReason`.
6. `UnlinkAppointmentStep` y `BuildCancelInvoiceResultStep`.

Idempotencia: si la factura ya está `cancelled`, el pipeline no vuelve a
revertir ni a crear movimientos.

### 4.4. Anular recibo directo

Misma regla de caja en `build_cancel_receipt_pipeline`:

1. `LoadReceiptForCancelStep` (no cancelado, no mixto).
2. `RevertInvoicesPaymentStep`: revierte `amountApplied` en su factura.
3. **Nuevo `RegisterRefundCashMovementStep`** si el recibo es en efectivo.
4. `MarkReceiptCancelledStep`.

Un recibo mixto no se cancela directo: se cancela junto con su factura
(`RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY`).

### 4.5. No-show

La cita pasa a `no_show`. No se anula la factura: el abono se conserva y la
factura queda como esté (`partiallyPaid` si el abono no cubrió el total).

> Punto abierto: si más adelante se quiere que la factura de un no-show salga
> de los pendientes, se agrega una acción `retener` que la cierre sin devolver
> el abono.

---

## 5. Regla de caja

| Método del recibo | ¿Movimiento de caja? |
| :--- | :--- |
| `cash` | Sí, `out` por `amountApplied` |
| `card` | No |
| `transfer` | No |
| `check` | No |
| `other` | No |
| Mixto | Solo por los tramos `cash` |

Si la factura se pagó directamente al completarse (sin recibo), la devolución
en efectivo se calcula desde `invoice.paymentType` y `invoice.mixedPayments`.

---

## 6. Cambios por capa

### 6.1. Package Python

| Archivo / área | Cambio | Estado |
| :--- | :--- | :--- |
| `repos/v1/receipts/models/receipt_model.py` | Mantener `appliedInvoices`; el contrato no cambia | Hecho |
| `repos/v1/receipts/receipts_repository.py` | Validar `paymentType == "credit"` antes de aplicar el abono | Hecho |
| `services/mongo_collections/v1/receipts_collection.py` | Sin cambio de índice por ahora | Hecho |
| `core/receipts/pipeline/steps/*` | Steps de factura única + salida de caja | Hecho |
| `core/receipts/pipeline/build_pipeline.py` | Insertar `RegisterReceiptRefundCashMovementStep` | Hecho |
| `core/invoices/pipeline/steps/receipt_steps.py` | `CancelInvoiceReceiptsStep` y `RegisterInvoiceRefundCashMovementStep` | Hecho |
| `core/invoices/pipeline/build_pipeline.py` | Nueva secuencia de anulación | Hecho |
| `core/invoices/pipeline/steps/mark_cancelled_step.py` | Reiniciar `amountPaid`, `financialStatus`, `paidAt` | Hecho |
| `core/policies/receipts/receipt_payment_policy.py` | Exactamente una factura y `amountApplied == total` | Hecho |
| `core/cancellations/approve_invoice_cancellation.py` | Reutiliza la nueva anulación | Hecho |
| `core/cancellations/approve_receipt_cancellation.py` | Salida de caja en la aprobación | Hecho |
| `core/policies/invoices/invoice_payment_policy.py` | Tasa del tenant, no la del cliente | Pendiente |
| `core/policies/invoices/mixed_payment_policy.py` | Validar cada tramo con referencia/moneda/tasa | Pendiente |
| `repos/v1/common/models/sale_item.py` | `staffId` | Pendiente |

### 6.2. Backend

- `backend/app/api/v1/invoices/invoices_router.py`: `POST /{id}/cancel` exige
  `require_admin_user` (consistente con la Fase 5).
- `backend/app/api/v1/receipts/receipts_router.py`: el `cancel` ya exige admin;
  verificar que el recibo cancelado no aparezca en reportes.
- `backend/app/api/v1/devolutions/devolutions_router.py`: `POST /{id}/complete`
  exige `require_admin_user` (hallazgo de auditoría, menor).
- `branchId` explícito:
  - Creación: requerido en body, o derivado del usuario si se omite; si el
    header `X-Branch` viene y no coincide, responder `BRANCH_MISMATCH`.
  - Listados y reportes: `branchId` en query; si falta, filtrar por la sucursal
    del usuario o responder `BRANCH_REQUIRED`.
  - Aplicar a facturas, recibos, devoluciones, movimientos de caja, citas y
    solicitudes.

### 6.3. Package Dart

- `domain/models/receipt_model/receipt_model.dart`: factura única.
- `data/invoices_data_source.dart`: `branchId` en `getProductSales`,
  `getInvoicesByProduct`, `getProductSalesTotal` y
  `getPendingInvoicesByClient`.
- `domain/models/common/sale_item_model.dart` (o equivalente): `staffId`.
- `core/errors/error_messages.dart`: agregar
  `CANCELLATION_REQUEST_NOT_FOUND` y los códigos `*_PIPELINE_*` que se
  muestran al usuario.
- `test/openapi_contract_test.dart`: incluir `/api/v1/branches`,
  `/api/v1/product-movements`, `/api/v1/invoice-cancellation-requests` y
  `/api/v1/receipt-cancellation-requests`.
- Rutas Dart inexistentes: eliminar `getBranchByKeyword` y
  `getProductMovementById`, o implementar los endpoints. Para V1 se eliminan.

### 6.4. Contrato

- La regla 1:1 no cambia el contrato: `appliedInvoices` se conserva y se valida
  en la policy. `backend/openapi.json` se regenerará cuando lleguen `staffId` y
  `branchId`.
- Actualizar `AGENTS.md` §8 (Facturación, Recibos, Transacciones) y `README.md`
  (Facturación, Recibos) para reflejar la regla `credit` y la anulación con
  caja.

---

## 7. Errores

| Código | Uso |
| :--- | :--- |
| `INVOICE_NOT_ON_CREDIT` | La factura no es `credit`; las de contado no aceptan abonos |
| `INVOICE_HAS_ACTIVE_RECEIPTS` | Deja de bloquear la anulación; se conserva solo si se decide exigir anulación previa de recibos en algún flujo |
| `RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY` | Se mantiene |
| `RECEIPT_PAYMENT_INVALID` | El recibo no aplica a exactamente una factura o el monto no coincide |
| `RECEIPT_INVOICE_NOT_FOUND` | Factura inexistente o no completada |

Todos deben existir en `defaultErrorMessages` del cliente.

---

## 8. Fuera de alcance

- Ledger de saldo a favor, gift cards y paquetes.
- `serviceId`, catálogo de servicios ligado a la cita, horarios, recursos y
  disponibilidad.
- Portal público de auto-reserva, WhatsApp y lista de espera.
- Taller/vehículo, presupuesto y orden de trabajo.
- Reporte de comisiones (solo se deja `staffId`).

---

## 9. Criterios de aceptación

### Package Python

- [x] Un recibo con `amountApplied != total` es rechazado.
- [x] Un recibo con más de una factura es rechazado.
- [x] Un recibo sobre una factura que no es `credit` es rechazado con
      `INVOICE_NOT_ON_CREDIT`.
- [x] Un recibo cuya factura no pertenece al cliente es rechazado.
- [x] Anular una factura con dos recibos (uno efectivo, uno tarjeta) cancela
      ambos, deja `amountPaid = 0` y crea un solo `CashMovement out` por el
      efectivo.
- [x] Anular una factura sin recibos en efectivo no crea movimiento de caja.
- [x] Anular dos veces la misma factura no duplica movimientos.
- [ ] La tasa de cambio usada es la de `AppSettings`, no la del request.
- [ ] `SaleItem.staffId` se persiste y se devuelve.

### Backend

- [ ] `POST /invoices/{id}/cancel` exige admin.
- [ ] `POST /devolutions/{id}/complete` exige admin.
- [ ] `branchId` ausente en creación responde con error de dominio, no guarda
      en `ORIGIN_BRANCH` silenciosamente.
- [ ] Reportes filtran por `branchId`.

### Dart

- [ ] `dart analyze` y `dart test` limpios.
- [ ] Modelo de recibo y contrato OpenAPI coinciden.
- [ ] Test de contrato cubre branches, product-movements y solicitudes de
      anulación.
- [ ] Todos los códigos del backend tienen mensaje.

---

## 10. Orden de implementación

1. **Recibo 1:1** — *hecho como validación*: la policy exige exactamente una
   factura y `amountApplied == total`; el contrato no cambió.
2. **Anulación de factura** — *hecho*: cancela recibos, caja por efectivo y
   reset de saldos.
3. **Cancelación directa de recibo** — *hecho*: misma regla de caja, también en
   la aprobación de solicitudes.
4. **Tasa de cambio** del tenant en facturas y recibos — *pendiente*.
5. **`staffId`** en líneas de venta (Python y Dart) — *pendiente*.
6. **`branchId` explícito** en creación, listados y reportes — *pendiente*.
7. **Errores, contrato y rutas rotas** de Dart — *pendiente*.
8. **Devolución huérfana** (menor, mismo flujo de facturación) — *pendiente*.

Cada paso cierra con sus tests de dominio, backend y Dart antes de pasar al
siguiente.
