# Plan Maestro de Implementación — Sistema de Control de Citas y Clientes

## 1. Objetivo y Flujo Operativo

Construir un sistema de control de citas y clientes para un establecimiento, bajo el estándar **OKF (Open Knowledge Format)** y **Arquitectura Onion** (prioridad estricta a **ONION CLI**).

### Día a día del negocio
1. **Recepción por llamada:** Un cliente llama al establecimiento para pedir una cita; un usuario interno crea/vincula al cliente, reserva el horario del profesional asignado (validando que no exista solapamiento) y confirma la cita.
2. **Solicitudes externas (futuro portal web):** Los clientes podrán enviar una solicitud de cita (`AppointmentRequest`) proporcionando únicamente su **nombre**, **teléfono de verificación** y **motivo de la cita**. Un usuario interno revisa la solicitud y la aprueba (convirtiéndola atómicamente en `Client` + `Appointment`) o la rechaza.
3. **Tipos de usuario:**
   - **Usuario que recibe citas (`canReceiveAppointments = true`):** Profesionales/staff (o admins que también atienden) a los que se les pueden agendar citas y que ven su agenda.
   - **Usuario administrador (`role = "admin"`):** Administra citas, solicitudes, clientes, usuarios y API Keys. Puede o no recibir citas según `canReceiveAppointments`.
4. **Notificaciones por Telegram:**
   - Notificaciones individuales al usuario asignado (`telegramChatId`) sobre sus citas.
   - Notificaciones generales a un canal/grupo del establecimiento (`TELEGRAM_GENERAL_CHAT_ID`).

---

## 2. Hoja de Ruta por Etapas

| Etapa | Alcance | Entregables principales |
| :--- | :--- | :--- |
| **Etapa 1 (Actual)** | **Backend FastAPI + Package Dart (`appointment_business`)** | API REST v1 en FastAPI + MongoDB + `onion-auth` + `TelegramService`/`AppNotifier` + `Policy Objects` + `Pipeline-Steps` + `RRULE` (RFC 5545), y paquete Pure Dart con modelos, DataSources, ReactiveRepositories, Domain Blocs y Policies espejo. |
| **Etapa 2** | **App Flutter (Admin y Staff)** | Aplicación Flutter responsive (mobile/tablet/desktop) consumiendo `appointment_business`: login, agenda diaria/semanal con recurrencias, gestión de clientes, usuarios y bandeja de solicitudes. |
| **Etapa 3** | **Portal Web Público de Solicitudes** | Formulario web público para crear `AppointmentRequest` autenticado mediante API Key con scope `requests:create`. |
| **Etapa 4** | **Recordatorios Programados y Reportes** | Scheduler en `app_lifespan.py` para recordatorios automáticos por Telegram (X minutos antes de la cita) y resúmenes operativos diarios. |

---

## 3. Reglas Obligatorias del Estándar OKF

1. **Regla #1 — ONION CLI primero:** Toda estructura base (proyecto, entidades, colecciones MongoDB, modelos Dart, repositorios, cubits de dominio y barrel files) se genera exclusivamente con `onion` CLI. Nunca crear el scaffolding a mano.
2. **Regla #2 — Policy Objects:** Toda decisión de negocio pura (sin I/O, sin FastAPI, sin Flutter, sin MongoDB) se encapsula en clases inmutables dentro de:
   - Backend: `app/core/policies/<dominio>/<nombre>_policy.py`
   - Package Dart: `lib/src/core/policies/<dominio>/<nombre>_policy.dart`
   - Ambos comparten exactamente la misma tabla de decisión y tipos de retorno (`bool`, `Enum`, `T | None`, objeto compuesto inmutable o `PolicyDecision`).
3. **Flujo Onion unidireccional:**
   - Backend: `Router → Controller → Repository → DataSource → Collection → MongoService`
   - Package Dart: `Domain Blocs (Read*/Write* Cubits) → ReactiveRepository → DataSource (HttpService) → API`
4. **Convenciones de persistencia:**
   - **Timestamps:** Enteros Unix en milisegundos (`int` con signo) vía `TimeTools`. No aplicar `gt=0` a fechas de dominio.
   - **Soft Delete:** `isDeleted: bool = False` en todas las entidades; nunca borrado físico (`delete_one`).
   - **Búsqueda:** Campo `searchPrefixes: list[str]` + índice de texto en MongoDB.
   - **Listados:** Respuesta estándar `ListResponse<T>` (`items` + `count`).
   - **Modelos:** Cuatro clases por entidad (`Base`, `Create`, `Update`, `InDb`).

