"""
Embedding Service
Generate embeddings using Google Gemini.
"""
import logging
from typing import List
import google.generativeai as genai
from app.config import get_settings

logger = logging.getLogger(__name__)

# Initialize on first use
_client_initialized = False


def _ensure_client():
    """Ensure Gemini client is initialized."""
    global _client_initialized
    if not _client_initialized:
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        _client_initialized = True
        logger.info("Gemini client initialized")


def generate_embedding(text: str) -> List[float]:
    """
    Generate embedding for a single text.
    
    Args:
        text: Text to embed
        
    Returns:
        List of floats representing the embedding vector
    """
    _ensure_client()
    settings = get_settings()
    
    try:
        result = genai.embed_content(
            model=f"models/{settings.embedding_model}",
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        raise


def generate_embeddings_batch(texts: List[str], batch_size: int = 100) -> List[List[float]]:
    """
    Generate embeddings for multiple texts.
    
    Args:
        texts: List of texts to embed
        batch_size: Number of texts per batch
        
    Returns:
        List of embedding vectors
    """
    _ensure_client()
    settings = get_settings()
    
    all_embeddings = []
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        try:
            result = genai.embed_content(
                model=f"models/{settings.embedding_model}",
                content=batch,
                task_type="retrieval_document"
            )
            all_embeddings.extend(result['embedding'])
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise
    
    logger.info(f"Generated {len(all_embeddings)} embeddings")
    return all_embeddings


def generate_query_embedding(query: str) -> List[float]:
    """
    Generate embedding for a query (optimized for retrieval).
    
    Args:
        query: Query text
        
    Returns:
        Query embedding vector
    """
    _ensure_client()
    settings = get_settings()
    
    try:
        result = genai.embed_content(
            model=f"models/{settings.embedding_model}",
            content=query,
            task_type="retrieval_query"
        )
        return result['embedding']
    except Exception as e:
        logger.error(f"Error generating query embedding: {e}")
        raise
