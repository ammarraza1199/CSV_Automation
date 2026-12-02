"""
MongoDB connection manager and Beanie ODM initializer for GENQUANTAA CSV Copilot.
Supports local MongoDB and MongoDB Atlas clusters.
"""
from __future__ import annotations

import asyncio
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from beanie import init_beanie

# Compatibility patch: Beanie 2.2 checks callable(database.client.append_metadata).
# Motor's __getattr__ returns an AsyncIOMotorDatabase which implements __call__ (raising a TypeError).
# Providing a no-op method on AsyncIOMotorClient avoids the TypeError.
if not hasattr(AsyncIOMotorClient, "append_metadata"):
    AsyncIOMotorClient.append_metadata = lambda self, metadata: None

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_mongo_client: Optional[AsyncIOMotorClient] = None
_mongo_db: Optional[AsyncIOMotorDatabase] = None


def get_mongo_client() -> AsyncIOMotorClient:
    """Returns the singleton Motor async MongoDB client."""
    global _mongo_client
    if _mongo_client is None:
        logger.info("Initializing AsyncIOMotorClient", url=settings.MONGODB_URL.split("@")[-1])
        _mongo_client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000,
            uuidRepresentation="standard",
        )
    return _mongo_client


def get_mongo_db() -> AsyncIOMotorDatabase:
    """Returns the primary MongoDB database instance."""
    global _mongo_db
    if _mongo_db is None:
        client = get_mongo_client()
        try:
            _mongo_db = client.get_default_database()
        except Exception:
            _mongo_db = None
        if _mongo_db is None or _mongo_db.name in ("test", "admin"):
            _mongo_db = client[settings.MONGODB_DB_NAME]
    return _mongo_db


async def init_beanie_db() -> None:
    """Initializes Beanie ODM with all registered MongoDB documents."""
    from app.models.mongo_documents import ALL_MONGO_DOCUMENTS
    db = get_mongo_db()
    logger.info("Initializing Beanie ODM with MongoDB collections", database=db.name)
    await init_beanie(database=db, document_models=ALL_MONGO_DOCUMENTS)
    logger.info("Beanie ODM successfully initialized with all models")


async def check_mongo_health() -> dict[str, str | bool]:
    """Tests connection to MongoDB and returns status."""
    try:
        client = get_mongo_client()
        res = await client.admin.command("ping")
        server_info = await client.server_info()
        return {
            "status": "connected" if res.get("ok") == 1 else "unreachable",
            "version": server_info.get("version", "unknown"),
            "connected": True,
        }
    except Exception as exc:
        logger.error("MongoDB health check failed", error=str(exc))
        return {
            "status": "error",
            "error": str(exc),
            "connected": False,
        }


async def close_mongo_connection() -> None:
    """Closes the Motor MongoDB client connection."""
    global _mongo_client, _mongo_db
    if _mongo_client is not None:
        _mongo_client.close()
        _mongo_client = None
        _mongo_db = None
        logger.info("MongoDB client connection closed")
