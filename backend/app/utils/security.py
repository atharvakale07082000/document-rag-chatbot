"""
File Validation Utilities
Security checks for uploaded files.
"""
import os
import logging
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile, HTTPException
from app.config import get_settings

logger = logging.getLogger(__name__)

# Magic bytes for file type validation
MAGIC_BYTES = {
    'pdf': [b'%PDF'],
    'docx': [b'PK\x03\x04'],  # ZIP-based
    'pptx': [b'PK\x03\x04'],  # ZIP-based
    'xlsx': [b'PK\x03\x04'],  # ZIP-based
    'doc': [b'\xd0\xcf\x11\xe0'],  # OLE
    'xls': [b'\xd0\xcf\x11\xe0'],  # OLE
    'ppt': [b'\xd0\xcf\x11\xe0'],  # OLE
}


def get_file_extension(filename: str) -> str:
    """Extract file extension."""
    return Path(filename).suffix.lstrip('.').lower()


def validate_file_extension(filename: str) -> Tuple[bool, str]:
    """
    Validate file has allowed extension.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    settings = get_settings()
    ext = get_file_extension(filename)
    
    if not ext:
        return False, "File has no extension"
    
    if ext not in settings.allowed_extensions_list:
        return False, f"File type '.{ext}' not allowed. Allowed types: {settings.allowed_extensions}"
    
    return True, ""


async def validate_file_size(file: UploadFile) -> Tuple[bool, str, int]:
    """
    Validate file size.
    
    Returns:
        Tuple of (is_valid, error_message, file_size)
    """
    settings = get_settings()
    
    # Read content to get size
    content = await file.read()
    file_size = len(content)
    
    # Reset file position
    await file.seek(0)
    
    if file_size > settings.max_file_size_bytes:
        return False, f"File size ({file_size / 1024 / 1024:.1f}MB) exceeds limit ({settings.max_file_size_mb}MB)", file_size
    
    if file_size == 0:
        return False, "File is empty", file_size
    
    return True, "", file_size


async def validate_magic_bytes(file: UploadFile) -> Tuple[bool, str]:
    """
    Validate file content matches expected type.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    ext = get_file_extension(file.filename)
    
    # Only check for known binary types
    if ext not in MAGIC_BYTES:
        await file.seek(0)
        return True, ""
    
    # Read first bytes
    header = await file.read(8)
    await file.seek(0)
    
    # Check against expected magic bytes
    expected = MAGIC_BYTES[ext]
    for magic in expected:
        if header.startswith(magic):
            return True, ""
    
    return False, f"File content does not match expected format for '.{ext}'"


async def validate_upload(file: UploadFile) -> Tuple[bool, str, int]:
    """
    Perform all validations on uploaded file.
    
    Returns:
        Tuple of (is_valid, error_message, file_size)
    """
    # Check filename
    if not file.filename:
        return False, "No filename provided", 0
    
    # Validate extension
    valid, error = validate_file_extension(file.filename)
    if not valid:
        return False, error, 0
    
    # Validate size
    valid, error, file_size = await validate_file_size(file)
    if not valid:
        return False, error, file_size
    
    # Validate magic bytes
    valid, error = await validate_magic_bytes(file)
    if not valid:
        return False, error, file_size
    
    logger.info(f"File validation passed: {file.filename} ({file_size} bytes)")
    return True, "", file_size


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal."""
    # Get just the filename, no path
    name = Path(filename).name
    # Remove any potentially dangerous characters
    safe = "".join(c for c in name if c.isalnum() or c in '._-')
    return safe or "unnamed"