---

## 4. Estructura del Workspace (Etapa 1)

```text
appointment_project/
├── okf-style-imp/                    # Documentación OKF y paquete local onion-auth
├── PLAN_DE_IMPLEMENTACION.md         # Este documento maestro
├── backend/                          # FastAPI + MongoDB (onion project fastapi-init)
│   └── app/
│       ├── main.py
│       ├── app_lifespan.py           # Startup/shutdown (punto listo para scheduler Etapa 4)
│       ├── register_exception_handlers.py
│       ├── api/v1/                   # Routers, Controllers, Schemas
│       ├── config/onion-config.toml  # Auto-gestionado por onion CLI
│       ├── core/
│       │   ├── services_initializer.py
│       │   ├── exceptions/
│       │   ├── policies/             # common, users, appointments, appointment_requests
│       │   ├── appointment_requests/ # Pipeline-Steps: aprobación atómica de solicitud
│       │   └── app_notifier/         # AppNotifier (orquestador de negocio Telegram)
│       ├── middleware/depends/       # JWT auth, require_admin, API Key dependency
│       ├── repos/v1/                 # Repositories, DataSources, Models
│       ├── responses/v1/             # ListResponse
│       ├── services/                 # MongoService, TelegramService, mongo_collections/v1/
│       └── tools/                    # TimeTools, UuidTool, SearchTools, RRuleTools
└── packages/
    └── appointment_business/         # Package Pure Dart (solo bloc, sin Flutter)
        └── lib/
            ├── appointment_business.dart
            ├── appointment_client.dart
            ├── appointment_client_config.dart
            └── src/
                ├── core/policies/    # Mirror de Policy Objects en Dart
                ├── data/             # DataSources (Singleton + HttpService)
                ├── domain/
                │   ├── models/       # Base/Create/Update/InDb
                │   ├── query_params/ # Filtros tipados
                │   ├── repositories/ # ReactiveRepository<T>
                │   └── responses/    # ListResponse<T>
                ├── domain_blocs/     # Read*Cubit / Write*Cubit (onion dart-cubit --reactive)
                ├── services/         # HttpService mixin + excepciones HTTP selladas
                └── tools/            # HttpTool, TokenManager, ReactiveRepository, constantes
```

---

## 5. Modelo de Datos y Entidades (Etapa 1)

### 5.1. `User` (CLI: `user`)
Compatible con `AuthUserProtocol` de `onion-auth` y correlativo vía `CounterManager` (`"0001"`, `"0002"`, ...).

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | Correlativo generado por `CounterManager.next_user_id()` |
| `username` | `str` | Único, usado para login |
| `fullName` | `str` | Nombre completo del usuario |
| `email` | `str \| None` | Opcional, único si existe |
| `phone` | `str \| None` | Opcional |
| `password` | `str` | Hash Argon2 (`SysPasswordHasher`); excluido en respuestas |
| `role` | `Literal["admin", "staff"]` | `admin` administra todo; `staff` gestiona su propia agenda |
| `accessLevel` | `int` | Requerido por `onion-auth` (ej. `100` admin, `10` staff) |
| `canReceiveAppointments` | `bool` | `true` si se le pueden asignar citas (permite admins que también atienden) |
| `telegramChatId` | `str \| None` | Chat ID personal de Telegram para alertas de sus citas |
| `isActive` | `bool` | Estado operativo de la cuenta |
| `searchPrefixes` | `list[str]` | Prefijos para búsqueda |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría y soft delete |

### 5.2. `Client` (CLI: `client`)

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `fullName` | `str` | Nombre completo del cliente |
| `phone` | `str` | Teléfono principal (indexado para búsqueda al recibir llamadas o aprobar solicitudes) |
| `email` | `str \| None` | Opcional |
| `notes` | `str \| None` | Observaciones del cliente |
| `searchPrefixes` | `list[str]` | Prefijos para búsqueda |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría y soft delete |

