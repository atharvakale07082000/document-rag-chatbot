"""
Tests for API Endpoints
Integration tests for FastAPI routes.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock, MagicMock
import sys
import os

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Mock MongoDB before importing app
mock_collection = MagicMock()
mock_collection.find.return_value.sort.return_value = AsyncMock()
mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="test_id"))
mock_collection.find_one = AsyncMock(return_value=None)


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    with patch('app.db.mongodb.connect_db', new_callable=AsyncMock):
        with patch('app.db.mongodb.disconnect_db', new_callable=AsyncMock):
            with patch('app.db.mongodb.get_collection', return_value=mock_collection):
                from app.main import app
                yield TestClient(app)


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    def test_health_check(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestRootEndpoint:
    """Tests for root endpoint."""
    
    def test_root_returns_api_info(self, client):
        """Test root endpoint returns API information."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert data["name"] == "Document Chatbot API"


class TestUploadValidation:
    """Tests for upload validation."""
    
    def test_upload_requires_file(self, client):
        """Test upload endpoint requires file."""
        response = client.post(
            "/api/upload",
            data={"session_id": "test_session"}
        )
        assert response.status_code == 422  # Validation error
    
    def test_upload_requires_session_id(self, client):
        """Test upload endpoint requires session_id."""
        response = client.post(
            "/api/upload",
            files={"file": ("test.txt", b"content", "text/plain")}
        )
        assert response.status_code == 422  # Validation error


class TestChatValidation:
    """Tests for chat validation."""
    
    def test_chat_requires_question(self, client):
        """Test chat endpoint requires question."""
        response = client.post(
            "/api/chat",
            json={"session_id": "test_session", "question": ""}
        )
        assert response.status_code == 400


class TestDocumentsEndpoint:
    """Tests for documents endpoints."""
    
    def test_list_documents_requires_session(self, client):
        """Test listing documents requires session_id."""
        response = client.get("/api/documents")
        assert response.status_code == 422  # Validation error
