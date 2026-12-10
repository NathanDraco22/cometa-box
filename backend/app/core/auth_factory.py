import os
from typing import cast

from onion_auth import (
    ApiKeysController,
    ApiKeysDataSourceProtocol,
    AuthController,
    CoreSettingsRepositoryProtocol,
    CounterManager,
    UsersRepositoryProtocol,
)

from appointment_business.core.tenant import current_database
from appointment_business.repos.v1.api_keys import ApiKeysDataSource
from appointment_business.repos.v1.core_settings import CoreSettingsRepository
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.repos.v1.users import UsersRepository

_auth_controller: AuthController | None = None
_api_keys_controller: ApiKeysController | None = None
_counter_manager: CounterManager | None = None


def get_jwt_secret() -> str | None:
    """Lee el secreto JWT en tiempo de ejecución (después de ``load_dotenv``)."""
    return os.getenv("JWT_SECRET")


def get_service_public_key_path() -> str | None:
    """Ruta de la llave pública del Service Manager (EdDSA)."""
    return os.getenv("SERVICE_PUBLIC_KEY_PATH")


def get_counter_manager() -> CounterManager:
    global _counter_manager
    if _counter_manager is None:
        _counter_manager = CounterManager(CountersRepository.get_instance())
    return _counter_manager


def get_auth_controller() -> AuthController:
    global _auth_controller
    if _auth_controller is None:
        _auth_controller = AuthController(
            users_repo=cast(
                UsersRepositoryProtocol, UsersRepository.get_instance()
            ),
            core_settings_repo=cast(
                CoreSettingsRepositoryProtocol,
                CoreSettingsRepository.get_instance(),
            ),
            counter_manager=get_counter_manager(),
            tenant_resolver=lambda: current_database(),
            jwt_secret=get_jwt_secret(),
            service_public_key_path=get_service_public_key_path(),
        )
    return _auth_controller


def get_api_keys_controller() -> ApiKeysController:
    global _api_keys_controller
    if _api_keys_controller is None:
        _api_keys_controller = ApiKeysController(
            data_source=cast(ApiKeysDataSourceProtocol, ApiKeysDataSource()),
            counter_manager=get_counter_manager(),
            tenant_resolver=lambda: current_database(),
            key_prefix="appt",
        )
    return _api_keys_controller
