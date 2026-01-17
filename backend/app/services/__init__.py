"""Services Package."""
from app.services.parsers import parse_document, get_parser
from app.services.chunker import chunk_text, chunk_document_sections
from app.services.embeddings import (
    generate_embedding,
    generate_embeddings_batch,
    generate_query_embedding,
)
from app.services.vector_store import (
    add_chunks,
    search_similar,
    delete_document_chunks,
    get_collection_stats,
)
from app.services.ingestion import (
    save_uploaded_file,
    create_document_record,
    process_document,
)
from app.services.retrieval import retrieve_context, RetrievalResult
from app.services.gemini import generate_response_stream, generate_response_sync

__all__ = [
    "parse_document",
    "get_parser",
    "chunk_text",
    "chunk_document_sections",
    "generate_embedding",
    "generate_embeddings_batch",
    "generate_query_embedding",
    "add_chunks",
    "search_similar",
    "delete_document_chunks",
    "get_collection_stats",
    "save_uploaded_file",
    "create_document_record",
    "process_document",
    "retrieve_context",
    "RetrievalResult",
    "generate_response_stream",
    "generate_response_sync",
]
