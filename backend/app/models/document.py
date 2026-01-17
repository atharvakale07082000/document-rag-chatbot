"""
Document Models
Pydantic models for documents and chunks.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class DocumentStatus(str, Enum):
    """Document processing status."""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    """Metadata for a document chunk."""
    page_number: Optional[int] = None
    slide_number: Optional[int] = None
    sheet_name: Optional[str] = None
    row_range: Optional[str] = None
    source_type: str = "text"
    char_start: int = 0
    char_end: int = 0


class DocumentChunk(BaseModel):
    """A chunk of document text with metadata."""
    id: Optional[str] = None
    document_id: str
    chunk_index: int
    content: str
    metadata: DocumentMetadata
    embedding_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Document(BaseModel):
    """Uploaded document model."""
    id: Optional[str] = None
    filename: str
    file_type: str
    file_size: int
    file_path: str
    status: DocumentStatus = DocumentStatus.UPLOADING
    chunk_count: int = 0
    error_message: Optional[str] = None
    session_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


class DocumentUploadResponse(BaseModel):
    """Response after document upload."""
    id: str
    filename: str
    status: str
    message: str


class DocumentListResponse(BaseModel):
    """Response for listing documents."""
    documents: List[Document]
    total: int
