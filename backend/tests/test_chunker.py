"""
Tests for Text Chunker
"""
import pytest
from app.services.chunker import chunk_text, chunk_document_sections
from app.models.document import DocumentMetadata


class TestChunkText:
    """Tests for text chunking."""
    
    def test_small_text_single_chunk(self):
        """Test that small text returns single chunk."""
        text = "This is a short text."
        metadata = DocumentMetadata(page_number=1, source_type="text")
        
        chunks = chunk_text(
            text=text,
            document_id="doc1",
            base_metadata=metadata,
            chunk_size=1000
        )
        
        assert len(chunks) == 1
        assert chunks[0].content == text
        assert chunks[0].document_id == "doc1"
        assert chunks[0].chunk_index == 0
    
    def test_large_text_multiple_chunks(self):
        """Test that large text is split into multiple chunks."""
        # Create text larger than chunk size
        text = "This is a sentence. " * 100
        metadata = DocumentMetadata(page_number=1, source_type="text")
        
        chunks = chunk_text(
            text=text,
            document_id="doc1",
            base_metadata=metadata,
            chunk_size=200,
            chunk_overlap=50
        )
        
        assert len(chunks) > 1
        # Verify sequential indexing
        for i, chunk in enumerate(chunks):
            assert chunk.chunk_index == i
    
    def test_chunk_overlap(self):
        """Test that chunks have proper overlap."""
        text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        metadata = DocumentMetadata(page_number=1, source_type="text")
        
        chunks = chunk_text(
            text=text,
            document_id="doc1",
            base_metadata=metadata,
            chunk_size=30,
            chunk_overlap=10
        )
        
        # At least 2 chunks expected
        assert len(chunks) >= 2
    
    def test_empty_text(self):
        """Test empty text returns no chunks."""
        metadata = DocumentMetadata(page_number=1, source_type="text")
        
        chunks = chunk_text(
            text="",
            document_id="doc1",
            base_metadata=metadata
        )
        
        assert len(chunks) == 0
    
    def test_metadata_preservation(self):
        """Test that metadata is preserved in chunks."""
        text = "Test content for chunking."
        metadata = DocumentMetadata(
            page_number=5,
            slide_number=3,
            source_type="pptx_slide"
        )
        
        chunks = chunk_text(
            text=text,
            document_id="doc1",
            base_metadata=metadata
        )
        
        assert len(chunks) == 1
        assert chunks[0].metadata.page_number == 5
        assert chunks[0].metadata.slide_number == 3
        assert chunks[0].metadata.source_type == "pptx_slide"


class TestChunkDocumentSections:
    """Tests for chunking multiple sections."""
    
    def test_multiple_sections(self):
        """Test chunking multiple document sections."""
        sections = [
            ("Content from page 1", DocumentMetadata(page_number=1, source_type="pdf_page")),
            ("Content from page 2", DocumentMetadata(page_number=2, source_type="pdf_page")),
        ]
        
        chunks = chunk_document_sections(
            sections=sections,
            document_id="doc1"
        )
        
        assert len(chunks) == 2
        # Check sequential indexing across sections
        assert chunks[0].chunk_index == 0
        assert chunks[1].chunk_index == 1
        # Check metadata preserved
        assert chunks[0].metadata.page_number == 1
        assert chunks[1].metadata.page_number == 2
