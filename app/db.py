from motor.motor_asyncio import AsyncIOMotorClient

from .config import get_settings

settings = get_settings()

client = AsyncIOMotorClient(settings.mongo_uri)
database = client[settings.mongo_db]


def get_db():
    return database

