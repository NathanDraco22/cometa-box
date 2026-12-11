# onion-auth

Paquete Python reusable para autenticación en FastAPI + arquitectura Onion, con:

- **IDs secuenciales con `CounterManager`** (`"0001"`, `"0002"`, `"0003"`...) en lugar de UUIDs.
- **Hashing Argon2** (`SysPasswordHasher`).
- **JWT HS256** de sesión y refresh (`TokenManager`).
- **Verificación EdDSA opcional** para tokens de licencia/servicio (`super_token_verify` + `GET /servin-status`).
- **Router y Controller desacoplados** mediante `Protocol`.

## Instalación

```bash
# Desde tu proyecto backend (editable)
uv add --editable ../okf_tec/packages/python/onion-auth
```

## Uso rápido

```python
from fastapi import FastAPI
from onion_auth import AuthController, CounterManager, SysPasswordHasher, create_auth_router

counter_manager = CounterManager(CountersRepository.get_instance())

# Al crear un usuario en tu repositorio:
user_id = await counter_manager.next_user_id()  # "0001", "0002", ...
hashed_password = SysPasswordHasher.hash_password(raw_password)

# Cableado de AuthController + Router
auth_controller = AuthController(
    users_repo=UsersRepository.get_instance(),
    core_settings_repo=CoreSettingsRepository.get_instance(),
    counter_manager=counter_manager,
    tenant_resolver=lambda: current_tenant_or_none(),
)

app = FastAPI()
app.include_router(
    create_auth_router(auth_controller, prefix="/api/v1/auths")
)
```

## Endpoints expuestos

- `POST /login` — Autenticación por `id` (`"0001"`), `username`, `email` o `phone` + `password`. El JWT incluye `"userId": "0001"` (el ID generado por `CounterManager`).
- `POST /refresh-token` — Valida el refresh token y emite un nuevo par `token` / `refreshToken`.
- `POST /check-user` — Verifica el estado del usuario (`"active"`, `"unactive"`, `"deleted"`).
- `GET /servin-status` — Opcional (`include_servin_status=True`), verifica el token firmado con EdDSA (`service_public_key.pem`).

## Dos tokens EdDSA (licencia / activación)

`TokenManager.super_token_verify` verifica **cualquier** JWT EdDSA con la
pública del Service Manager. En el flujo de activación se usan dos tokens con
propósitos distintos:

| Token | Payload | `exp` | Uso |
|---|---|---|---|
| **id_token** | `{ sub, origin, exp }` | Obligatorio | Autoriza la llamada del Service Manager para un Servin concreto. |
| **content_token** | `{ name, nickname, ownerName, isMultiBranch, isUsingExpirationDate, isActive, price, telegramChatId? }` | No tiene | Configuración/licencia firmada del tenant. |

Reglas:

- Ambos se firman con la **misma** privada y se verifican con la **misma**
  pública (`SERVICE_PUBLIC_KEY_PATH` o `app/config/service_public_key.pem`).
- El `content_token` no expira por diseño.
- `id_token`: validar además `origin == "Service Manager"` y `sub` no vacío.
- `content_token`: validar que `nickname` coincida con el header `X-Servin`.

Ver el patrón completo:
[Activación de un Servin](../../../backend/python_fastapi/patterns/servin_activation.md)
y [Multi-tenant DB per tenant](../../../backend/python_fastapi/patterns/multi_tenant_db_per_tenant.md).

## API Keys (con `keyHash` SHA-256, `scopes` y `CounterManager`)

```python
from fastapi import Depends
from onion_auth import (
    ApiKeysController,
    create_api_key_dependency,
    create_api_keys_router,
)

api_keys_controller = ApiKeysController(
    data_source=ApiKeysDataSource(),
    counter_manager=counter_manager,
    key_prefix="srm",  # genera srm_live_...
)

# Administración de API Keys (protegida con tu dependencia de admin)
app.include_router(
    create_api_keys_router(
        api_keys_controller,
        prefix="/api/v1/api-keys",
        dependencies=[Depends(require_admin_user)],
    )
)

# Proteger endpoints externos por scope (X-API-KEY o Authorization: Api-Key ...)
require_bi_read = create_api_key_dependency(
    api_keys_controller,
    required_scopes=["bi:read"],
)

@app.get("/api/v1/bi/summary", dependencies=[Depends(require_bi_read)])
async def bi_summary():
    return {"ok": True}
```
