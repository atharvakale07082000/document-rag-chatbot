"""
Upload Router
Document upload endpoints.
"""
import logging
import asyncio
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from app.utils.security import validate_upload, get_file_extension
from app.services.ingestion import (
    save_uploaded_file,
    create_document_record,
    process_document,
)
from app.models.document import DocumentUploadResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["upload"])


from app.auth.dependencies import get_current_user
from app.db.models import UserModel
from fastapi import Depends

@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session_id: str = Form(...),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Upload a document for processing.
    
    The document will be validated, stored, and processed asynchronously.
    Processing includes text extraction, chunking, and embedding generation.
    
    Args:
        file: The document file to upload
        session_id: User session identifier
        
    Returns:
        DocumentUploadResponse with document ID and status
    """
    # Validate file
    valid, error, file_size = await validate_upload(file)
    if not valid:
        raise HTTPException(status_code=400, detail=error)
    
    try:
        # Save file to storage
        file_path = await save_uploaded_file(file, session_id)
        
        # Get file type
        file_type = get_file_extension(file.filename)
        
        # Create document record
        document = await create_document_record(
            filename=file.filename,
            file_type=file_type,
            file_size=file_size,
            file_path=file_path,
            session_id=session_id
        )
        
        # Process document in background
        background_tasks.add_task(process_document, document.id, file_path)
        
        logger.info(f"Document upload initiated: {document.id}")
        
        return DocumentUploadResponse(
            id=document.id,
            filename=file.filename,
            status="processing",
            message="Document uploaded successfully. Processing started."
        )
        
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