### 5.3. `Appointment` (CLI: `appointment`)

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `title` | `str \| None` | Título breve opcional |
| `reason` | `str` | Motivo de la cita (heredado de `AppointmentRequest` o ingresado al crear) |
| `serviceType` | `str \| None` | Tipo de servicio / consulta |
| `modality` | `Literal["in_person", "remote"]` | Modalidad de atención (default `"in_person"`) |
| `location` | `str \| None` | Consultorio, dirección o enlace |
| `priority` | `Literal["normal", "urgent"]` | Prioridad (default `"normal"`) |
| `clientId` | `str` | Referencia a `Client` |
| `clientName`, `clientPhone` | `str`, `str` | Snapshot ligero para listados de agenda |
| `assignedUserId` | `str` | Referencia a `User` (debe tener `canReceiveAppointments = true`) |
| `assignedUserName` | `str` | Snapshot ligero del usuario asignado |
| `createdByUserId` | `str` | Usuario que creó la cita |
| `startAt` | `int` | Inicio de la cita en Unix ms |
| `endAt` | `int` | Fin de la cita en Unix ms (`endAt > startAt`) |
| `status` | `Literal["scheduled", "confirmed", "completed", "cancelled", "no_show"]` | Estado del ciclo de vida (default `"scheduled"`) |
| `confirmedAt` | `int \| None` | Timestamp Unix ms al confirmar |
| `cancelledReason` | `str \| None` | Motivo en caso de cancelación |
| `notes` | `str \| None` | Notas generales |
| `internalNotes` | `str \| None` | Notas internas del establecimiento |
| `sourceRequestId` | `str \| None` | Trazabilidad si proviene de un `AppointmentRequest` |
| `rrule` | `str \| None` | Regla de recurrencia **RFC 5545** (ej. `"FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,WE;COUNT=10"`) |
| `recurrenceSeriesId` | `str \| None` | Identificador común de la serie recurrente |
| `recurrenceExceptionDates` | `list[int]` | Lista `EXDATE` en Unix ms para omitir ocurrencias puntuales |
| `isRecurrenceException` | `bool` | `true` si reemplaza/reprograma una ocurrencia específica de una serie |
| `originalStartAt` | `int \| None` | `RECURRENCE-ID` en Unix ms de la ocurrencia original modificada |
| `searchPrefixes` | `list[str]` | Prefijos para búsqueda |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría y soft delete |

**Reglas clave de `Appointment`:**
- **Anti-solapamiento (overlap):** Un mismo `assignedUserId` no puede tener dos citas activas (`isDeleted = false`, `status` en `{"scheduled", "confirmed"}`) que se superpongan (`existing.startAt < new.endAt` y `existing.endAt > new.startAt`).
- **Soporte `RRULE` (RFC 5545):**
  - Validación de sintaxis y expansión de ocurrencias mediante `python-dateutil` (`dateutil.rrule.rrulestr`) encapsulada en `tools/rrule_tools.py`.
  - La detección de solapamientos evalúa tanto citas simples como ocurrencias expandidas de citas recurrentes (respetando `recurrenceExceptionDates`) dentro de una ventana acotada.
  - En consultas por rango (`startFrom`..`startTo`), el endpoint soporta `expandRecurrence=true` para devolver las ocurrencias proyectadas en esa ventana.

### 5.4. `AppointmentRequest` (CLI: `appointment_request`)

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `str` | UUID |
| `requesterName` | `str` | **Nombre de quien solicita** (campo público requerido) |
| `phone` | `str` | **Número de teléfono para verificar** (campo público requerido) |
| `reason` | `str` | **Motivo de la cita** (campo público requerido) |
| `preferredStartAt` | `int \| None` | Fecha/hora sugerida opcional (Unix ms) |
| `preferredUserId` | `str \| None` | Profesional preferido opcional |
| `status` | `Literal["pending", "approved", "rejected", "cancelled"]` | Estado (default `"pending"`) |
| `resolvedAppointmentId` | `str \| None` | ID de la cita creada al aprobar |
| `resolvedClientId` | `str \| None` | ID del cliente vinculado/creado al aprobar |
| `resolvedByUserId` | `str \| None` | Usuario interno que resolvió la solicitud |
| `resolvedAt` | `int \| None` | Timestamp Unix ms de resolución |
| `rejectionReason` | `str \| None` | Motivo en caso de rechazo |
| `searchPrefixes` | `list[str]` | Prefijos para búsqueda |
| `createdAt`, `updatedAt`, `isDeleted` | `int`, `int \| None`, `bool` | Auditoría y soft delete |

