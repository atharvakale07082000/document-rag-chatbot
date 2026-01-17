"""
Text Chunking Service
Splits text into overlapping chunks with metadata.
"""
import logging
from typing import List, Tuple
from app.models.document import DocumentChunk, DocumentMetadata

logger = logging.getLogger(__name__)

# Chunking parameters
DEFAULT_CHUNK_SIZE = 1000  # characters
DEFAULT_CHUNK_OVERLAP = 200  # characters


def chunk_text(
    text: str,
    document_id: str,
    base_metadata: DocumentMetadata,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    start_index: int = 0
) -> List[DocumentChunk]:
    """
    Split text into overlapping chunks.
    
    Args:
        text: Text to chunk
        document_id: Parent document ID
        base_metadata: Base metadata to include in chunks
        chunk_size: Target chunk size in characters
        chunk_overlap: Overlap between chunks
        start_index: Starting chunk index (for multi-section documents)
        
    Returns:
        List of DocumentChunk objects
    """
    if not text or not text.strip():
        return []
    
    chunks = []
    text = text.strip()
    
    # If text is smaller than chunk size, return as single chunk
    if len(text) <= chunk_size:
        chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=start_index,
            content=text,
            metadata=DocumentMetadata(
                page_number=base_metadata.page_number,
                slide_number=base_metadata.slide_number,
                sheet_name=base_metadata.sheet_name,
                row_range=base_metadata.row_range,
                source_type=base_metadata.source_type,
                char_start=0,
                char_end=len(text)
            )
        )
        return [chunk]
    
    # Split into chunks with overlap
    start = 0
    chunk_index = start_index
    
    while start < len(text):
        # Find chunk end
        end = start + chunk_size
        
        # If not at end of text, try to break at sentence/word boundary
        if end < len(text):
            # Look for sentence boundary
            for boundary in ['. ', '.\n', '! ', '!\n', '? ', '?\n', '\n\n']:
                boundary_pos = text.rfind(boundary, start, end)
                if boundary_pos > start:
                    end = boundary_pos + len(boundary)
                    break
            else:
                # Fall back to word boundary
                space_pos = text.rfind(' ', start, end)
                if space_pos > start:
                    end = space_pos + 1
        
        # Create chunk
        chunk_text = text[start:end].strip()
        if chunk_text:
            chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk_index,
                content=chunk_text,
                metadata=DocumentMetadata(
                    page_number=base_metadata.page_number,
                    slide_number=base_metadata.slide_number,
                    sheet_name=base_metadata.sheet_name,
                    row_range=base_metadata.row_range,
                    source_type=base_metadata.source_type,
                    char_start=start,
                    char_end=end
                )
            )
            chunks.append(chunk)
            chunk_index += 1
        
        # Move start with overlap
        start = end - chunk_overlap
        if start <= chunks[-1].metadata.char_start if chunks else 0:
            # Prevent infinite loop
            start = end
    
    logger.debug(f"Created {len(chunks)} chunks from text of length {len(text)}")
    return chunks


def chunk_document_sections(
    sections: List[Tuple[str, DocumentMetadata]],
    document_id: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
) -> List[DocumentChunk]:
    """
    Chunk multiple document sections.
    
    Args:
        sections: List of (text, metadata) tuples from parser
        document_id: Parent document ID
        chunk_size: Target chunk size
        chunk_overlap: Overlap between chunks
        
    Returns:
        List of all DocumentChunk objects
    """
    all_chunks = []
    current_index = 0
    
    for text, metadata in sections:
        chunks = chunk_text(
            text=text,
            document_id=document_id,
            base_metadata=metadata,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            start_index=current_index
        )
        all_chunks.extend(chunks)
        current_index += len(chunks)
    
    logger.info(f"Document {document_id}: created {len(all_chunks)} total chunks from {len(sections)} sections")
    return all_chunks
