"""
Chat Models
Pydantic models for conversations and messages.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class MessageRole(str, Enum):
    """Message role in conversation."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatSource(BaseModel):
    """Source citation for a chat response."""
    document_id: str
    document_name: str
    chunk_id: Optional[str] = None
    page_number: Optional[int] = None
    relevance_score: float = 0.0


class ChatMessage(BaseModel):
    """A single chat message."""
    id: Optional[str] = None
    conversation_id: str
    role: MessageRole
    content: str
    sources: List[ChatSource] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


class Conversation(BaseModel):
    """A conversation session."""
    id: Optional[str] = None
    session_id: str
    title: str = "New Conversation"
    document_ids: List[str] = []
    message_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    """Request to chat endpoint."""
    question: str
    session_id: Optional[str] = None
    conversation_id: Optional[str] = None
    document_ids: Optional[List[str]] = None


class ChatResponse(BaseModel):
    """Non-streaming chat response."""
    conversation_id: str
    message_id: str
    content: str
    sources: List[ChatSource] = []


class ConversationListResponse(BaseModel):
    """Response for listing conversations."""
    conversations: List[Conversation]
    total: int
