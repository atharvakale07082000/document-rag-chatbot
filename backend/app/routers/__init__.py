"""Routers Package."""
from app.routers.upload import router as upload_router
from app.routers.documents import router as documents_router
from app.routers.chat import router as chat_router
from app.routers.auth import router as auth_router

__all__ = [
    "upload_router",
    "documents_router",
    "chat_router",
    "auth_router",
]
