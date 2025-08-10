from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from config import get_settings

_client: AsyncIOMotorClient | None = None

def get_client() -> AsyncIOMotorClient:
    global _client
    settings = get_settings()
    if _client is None:
        _client = AsyncIOMotorClient(settings.mongodb_url)
    return _client

def get_db() -> AsyncIOMotorDatabase:
    client = get_client()
    return client.whatsapp

def get_messages_collection() -> AsyncIOMotorCollection:
    return get_db().processed_messages
