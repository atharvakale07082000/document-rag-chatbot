"""
RAG Retrieval Service
Retrieves relevant context for questions.
"""
import logging
from typing import List, Optional, Dict, Any
from app.services.embeddings import generate_query_embedding
from app.services.vector_store import search_similar
from app.config import get_settings

logger = logging.getLogger(__name__)


class RetrievalResult:
    """Result from retrieval."""
    def __init__(
        self,
        context: str,
        sources: List[Dict[str, Any]],
        has_context: bool
    ):
        self.context = context
        self.sources = sources
        self.has_context = has_context


def retrieve_context(
    query: str,
    document_ids: Optional[List[str]] = None,
    top_k: Optional[int] = None
) -> RetrievalResult:
    """
    Retrieve relevant context for a query.
    
    Args:
        query: User question
        document_ids: Optional list of document IDs to search
        top_k: Number of chunks to retrieve
        
    Returns:
        RetrievalResult with context and sources
    """
    settings = get_settings()
    k = top_k or settings.top_k_chunks
    
    # Generate query embedding
    query_embedding = generate_query_embedding(query)
    
    # Search vector store
    results = search_similar(
        query_embedding=query_embedding,
        document_ids=document_ids,
        top_k=k
    )
    
    if not results:
        return RetrievalResult(
            context="",
            sources=[],
            has_context=False
        )
    
    # Build context string
    context_parts = []
    sources = []
    
    for i, result in enumerate(results):
        # Add to context
        source_info = []
        if result['metadata'].get('page_number'):
            source_info.append(f"Page {result['metadata']['page_number']}")
        if result['metadata'].get('slide_number'):
            source_info.append(f"Slide {result['metadata']['slide_number']}")
        if result['metadata'].get('sheet_name'):
            source_info.append(f"Sheet: {result['metadata']['sheet_name']}")
        
        source_label = ', '.join(source_info) if source_info else f"Chunk {i+1}"
        
        context_parts.append(f"[Source: {source_label}]\n{result['content']}")
        
        # Track source
        sources.append({
            "document_id": result['metadata']['document_id'],
            "chunk_id": result['id'],
            "page_number": result['metadata'].get('page_number'),
            "slide_number": result['metadata'].get('slide_number'),
            "relevance_score": result['score']
        })
    
    context = "\n\n---\n\n".join(context_parts)
    
    logger.info(f"Retrieved {len(results)} chunks for query")
    return RetrievalResult(
        context=context,
        sources=sources,
        has_context=True
    )


def get_document_names(document_ids: List[str]) -> Dict[str, str]:
    """Get document names for IDs."""
    # This would be implemented with MongoDB lookup
    # For now, return empty dict - will be populated from MongoDB
    return {}
