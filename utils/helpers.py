"""
helpers.py
----------
Small, reusable, generic helper functions shared across the project:
file validation, safe filename handling, text cleanup, and custom
exceptions used for consistent error handling throughout the app.
"""

import os
import re
import uuid
from typing import Optional

from werkzeug.utils import secure_filename

from config import Config


class FileProcessingError(Exception):
    """Raised when a file cannot be read, parsed, or is unsupported."""
    pass


class MissingAPIKeyError(Exception):
    """Raised when the Groq API key is missing/not configured."""
    pass


def allowed_file(filename: str) -> bool:
    """
    Check whether a filename has an allowed extension (pdf, docx, txt).

    Args:
        filename: The original filename (may include path).

    Returns:
        True if the extension is allowed, False otherwise.
    """
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def get_file_extension(filename: str) -> str:
    """Return the lowercase extension of a filename without the dot."""
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def make_unique_filename(original_filename: str) -> str:
    """
    Generate a collision-safe, filesystem-safe filename while preserving
    the original extension, so multiple candidates can upload files with
    identical names (e.g. "resume.pdf") without overwriting one another.
    """
    safe_name = secure_filename(original_filename) or "file"
    ext = get_file_extension(safe_name)
    base = safe_name.rsplit(".", 1)[0] if ext else safe_name
    unique_suffix = uuid.uuid4().hex[:8]
    if ext:
        return f"{base}_{unique_suffix}.{ext}"
    return f"{base}_{unique_suffix}"


def clean_text(text: Optional[str]) -> str:
    """
    Normalize whitespace and strip control characters from extracted
    document text so downstream parsing/embedding is more reliable.
    """
    if not text:
        return ""
    # Replace non-breaking spaces and odd whitespace with normal spaces.
    text = text.replace("\xa0", " ").replace("\t", " ")
    # Collapse 3+ newlines into 2 (preserve paragraph breaks).
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse repeated spaces.
    text = re.sub(r"[ ]{2,}", " ", text)
    return text.strip()


def truncate_text(text: str, max_chars: int = 6000) -> str:
    """Truncate long text safely (used before sending to the LLM)."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n...[truncated]"


def safe_float(value, default: float = 0.0) -> float:
    """Safely cast a value to float, falling back to a default."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def ensure_folder(path: str) -> None:
    """Create a folder (and parents) if it doesn't already exist."""
    os.makedirs(path, exist_ok=True)