### 5.5. Entidades de Infraestructura (`onion-auth`)
- **`Counter`** (`onion repo-mongo counter --version 1`): Contadores atómicos para `CounterManager` (`users`, `api_keys`).
- **`ApiKey`** (`onion repo-mongo api_key --version 1`): Llaves con `keyHash` SHA-256 y `scopes` (ej. `["requests:create"]`) para el futuro portal web.

---

## 6. Arquitectura de Lógica de Negocio

### 6.1. Policy Objects (`core/policies/` en Python y espejo en Dart)
- `common/policy_decision.py` / `policy_decision.dart`: `PolicyDecision(allowed, code, reason)`.
- `users/user_policy.py` / `user_policy.dart`:
  - `can_manage_all_appointments() -> bool`
  - `can_receive_appointments() -> bool`
  - `can_modify_appointment(assigned_user_id) -> PolicyDecision`
- `appointments/appointment_policy.py` / `appointment_policy.dart`:
  - `validate_time_range(start_at, end_at) -> PolicyDecision`
  - `validate_rrule(rrule) -> PolicyDecision`
  - `is_recurring() -> bool` / `is_exception_occurrence() -> bool`
  - `is_active_for_overlap() -> bool`
  - `has_overlap(candidate_start, candidate_end, existing_ranges) -> bool`
  - `can_transition_status(current_status, next_status) -> PolicyDecision`
- `appointment_requests/appointment_request_policy.py` / `appointment_request_policy.dart`:
  - `can_approve() -> PolicyDecision`
  - `can_reject() -> PolicyDecision`

### 6.2. Pipeline-Steps: Aprobación de Solicitud (`core/appointment_requests/`)
Orquestado en una transacción MongoDB (`POST /api/v1/appointment-requests/{id}/approve`):
1. `ValidateRequestStep`: carga la solicitud y verifica `AppointmentRequestPolicy.can_approve()`.
2. `ValidateAssigneeStep`: carga `assignedUserId` y verifica `UserPolicy.can_receive_appointments()`.
3. `ValidateTimeSlotStep`: valida rango (`AppointmentPolicy.validate_time_range`), `RRULE` si aplica, y verifica ausencia de solapamientos dentro de la `session`.
4. `ResolveOrCreateClientStep`: busca `Client` activo por `phone` (o usa `clientId` explícito); si no existe, lo crea con `requesterName` y `phone` dentro de la `session`.
5. `PersistAppointmentStep`: crea la `Appointment` heredando `reason` y guardando `sourceRequestId`.
6. `ApproveRequestStep`: actualiza `AppointmentRequest` a `approved` con referencias de resolución.
7. `BuildResultStep`: construye el resultado tipado (`appointment`, `client`, `request`).
8. **Post-commit:** dispara `AppNotifier` por Telegram (siempre fuera de la transacción).

### 6.3. Seguridad y Endpoints Clave
- `onion-auth`:
  - `/api/v1/auths/login`, `/api/v1/auths/refresh-token`, `/api/v1/auths/check-user`
  - `/api/v1/api-keys` (protegido con `require_admin_user`)
- `POST /api/v1/appointment-requests`: acepta JWT o API Key con scope `requests:create` (listo para el portal web).
- Resto de endpoints (`/api/v1/users`, `/api/v1/clients`, `/api/v1/appointments`, `/api/v1/appointment-requests/*`): protegidos por JWT y reglas de autorización en `UserPolicy`.

### 6.4. Notificaciones Telegram (`TelegramService` + `AppNotifier`)
- `services/telegram_service.py`: Singleton HTTP asíncrono con `httpx.AsyncClient(timeout=2.0)`, fail-safe (no-op sin token/chat_id, captura `httpx.HTTPError` con `logger.warning`, nunca aborta operaciones de negocio).
- `core/app_notifier/app_notifier.py`: Singleton de negocio que formatea mensajes Markdown y notifica:
  - **Al usuario (`user.telegramChatId`):** nueva cita asignada, cita reprogramada, cita cancelada.
  - **Al canal general (`TELEGRAM_GENERAL_CHAT_ID`):** nueva `AppointmentRequest`, cita creada/aprobada, cita cancelada.

