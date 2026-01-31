"""
MongoDB Database Connection
Async MongoDB client using Motor.
"""
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import IndexModel, ASCENDING, DESCENDING
from app.config import get_settings

logger = logging.getLogger(__name__)

# Global database client
_client: AsyncIOMotorClient = None
_database = None


async def connect_db() -> None:
    """Connect to MongoDB."""
    global _client, _database
    settings = get_settings()
    
    logger.info(f"Connecting to MongoDB at {settings.mongodb_uri}")
    _client = AsyncIOMotorClient(settings.mongodb_uri)
    _database = _client[settings.mongodb_db_name]
    
    # Test connection
    await _client.admin.command("ping")
    logger.info("Successfully connected to MongoDB")
    
    # Create indexes
    await create_indexes()


async def disconnect_db() -> None:
    """Disconnect from MongoDB."""
    global _client
    if _client:
        await _client.close()
        logger.info("Disconnected from MongoDB")


async def create_indexes() -> None:
    """Create database indexes."""
    global _database
    
    # Documents collection indexes
    documents = _database.documents
    await documents.create_indexes([
        IndexModel([("session_id", ASCENDING)]),
        IndexModel([("status", ASCENDING)]),
        IndexModel([("created_at", DESCENDING)]),
    ])
    
    # Document chunks collection indexes
    chunks = _database.document_chunks
    await chunks.create_indexes([
        IndexModel([("document_id", ASCENDING)]),
        IndexModel([("embedding_id", ASCENDING)]),
    ])
    
    # Conversations collection indexes
    conversations = _database.conversations
    await conversations.create_indexes([
        IndexModel([("session_id", ASCENDING)]),
        IndexModel([("user_id", ASCENDING)]),
        IndexModel([("created_at", DESCENDING)]),
    ])
    
    # Users collection indexes
    users = _database.users
    await users.create_indexes([
        IndexModel([("email", ASCENDING)], unique=True),
    ])
    
    # Chat messages collection indexes
    messages = _database.chat_messages
    await messages.create_indexes([
        IndexModel([("conversation_id", ASCENDING)]),
        IndexModel([("created_at", ASCENDING)]),
    ])
    
    logger.info("Database indexes created")


def get_database():
    """Get the database instance."""
    global _database
    if _database is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _database


def get_collection(name: str):
    """Get a collection by name."""
    return get_database()[name]
