import os

from appointment_business.services import MongoService

_mongo_initialized = False


def is_mongo_initialized() -> bool:
    return _mongo_initialized


async def init_services() -> None:
    """Initialize infrastructure services required by the application."""
    global _mongo_initialized
    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
    if mongo_uri:
        await MongoService().init_service()
        _mongo_initialized = True
    else:
        _mongo_initialized = False


async def close_services() -> None:
    global _mongo_initialized
    _mongo_initialized = False
    await MongoService().close()
