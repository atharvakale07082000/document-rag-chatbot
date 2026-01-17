"""
Document Parsers
Multi-format document parsing with text extraction.
"""
import io
import logging
from pathlib import Path
from typing import List, Tuple, Optional
from abc import ABC, abstractmethod

import pdfplumber
from docx import Document as DocxDocument
from pptx import Presentation
import openpyxl
import pandas as pd

from app.models.document import DocumentMetadata

logger = logging.getLogger(__name__)


class BaseParser(ABC):
    """Base class for document parsers."""
    
    @abstractmethod
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        """
        Parse document and return list of (text, metadata) tuples.
        Each tuple represents a logical section (page, slide, etc.)
        """
        pass
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean extracted text."""
        if not text:
            return ""
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = [' '.join(line.split()) for line in lines]
        return '\n'.join(line for line in cleaned_lines if line)


class PDFParser(BaseParser):
    """Parser for PDF documents."""
    
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        results = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text() or ""
                    cleaned = self.clean_text(text)
                    if cleaned:
                        metadata = DocumentMetadata(
                            page_number=page_num,
                            source_type="pdf_page"
                        )
                        results.append((cleaned, metadata))
        except Exception as e:
            logger.error(f"Error parsing PDF {file_path}: {e}")
            raise
        return results


class DocxParser(BaseParser):
    """Parser for DOCX documents."""
    
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        results = []
        try:
            doc = DocxDocument(file_path)
            current_text = []
            page_estimate = 1
            char_count = 0
            
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    current_text.append(text)
                    char_count += len(text)
                    
                    # Estimate page breaks (~3000 chars per page)
                    if char_count > 3000:
                        content = '\n'.join(current_text)
                        metadata = DocumentMetadata(
                            page_number=page_estimate,
                            source_type="docx_page"
                        )
                        results.append((content, metadata))
                        current_text = []
                        char_count = 0
                        page_estimate += 1
            
            # Add remaining content
            if current_text:
                content = '\n'.join(current_text)
                metadata = DocumentMetadata(
                    page_number=page_estimate,
                    source_type="docx_page"
                )
                results.append((content, metadata))
                
        except Exception as e:
            logger.error(f"Error parsing DOCX {file_path}: {e}")
            raise
        return results


class PptxParser(BaseParser):
    """Parser for PPTX presentations."""
    
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        results = []
        try:
            prs = Presentation(file_path)
            for slide_num, slide in enumerate(prs.slides, start=1):
                texts = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        texts.append(shape.text.strip())
                
                if texts:
                    content = '\n'.join(texts)
                    metadata = DocumentMetadata(
                        slide_number=slide_num,
                        source_type="pptx_slide"
                    )
                    results.append((content, metadata))
                    
        except Exception as e:
            logger.error(f"Error parsing PPTX {file_path}: {e}")
            raise
        return results


class ExcelParser(BaseParser):
    """Parser for Excel files (xlsx, xls)."""
    
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        results = []
        try:
            # Read all sheets
            xlsx = pd.ExcelFile(file_path)
            for sheet_name in xlsx.sheet_names:
                df = pd.read_excel(xlsx, sheet_name=sheet_name)
                
                # Convert to text representation
                if not df.empty:
                    # Include headers
                    header = ' | '.join(str(col) for col in df.columns)
                    rows = []
                    rows.append(header)
                    rows.append('-' * len(header))
                    
                    # Add data rows (limit to prevent huge chunks)
                    for idx, row in df.head(100).iterrows():
                        row_text = ' | '.join(str(v) for v in row.values)
                        rows.append(row_text)
                    
                    content = '\n'.join(rows)
                    metadata = DocumentMetadata(
                        sheet_name=sheet_name,
                        row_range=f"1-{min(len(df), 100)}",
                        source_type="excel_sheet"
                    )
                    results.append((content, metadata))
                    
        except Exception as e:
            logger.error(f"Error parsing Excel {file_path}: {e}")
            raise
        return results


class CSVParser(BaseParser):
    """Parser for CSV files."""
    
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        results = []
        try:
            df = pd.read_csv(file_path)
            
            if not df.empty:
                # Convert to text
                header = ' | '.join(str(col) for col in df.columns)
                rows = [header, '-' * len(header)]
                
                for idx, row in df.head(200).iterrows():
                    row_text = ' | '.join(str(v) for v in row.values)
                    rows.append(row_text)
                
                content = '\n'.join(rows)
                metadata = DocumentMetadata(
                    row_range=f"1-{min(len(df), 200)}",
                    source_type="csv"
                )
                results.append((content, metadata))
                
        except Exception as e:
            logger.error(f"Error parsing CSV {file_path}: {e}")
            raise
        return results


class TextParser(BaseParser):
    """Parser for plain text and markdown files."""
    
    def parse(self, file_path: str) -> List[Tuple[str, DocumentMetadata]]:
        results = []
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            cleaned = self.clean_text(content)
            if cleaned:
                metadata = DocumentMetadata(
                    source_type="text"
                )
                results.append((cleaned, metadata))
                
        except Exception as e:
            logger.error(f"Error parsing text file {file_path}: {e}")
            raise
        return results


def get_parser(file_type: str) -> BaseParser:
    """Get appropriate parser for file type."""
    parsers = {
        'pdf': PDFParser(),
        'docx': DocxParser(),
        'doc': DocxParser(),  # Will try, may not work for old .doc
        'pptx': PptxParser(),
        'ppt': PptxParser(),
        'xlsx': ExcelParser(),
        'xls': ExcelParser(),
        'csv': CSVParser(),
        'txt': TextParser(),
        'md': TextParser(),
        'markdown': TextParser(),
    }
    
    parser = parsers.get(file_type.lower())
    if not parser:
        raise ValueError(f"Unsupported file type: {file_type}")
    return parser


def parse_document(file_path: str) -> List[Tuple[str, DocumentMetadata]]:
    """
    Parse a document and return extracted text with metadata.
    
    Args:
        file_path: Path to the document file
        
    Returns:
        List of (text, metadata) tuples, one per logical section
    """
    path = Path(file_path)
    file_type = path.suffix.lstrip('.').lower()
    
    parser = get_parser(file_type)
    return parser.parse(file_path)
