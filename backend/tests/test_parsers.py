"""
Tests for Document Parsers
"""
import os
import tempfile
import pytest
from app.services.parsers import (
    TextParser,
    get_parser,
    parse_document,
)


class TestTextParser:
    """Tests for TextParser."""
    
    def test_parse_simple_text(self):
        """Test parsing simple text file."""
        parser = TextParser()
        
        # Create temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Hello, this is a test document.\nIt has multiple lines.\n")
            temp_path = f.name
        
        try:
            results = parser.parse(temp_path)
            assert len(results) == 1
            text, metadata = results[0]
            assert "test document" in text
            assert metadata.source_type == "text"
        finally:
            os.unlink(temp_path)
    
    def test_parse_empty_file(self):
        """Test parsing empty file."""
        parser = TextParser()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("")
            temp_path = f.name
        
        try:
            results = parser.parse(temp_path)
            # Empty file should return empty list
            assert len(results) == 0
        finally:
            os.unlink(temp_path)
    
    def test_clean_text(self):
        """Test text cleaning."""
        parser = TextParser()
        
        dirty_text = "  Hello   world  \n\n  Multiple   spaces  "
        cleaned = parser.clean_text(dirty_text)
        
        assert "  " not in cleaned  # No double spaces


class TestGetParser:
    """Tests for parser selection."""
    
    def test_get_pdf_parser(self):
        """Test getting PDF parser."""
        parser = get_parser("pdf")
        assert parser is not None
        assert parser.__class__.__name__ == "PDFParser"
    
    def test_get_docx_parser(self):
        """Test getting DOCX parser."""
        parser = get_parser("docx")
        assert parser is not None
        assert parser.__class__.__name__ == "DocxParser"
    
    def test_get_txt_parser(self):
        """Test getting text parser."""
        parser = get_parser("txt")
        assert parser is not None
        assert parser.__class__.__name__ == "TextParser"
    
    def test_unsupported_format(self):
        """Test unsupported file format."""
        with pytest.raises(ValueError) as exc:
            get_parser("xyz")
        assert "Unsupported file type" in str(exc.value)


class TestParseDocument:
    """Tests for parse_document function."""
    
    def test_parse_markdown_file(self):
        """Test parsing markdown file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write("# Heading\n\nThis is **bold** text.\n")
            temp_path = f.name
        
        try:
            results = parse_document(temp_path)
            assert len(results) >= 1
            text, _ = results[0]
            assert "Heading" in text
        finally:
            os.unlink(temp_path)
