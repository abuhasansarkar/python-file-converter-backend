"""
File utilities for Windows-compatible file type detection
"""
import mimetypes
import os
from typing import Optional, Tuple

def detect_file_type(file_path: str, filename: str) -> Tuple[str, str]:
    """
    Detect file type using multiple methods.
    Returns (mime_type, file_extension)
    """
    # First try mimetypes based on filename
    mime_type, encoding = mimetypes.guess_type(filename)
    
    if mime_type:
        return mime_type, os.path.splitext(filename)[1].lower()
    
    # Fallback based on file extension
    ext = os.path.splitext(filename)[1].lower()
    extension_map = {
        '.pdf': 'application/pdf',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.xls': 'application/vnd.ms-excel',
        '.csv': 'text/csv',
        '.json': 'application/json',
        '.txt': 'text/plain',
    }
    
    detected_type = extension_map.get(ext, 'application/octet-stream')
    return detected_type, ext

def is_supported_file_type(filename: str) -> bool:
    """Check if file type is supported for conversion."""
    mime_type, ext = detect_file_type('', filename)
    
    supported_types = [
        'application/pdf',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'text/csv'
    ]
    
    return mime_type in supported_types

def get_file_category(filename: str) -> str:
    """Get file category for UI display."""
    mime_type, ext = detect_file_type('', filename)
    
    if 'pdf' in mime_type:
        return 'PDF'
    elif 'excel' in mime_type or 'spreadsheet' in mime_type:
        return 'Excel'
    elif 'csv' in mime_type:
        return 'CSV'
    else:
        return 'Unknown'

def validate_file_size(file_size: int, max_size: int = 50 * 1024 * 1024) -> bool:
    """Validate file size (default max: 50MB)."""
    return file_size <= max_size

def get_file_size_display(size_bytes: int) -> str:
    """Convert bytes to human readable format."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"