---

## 7. Checklist de Ejecución — Etapa 1

### Fase A: Scaffolding Backend (ONION CLI)
- [ ] `onion project fastapi-init backend`
- [ ] `cd backend && uv sync`
- [ ] `uv add pymongo httpx python-dateutil`
- [ ] `uv add --editable ../okf-style-imp/packages/python/onion-auth`
- [ ] `onion crud-mongo user --version 1`
- [ ] `onion crud-mongo client --version 1`
- [ ] `onion crud-mongo appointment --version 1`
- [ ] `onion crud-mongo appointment_request --version 1`
- [ ] `onion repo-mongo counter --version 1`
- [ ] `onion repo-mongo api_key --version 1`
- [ ] Configurar `app/core/services_initializer.py`, `.env.example` y `register_exception_handlers.py`.

### Fase B: Auth, Middleware y Policies (Backend)
- [ ] Cablear `onion-auth` (`AuthController`, `create_auth_router`, `ApiKeysController`, `create_api_keys_router`, `CounterManager`).
- [ ] Crear dependencias en `app/middleware/depends/` (`get_current_user`, `require_admin_user`, `require_public_request_access`).
- [ ] Implementar `app/core/policies/` (`common`, `users`, `appointments`, `appointment_requests`) y `app/tools/rrule_tools.py`.

### Fase C: Dominio, Pipeline y Telegram (Backend)
- [ ] Completar modelos Pydantic, índices MongoDB (únicos, texto por `searchPrefixes`, compuesto `(assignedUserId, startAt, endAt)`), DataSources, Repositories, Controllers y Routers.
- [ ] Implementar Pipeline-Steps de aprobación (`core/appointment_requests/`) + endpoints `/approve` y `/reject`.
- [ ] Implementar `services/telegram_service.py` y `core/app_notifier/app_notifier.py` conectados post-commit.

### Fase D: Package Dart `appointment_business` (ONION CLI)
- [ ] Crear `packages/appointment_business/` como paquete Pure Dart (`bloc`, `http`, `equatable`; sin Flutter).
- [ ] `onion dart-service http` y `onion dart-res`.
- [ ] `onion dart user --reactive`
- [ ] `onion dart client --reactive`
- [ ] `onion dart appointment --reactive`
- [ ] `onion dart appointment_request --reactive`
- [ ] `onion dart-cubit user --output-dir lib/src/domain_blocs --reactive`
- [ ] `onion dart-cubit client --output-dir lib/src/domain_blocs --reactive`
- [ ] `onion dart-cubit appointment --output-dir lib/src/domain_blocs --reactive`
- [ ] `onion dart-cubit appointment_request --output-dir lib/src/domain_blocs --reactive`
- [ ] Implementar `AppointmentClient`, `AppointmentClientConfig`, `AuthDataSource`/`AuthRepository`, modelos completos (incluyendo campos `RRULE`), `QueryParams` tipados, métodos `approveRequest`/`rejectRequest`, espejo de `core/policies/` y regenerar barrels con `onion barrel`.

---

## 8. Verificación y Criterios de Aceptación (Etapa 1)

### Backend (`uv run pytest`)
- [ ] Tests parametrizados de `UserPolicy`, `AppointmentPolicy` (incluyendo `RRULE`, `EXDATE` y solapamientos) y `AppointmentRequestPolicy` sin MongoDB.
- [ ] Tests unitarios del Pipeline-Steps de aprobación (orden, pasos omitidos, abortar ante overlap/usuario inválido, notificación solo post-commit).
- [ ] Tests de `TelegramService` y `AppNotifier` (fail-safe y no-op sin credenciales).
- [ ] Validación de arranque y esquema OpenAPI (`/openapi.json`).

### Package Dart (`dart analyze` + `dart test`)
- [ ] `dart analyze` limpio (0 errores).
- [ ] Tests de serialización `fromJson`/`toJson` de todos los modelos y `ListResponse`.
- [ ] Tests de paridad de Policy Objects en Dart frente a la tabla de decisión del Backend.
- [ ] Tests de `ReactiveRepository` y `Read/Write Cubits` con DataSources fake.
