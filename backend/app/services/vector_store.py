"""
Vector Store Service
ChromaDB operations for embedding storage and retrieval.
"""
import logging
from typing import List, Optional, Dict, Any
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import get_settings
from app.models.document import DocumentChunk

logger = logging.getLogger(__name__)

# Global ChromaDB client
_chroma_client: chromadb.PersistentClient = None
_collection: chromadb.Collection = None

COLLECTION_NAME = "document_chunks"


def get_chroma_client() -> chromadb.PersistentClient:
    """Get or create ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        settings = get_settings()
        _chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        logger.info(f"ChromaDB client initialized at {settings.chroma_persist_dir}")
    return _chroma_client


def get_collection() -> chromadb.Collection:
    """Get or create the document chunks collection."""
    global _collection
    if _collection is None:
        client = get_chroma_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"ChromaDB collection '{COLLECTION_NAME}' ready with {_collection.count()} documents")
    return _collection


def add_chunks(
    chunks: List[DocumentChunk],
    embeddings: List[List[float]]
) -> List[str]:
    """
    Add document chunks with embeddings to vector store.
    
    Args:
        chunks: List of document chunks
        embeddings: Corresponding embedding vectors
        
    Returns:
        List of embedding IDs
    """
    collection = get_collection()
    
    # Prepare data for ChromaDB
    ids = []
    documents = []
    metadatas = []
    
    for i, chunk in enumerate(chunks):
        chunk_id = f"{chunk.document_id}_{chunk.chunk_index}"
        ids.append(chunk_id)
        documents.append(chunk.content)
        metadatas.append({
            "document_id": chunk.document_id,
            "chunk_index": chunk.chunk_index,
            "page_number": chunk.metadata.page_number or 0,
            "slide_number": chunk.metadata.slide_number or 0,
            "sheet_name": chunk.metadata.sheet_name or "",
            "source_type": chunk.metadata.source_type,
        })
    
    # Add to collection
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas
    )
    
    logger.info(f"Added {len(ids)} chunks to vector store")
    return ids


def search_similar(
    query_embedding: List[float],
    document_ids: Optional[List[str]] = None,
    top_k: int = 5
) -> List[Dict[str, Any]]:
    """
    Search for similar chunks.
    
    Args:
        query_embedding: Query embedding vector
        document_ids: Optional list of document IDs to filter by
        top_k: Number of results to return
        
    Returns:
        List of results with id, content, metadata, and score
    """
    collection = get_collection()
    
    # Build where filter
    where = None
    if document_ids:
        where = {"document_id": {"$in": document_ids}}
    
    # Query
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"]
    )
    
    # Format results
    formatted = []
    if results['ids'] and results['ids'][0]:
        for i, chunk_id in enumerate(results['ids'][0]):
            formatted.append({
                "id": chunk_id,
                "content": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "distance": results['distances'][0][i],
                "score": 1 - results['distances'][0][i]  # Convert distance to similarity
            })
    
    logger.debug(f"Found {len(formatted)} similar chunks")
    return formatted


def delete_document_chunks(document_id: str) -> int:
    """
    Delete all chunks for a document.
    
    Args:
        document_id: Document ID to delete chunks for
        
    Returns:
        Number of chunks deleted
    """
    collection = get_collection()
    
    # Get all chunk IDs for this document
    results = collection.get(
        where={"document_id": document_id},
        include=[]
    )
    
    if results['ids']:
        collection.delete(ids=results['ids'])
        logger.info(f"Deleted {len(results['ids'])} chunks for document {document_id}")
        return len(results['ids'])
    
    return 0


def get_collection_stats() -> Dict[str, Any]:
    """Get collection statistics."""
    collection = get_collection()
    return {
        "name": collection.name,
        "count": collection.count()
    }
