import os

from appointment_business.services import MongoService


async def init_services() -> None:
    """Initialize infrastructure services required by the application."""
    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URL")
    if mongo_uri:
        await MongoService().init_service()


async def close_services() -> None:
    await MongoService().close()
