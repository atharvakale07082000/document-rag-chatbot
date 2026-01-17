"""
Document Ingestion Pipeline
Orchestrates document processing from upload to embedding storage.
"""
import os
import logging
import uuid
import aiofiles
from pathlib import Path
from datetime import datetime
from typing import Optional
from fastapi import UploadFile

from app.config import get_settings
from app.models.document import Document, DocumentStatus, DocumentChunk
from app.db.mongodb import get_collection
from app.services.parsers import parse_document
from app.services.chunker import chunk_document_sections
from app.services.embeddings import generate_embeddings_batch
from app.services.vector_store import add_chunks

logger = logging.getLogger(__name__)


async def save_uploaded_file(file: UploadFile, session_id: str) -> str:
    """
    Save uploaded file to storage.
    
    Args:
        file: Uploaded file
        session_id: User session ID
        
    Returns:
        Path to saved file
    """
    settings = get_settings()
    
    # Create session directory
    session_dir = Path(settings.storage_dir) / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    file_ext = Path(file.filename).suffix
    unique_name = f"{uuid.uuid4().hex}{file_ext}"
    file_path = session_dir / unique_name
    
    # Save file
    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)
    
    logger.info(f"Saved file {file.filename} to {file_path}")
    return str(file_path)


async def create_document_record(
    filename: str,
    file_type: str,
    file_size: int,
    file_path: str,
    session_id: str
) -> Document:
    """
    Create document record in MongoDB.
    
    Args:
        filename: Original filename
        file_type: File extension
        file_size: File size in bytes
        file_path: Storage path
        session_id: User session
        
    Returns:
        Created Document object
    """
    documents = get_collection("documents")
    
    doc = Document(
        filename=filename,
        file_type=file_type,
        file_size=file_size,
        file_path=file_path,
        session_id=session_id,
        status=DocumentStatus.UPLOADING
    )
    
    result = await documents.insert_one(doc.model_dump(exclude={'id'}))
    doc.id = str(result.inserted_id)
    
    logger.info(f"Created document record: {doc.id}")
    return doc


async def update_document_status(
    document_id: str,
    status: DocumentStatus,
    chunk_count: int = 0,
    error_message: Optional[str] = None
) -> None:
    """Update document processing status."""
    from bson import ObjectId
    documents = get_collection("documents")
    
    update = {
        "status": status.value,
        "updated_at": datetime.utcnow()
    }
    if chunk_count:
        update["chunk_count"] = chunk_count
    if error_message:
        update["error_message"] = error_message
    
    await documents.update_one(
        {"_id": ObjectId(document_id)},
        {"$set": update}
    )


async def save_chunks(chunks: list[DocumentChunk], embedding_ids: list[str]) -> None:
    """Save chunk metadata to MongoDB."""
    from bson import ObjectId
    chunk_collection = get_collection("document_chunks")
    
    docs = []
    for chunk, emb_id in zip(chunks, embedding_ids):
        doc = chunk.model_dump(exclude={'id'})
        doc['embedding_id'] = emb_id
        docs.append(doc)
    
    if docs:
        await chunk_collection.insert_many(docs)
        logger.info(f"Saved {len(docs)} chunks to MongoDB")


async def process_document(document_id: str, file_path: str) -> None:
    """
    Process a document: parse, chunk, embed, and store.
    
    Args:
        document_id: Document ID in MongoDB
        file_path: Path to document file
    """
    try:
        # Update status to processing
        await update_document_status(document_id, DocumentStatus.PROCESSING)
        
        # Parse document
        logger.info(f"Parsing document {document_id}")
        sections = parse_document(file_path)
        
        if not sections:
            await update_document_status(
                document_id, 
                DocumentStatus.FAILED,
                error_message="No text content extracted"
            )
            return
        
        # Chunk document
        logger.info(f"Chunking document {document_id}")
        chunks = chunk_document_sections(sections, document_id)
        
        if not chunks:
            await update_document_status(
                document_id,
                DocumentStatus.FAILED,
                error_message="No chunks created"
            )
            return
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(chunks)} chunks")
        texts = [chunk.content for chunk in chunks]
        embeddings = generate_embeddings_batch(texts)
        
        # Store in vector DB
        logger.info(f"Storing chunks in vector DB")
        embedding_ids = add_chunks(chunks, embeddings)
        
        # Save chunks to MongoDB
        await save_chunks(chunks, embedding_ids)
        
        # Update status to ready
        await update_document_status(
            document_id,
            DocumentStatus.READY,
            chunk_count=len(chunks)
        )
        
        logger.info(f"Document {document_id} processing complete: {len(chunks)} chunks")
        
    except Exception as e:
        logger.error(f"Error processing document {document_id}: {e}")
        await update_document_status(
            document_id,
            DocumentStatus.FAILED,
            error_message=str(e)
        )
        raise
