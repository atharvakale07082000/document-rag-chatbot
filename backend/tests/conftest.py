"""
Test Configuration
Pytest fixtures and test setup.
"""
import os
import sys
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set test environment variables
os.environ["GEMINI_API_KEY"] = "test_api_key_12345"
os.environ["MONGODB_URI"] = "mongodb://localhost:27017"
os.environ["MONGODB_DB_NAME"] = "test_document_chatbot"
os.environ["CHROMA_PERSIST_DIR"] = "./test_chroma_data"
os.environ["STORAGE_DIR"] = "./test_storage"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_settings():
    """Mock settings for tests."""
    from app.config import Settings
    return Settings(
        gemini_api_key="test_api_key",
        mongodb_uri="mongodb://localhost:27017",
        mongodb_db_name="test_db"
    )


@pytest.fixture
def sample_document_content():
    """Sample document content for testing."""
    return """
    This is a sample document about artificial intelligence.
    
    Artificial Intelligence (AI) is the simulation of human intelligence
    by computer systems. Machine learning is a subset of AI that enables
    systems to learn from data.
    
    Key concepts in AI include:
    - Neural Networks
    - Deep Learning
    - Natural Language Processing
    - Computer Vision
    
    AI has many applications in healthcare, finance, and transportation.
    """


@pytest.fixture
def sample_chunks():
    """Sample chunks for testing."""
    from app.models.document import DocumentChunk, DocumentMetadata
    
    return [
        DocumentChunk(
            document_id="doc123",
            chunk_index=0,
            content="Artificial Intelligence (AI) is the simulation of human intelligence.",
            metadata=DocumentMetadata(page_number=1, source_type="pdf_page")
        ),
        DocumentChunk(
            document_id="doc123",
            chunk_index=1,
            content="Machine learning enables systems to learn from data.",
            metadata=DocumentMetadata(page_number=1, source_type="pdf_page")
        ),
    ]
