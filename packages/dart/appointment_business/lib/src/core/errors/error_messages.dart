/// Mensajes de usuario para los códigos de error del backend.
///
/// No se copia el `detail` crudo del servidor: cada código tiene un texto
/// claro y orientado al usuario. `reason`/`detail` quedan solo como fallback.
const Map<String, String> defaultErrorMessages = {
  // Reglas de negocio de citas.
  'APPOINTMENT_OVERLAP': 'Ya existe una cita que se cruza con ese horario.',
  'INVALID_TIME_RANGE':
      'La hora de fin debe ser posterior a la hora de inicio.',
  'INVALID_RRULE': 'La regla de recurrencia no es válida.',
  'INVALID_STATUS_TRANSITION': 'No se puede cambiar la cita a ese estado.',
  'TERMINAL_STATUS':
      'La cita ya está en un estado final y no puede modificarse.',
  'USER_DELETED': 'El usuario seleccionado fue eliminado.',
  'USER_INACTIVE': 'El usuario seleccionado no está activo.',
  'APPOINTMENT_NOT_ASSIGNED': 'Esta cita no está asignada a tu usuario.',
  'REQUEST_NOT_PENDING': 'La solicitud ya fue procesada.',

  // Multi-tenant y activación del Servin.
  'TENANT_REQUIRED': 'No se indicó el establecimiento (header X-Servin).',
  'TENANT_INVALID': 'El identificador del establecimiento no es válido.',
  'TENANT_MISMATCH':
      'La sesión pertenece a otro establecimiento. Vuelve a iniciar sesión.',
  'ACTIVATION_ID_TOKEN_INVALID':
      'La activación no pudo verificarse. Contacta a soporte.',
  'ACTIVATION_CONTENT_TOKEN_INVALID':
      'La configuración de activación no pudo verificarse.',
  'ACTIVATION_TENANT_MISMATCH':
      'La configuración de activación pertenece a otro establecimiento.',
  'CORE_SETTING_NOT_FOUND': 'El establecimiento aún no ha sido activado.',
  'CORE_SETTING_PROVISION_FAILED':
      'No se pudo preparar el establecimiento. Reintenta la activación.',

  // Multi-sucursales.
  'BRANCH_REQUIRED': 'No se indicó la sucursal (header X-Branch).',
  'BRANCH_INVALID': 'El identificador de la sucursal no es válido.',
  'BRANCH_NOT_FOUND': 'No se encontró la sucursal.',
  'BRANCH_MISMATCH':
      'El documento pertenece a una sucursal distinta a la entidad relacionada.',
  'ORIGIN_BRANCH_CANNOT_DELETE':
      'No se puede eliminar la sucursal principal por defecto.',
  'ORIGIN_BRANCH_CANNOT_DEACTIVATE':
      'No se puede desactivar la sucursal principal por defecto.',

  // Reglas de negocio de productos.
  'PRODUCTS_MODULE_DISABLED':
      'El módulo de productos físicos está desactivado.',
  'PRODUCT_NOT_INVENTORY':
      'Solo los productos con inventario permiten ajustar stock.',
  'INSUFFICIENT_STOCK': 'No hay stock suficiente para completar la operación.',

  // Reglas de negocio de facturación.
  'BILLING_MODULE_DISABLED':
      'El módulo de facturación y recibos está desactivado.',
  'INVOICE_NOT_DRAFT':
      'Solo se pueden editar o completar facturas en estado borrador.',
  'INVOICE_EMPTY_ITEMS': 'No se puede completar una factura sin ítems.',
  'INVOICE_ALREADY_CANCELLED': 'La factura ya se encuentra cancelada.',
  'INVOICE_NOT_COMPLETED':
      'Solo se pueden aplicar pagos a facturas completadas.',
  'INVOICE_ALREADY_PAID': 'La factura ya se encuentra pagada en su totalidad.',
  'INVOICE_NOT_ON_CREDIT':
      'Solo las facturas a crédito aceptan abonos; las de contado se liquidan al completar.',
  'PAYMENT_EXCEEDS_REMAINING':
      'El monto aplicado supera el saldo pendiente de la factura.',
  'INVOICE_PAYMENT_INVALID': 'El pago de la factura no es válido. Revisa la referencia, la moneda o el vuelto.',
  'MIXED_PAYMENT_INVALID':
      'Los tramos del pago combinado no cumplen las reglas de validación.',
  'RECEIPT_PAYMENT_INVALID': 'El pago del recibo no es válido. Revisa la referencia, la moneda o el vuelto.',
  'RECEIPT_ALREADY_CANCELLED': 'El recibo ya se encuentra cancelado.',
  'RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY': 'Un recibo de pago combinado solo se cancela al cancelar su factura origen.',

  // Reglas de negocio de solicitudes de anulación.
  'INVOICE_CANCELLATIONS_DISABLED':
      'Las solicitudes de anulación de facturas están desactivadas en AppSettings.',
  'RECEIPT_CANCELLATIONS_DISABLED':
      'Las solicitudes de anulación de recibos están desactivadas en AppSettings.',
  'INVOICE_HAS_ACTIVE_RECEIPTS':
      'La factura tiene recibos de abono activos; anula los recibos antes de anular la factura.',
  'CANCELLATION_REQUEST_ALREADY_PENDING':
      'Ya existe una solicitud de anulación pendiente para este documento.',
  'CANCELLATION_REQUEST_NOT_PENDING':
      'La solicitud de anulación ya fue resuelta o cancelada.',
  'CANCELLATION_REVIEW_FORBIDDEN':
      'Solo un administrador puede aprobar o rechazar solicitudes de anulación.',
  'CANCELLATION_CANCEL_FORBIDDEN':
      'Solo quien creó la solicitud o un administrador puede cancelarla.',

  // Reglas de negocio de movimientos de caja.
  'CASH_MOVEMENT_INVALID_AMOUNT':
      'El monto del movimiento de caja debe ser mayor a cero.',
  'CASH_MOVEMENT_EMPTY_REASON':
      'La razón del movimiento de caja es obligatoria.',
  'CASH_MOVEMENT_AUTH_REQUIRED': 'Se requiere un usuario autenticado para operar sobre el movimiento de caja.',
  'CASH_MOVEMENT_FORBIDDEN': 'Solo el creador del movimiento o un administrador puede modificarlo o anularlo.',

  // Reglas de negocio de cuentas bancarias.
  'BANK_ACCOUNT_REQUIRED':
      'Selecciona una cuenta bancaria para pagos por transferencia o tarjeta.',
  'BANK_ACCOUNT_NOT_FOUND': 'No se encontró la cuenta bancaria.',
  'BANK_ACCOUNT_INACTIVE':
      'La cuenta bancaria seleccionada está inactiva.',
  'BANK_ACCOUNT_INVALID': 'Los datos de la cuenta bancaria no son válidos.',

  // Reglas de negocio de devoluciones.
  'DEVOLUTION_INVOICE_NOT_COMPLETED':
      'Solo se pueden devolver ítems de una factura completada.',
  'DEVOLUTION_EMPTY_ITEMS': 'La devolución debe incluir al menos un ítem.',
  'DEVOLUTION_QTY_EXCEEDS_SOLD':
      'La cantidad a devolver supera la cantidad disponible para devolución.',
  'DEVOLUTION_NOT_PENDING':
      'Solo se pueden completar devoluciones en estado pendiente.',
  'DEVOLUTION_ALREADY_CANCELLED': 'La devolución ya se encuentra cancelada.',

  // Recursos inexistentes.
  'APPOINTMENT_NOT_FOUND': 'No se encontró la cita.',
  'CLIENT_NOT_FOUND': 'No se encontró el cliente.',
  'PRODUCT_NOT_FOUND': 'No se encontró el producto.',
  'INVOICE_NOT_FOUND': 'No se encontró la factura.',
  'RECEIPT_NOT_FOUND': 'No se encontró el recibo.',
  'CASH_MOVEMENT_NOT_FOUND': 'No se encontró el movimiento de caja.',
  'DEVOLUTION_NOT_FOUND': 'No se encontró la devolución.',
  'USER_NOT_FOUND': 'No se encontró el usuario.',
  'ASSIGNED_USER_NOT_FOUND': 'No se encontró el profesional asignado.',
  'ASSIGNED_USER_CANNOT_RECEIVE_APPOINTMENTS':
      'El profesional seleccionado no puede recibir citas.',
  'APPOINTMENT_REQUEST_NOT_FOUND': 'No se encontró la solicitud de cita.',

  // Permisos y aprobación.
  'APPOINTMENT_ASSIGNMENT_NOT_ALLOWED':
      'No tienes permiso para asignar esta cita.',
  'APPROVAL_PIPELINE_CONTEXT_INCOMPLETE':
      'Faltan datos para aprobar la solicitud.',
  'APPROVAL_PIPELINE_RESULT_MISSING':
      'No se pudo completar la aprobación de la solicitud.',

  // Infraestructura.
  'MONGO_CLIENT_NOT_INITIALIZED':
      'El servicio de datos no está disponible. Intenta más tarde.',
  'UNAUTHORIZED': 'Tu sesión expiró o no has iniciado sesión.',
  'FORBIDDEN': 'No tienes permisos para realizar esta acción.',
  'NO_INTERNET':
      'No hay conexión a internet. Revisa tu red e intenta de nuevo.',
  'SERVER_ERROR': 'Ocurrió un error en el servidor. Intenta más tarde.',
  'CLIENT_ERROR': 'La solicitud contiene datos inválidos.',
  'INTERNAL_ERROR': 'Ocurrió un error interno. Intenta más tarde.',
  'UNKNOWN_ERROR': 'Ocurrió un error inesperado.',
  'HTTP_ERROR': 'La solicitud no pudo completarse.',
};
