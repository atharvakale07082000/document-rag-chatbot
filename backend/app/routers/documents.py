"""
Documents Router
Document management endpoints.
"""
import logging
import os
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from bson import ObjectId
from bson.errors import InvalidId
from app.db.mongodb import get_collection
from app.models.document import Document, DocumentListResponse, DocumentStatus
from app.services.vector_store import delete_document_chunks

logger = logging.getLogger(__name__)
router = APIRouter(tags=["documents"])


from app.auth.dependencies import get_current_user
from app.db.models import UserModel
from fastapi import Depends

@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    session_id: str = Query(..., description="Session ID to filter documents"),
    status: Optional[str] = Query(None, description="Filter by status"),
    current_user: UserModel = Depends(get_current_user)
):
    """
    List all documents for a session.
    
    Args:
        session_id: User session identifier
        status: Optional status filter
        
    Returns:
        List of documents with total count
    """
    documents_col = get_collection("documents")
    
    # Build query
    query = {"session_id": session_id}
    if status:
        query["status"] = status
    
    # Fetch documents
    cursor = documents_col.find(query).sort("created_at", -1)
    docs = []
    
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        docs.append(Document(**doc))
    
    return DocumentListResponse(
        documents=docs,
        total=len(docs)
    )


@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """
    Get a specific document by ID.
    
    Args:
        document_id: Document ID
        
    Returns:
        Document details
    """
    try:
        obj_id = ObjectId(document_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid document ID")
    
    documents_col = get_collection("documents")
    doc = await documents_col.find_one({"_id": obj_id})
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc["id"] = str(doc.pop("_id"))
    return Document(**doc)


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document and its chunks.
    
    Args:
        document_id: Document ID to delete
        
    Returns:
        Deletion confirmation
    """
    try:
        obj_id = ObjectId(document_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid document ID")
    
    documents_col = get_collection("documents")
    chunks_col = get_collection("document_chunks")
    
    # Check document exists
    doc = await documents_col.find_one({"_id": obj_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete from vector store
    deleted_chunks = delete_document_chunks(document_id)
    
    # Delete chunks from MongoDB
    await chunks_col.delete_many({"document_id": document_id})
    
    # Delete document
    await documents_col.delete_one({"_id": obj_id})
    
    # Delete file from storage
    file_path = doc.get("file_path")
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
            logger.info(f"Deleted file {file_path}")
        except Exception as e:
            logger.error(f"Error deleting file {file_path}: {e}")
    
    logger.info(f"Deleted document {document_id} with {deleted_chunks} chunks")
    
    return {
        "message": "Document deleted successfully",
        "document_id": document_id,
        "chunks_deleted": deleted_chunks
    }


@router.get("/documents/{document_id}/status")
async def get_document_status(document_id: str):
    """
    Get processing status of a document.
    
    Args:
        document_id: Document ID
        
    Returns:
        Document status and chunk count
    """
    try:
        obj_id = ObjectId(document_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid document ID")
    
    documents_col = get_collection("documents")
    doc = await documents_col.find_one(
        {"_id": obj_id},
        {"status": 1, "chunk_count": 1, "error_message": 1}
    )
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "document_id": document_id,
        "status": doc.get("status"),
        "chunk_count": doc.get("chunk_count", 0),
        "error_message": doc.get("error_message")
    }
