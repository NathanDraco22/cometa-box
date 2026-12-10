# appointment_business (Go)

Port experimental del paquete Python `appointment_business` a Go, limitado a
los CRUD de **Appointment** y **Client**.

## Estado

> **Experimental.** No está conectado al backend FastAPI, ni al paquete Dart,
> ni al contrato OpenAPI. No es una tercera implementación de producción: es
> un ejercicio de aprendizaje de Go y una base para evaluar un futuro target
> `go` en ONION CLI.

Lo que **sí** está portado:

- Modelos y reglas de negocio de `Appointment` y `Client`.
- `AppointmentPolicy` (rangos, RRULE, solape, transiciones de estado).
- Tools: tiempo, UUID, prefijos de búsqueda, RRULE.
- Capa Mongo: colecciones, índices, soft delete y `$text`.
- Datasource y repository con la misma separación de capas que Python.

Lo que **no** está:

- HTTP, schemas de request/response y OpenAPI.
- Auth (`onion-auth`), JWT, API keys.
- Multi-tenant HTTP (`X-Servin`).
- Pipeline de aprobación y transacciones.
- AppSettings, Users, CoreSettings, Telegram.

## Requisitos

- Go 1.26+
- MongoDB solo para `cmd/demo` (los tests no lo necesitan).

## Comandos

```bash
go build ./...
go vet ./...
go test ./...
gofmt -l .        # debe salir vacío
```

> `go test -race` requiere cgo y un compilador C. Si no está disponible, usa
> `go test ./...`; los repositorios están protegidos con `sync.Mutex` en los fakes.

## Demo contra Mongo

```bash
MONGO_URL=mongodb://localhost:27017 SERVIN=demo go run ./cmd/demo
```

Crea un cliente, una cita, lista el rango, actualiza las notas y hace soft
delete de ambos. Los índices se crean al arrancar.

## Estructura

```text
opt/                              Option[T] (campo enviado / no enviado)
core/apperrors/                   BusinessRuleError { code, reason }
core/tenant/                      tenant en context.Context
core/policies/common/             Decision
core/policies/appointments/       AppointmentPolicy
tools/                            time, uuid, search, rrule
models/                           Base/Create/Update/InDb + Update*.Fields()
services/mongo/                   cliente, cache por tenant, colecciones, índices
repos/v1/appointments/data/       datasource Mongo
repos/v1/appointments/            repository + tests
repos/v1/clients/data/            datasource Mongo
repos/v1/clients/                 repository + tests
cmd/demo/                         smoke test manual
```

## Decisiones de diseño

### 1. Un `context.Context` reemplaza `contextvars` y `session=`

El tenant viaja en el contexto (`core/tenant`). La sesión de Mongo también:
en Go `mongo.SessionContext` **es** un `context.Context`, así que una
transacción se añade después sin cambiar las firmas de los repositorios.

### 2. `opt.Option[T]` en vez de punteros sueltos

Es el equivalente real de `model_dump(exclude_unset=True)`:

| Intención | Valor |
| --- | --- |
| no tocar el campo | `opt.Unset[T]()` |
| escribir un valor | `opt.Some(v)` |
| escribir `null` | `opt.Some((*string)(nil))` |

`UpdateAppointment.Fields()` construye el `$set` solo con los campos enviados.
Un `omitempty` no sirve: no distingue "no enviado" de `""`/`0`/`false`.

### 3. Structs en vez de `dict[str, Any]`

El datasource decodifica BSON directamente al modelo. No hay `model_validate`
ni diccionarios intermedios.

### 4. Sin singletons ocultos en los repositorios

`appointments.New(ds)` recibe el datasource. El fake de los tests implementa la
interfaz `DataSource` sin tocar Mongo.

### 5. Timestamps como `int64` en milisegundos

`time.Time` no entra al dominio: rompería el contrato de almacenamiento y los
índices.

### 6. El tag `bson` no usa `omitempty`

`model_dump()` en Python escribe `null` explícito; para que los documentos sean
idénticos, un puntero nil debe guardarse como `null`. Las slices se
inicializan a `[]T{}` porque una slice nil también se guardaría como `null`.

## Divergencias deliberadas con Python

1. **Campos obligatorios no vacíos.** `Validate()` rechaza `""` en `reason`,
   `clientId`, etc. Python solo exige que la clave exista. Es el sustituto
   temporal de la capa de parseo HTTP que aquí aún no existe.
2. **No se puede escribir `null` en columnas no nulables.** `UpdateAppointment`
   usa `Option[string]` para `reason`, `clientId`, etc. Python permite
   `{"reason": null}`, lo que deja el documento inválido para la siguiente
   lectura.
3. **`GeneratePrefixes` indexa por runas.** Python corta por caracteres; Go
   corta por bytes si se usa `s[:i]`, produciendo UTF-8 inválido en palabras
   acentuadas. El test `TestGeneratePrefixes` lo cubre.
4. **RRULE distinta implementación.** Python usa `dateutil` (permisivo); Go usa
   `teambition/rrule-go`, más estricto. La paridad de expansión está pendiente
   de un harness de fixtures compartido con `pytest`.

## Mapeo de tipos para el futuro `onion go`

| Python | Go |
| --- | --- |
| `str` | `string` |
| `str \| None` | `*string` |
| `int` | `int64` |
| `float` | `float64` |
| `bool` | `bool` |
| `Literal["a", "b"]` | `type X string` + constantes + `IsValid()` |
| `list[T]` | `[]T` (inicializar a `[]T{}`) |
| `BaseModel` | `struct` con tags `bson` |
| `BaseModelInDb` | struct con `Base` embebido `bson:",inline"` |
| `CreateX = BaseX` | `type CreateX = BaseX` |
| `UpdateX` | struct de `opt.Option[T]` + `Fields()` + `ApplyTo()` |
| `model_dump()` | `bson.Marshal` (sin `omitempty`) |
| `model_dump(exclude_unset=True)` | `UpdateX.Fields()` |
| `BusinessRuleException(code, reason)` | `apperrors.New(code, reason)` |
| `PolicyDecision` | `common.Decision` |
| `contextvars` | `context.Context` |
| `pymongo` | `go.mongodb.org/mongo-driver/v2` |
| `httpx` | `net/http` |
| `dateutil.rrule` | `teambition/rrule-go` |
| `uuid.uuid4()` | `google/uuid` |

## Pendientes

- Tests de integración contra Mongo real (hoy la capa de colecciones solo se
  valida por compilación y por el fake BSON).
- Harness de paridad RRULE/overlap con `pytest`.
- Capa HTTP + generación de OpenAPI.
- Transacciones con `mongo.SessionContext`.
- Target `onion go-crud <entity> --version 1` en ONION CLI.
