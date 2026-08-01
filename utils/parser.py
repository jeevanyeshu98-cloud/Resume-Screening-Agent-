"""
parser.py
---------
Low-level, format-specific text extraction utilities.

This module knows how to turn a PDF, DOCX, or TXT file on disk into
plain text. It has no knowledge of "resumes" or "job descriptions" -
that semantic parsing happens in resume_parser.py / jd_parser.py.
"""

import os

import docx
import fitz  # PyMuPDF

from utils.helpers import FileProcessingError, clean_text, get_file_extension


def extract_text_from_pdf(filepath: str) -> str:
    """
    Extract text from a PDF file using PyMuPDF (fitz).

    Args:
        filepath: Absolute path to the PDF file.

    Returns:
        Extracted plain text.

    Raises:
        FileProcessingError: If the PDF cannot be opened or is empty/corrupted.
    """
    try:
        doc = fitz.open(filepath)
    except Exception as exc:
        raise FileProcessingError(f"Could not open PDF file: {os.path.basename(filepath)} ({exc})")

    try:
        text_chunks = []
        for page in doc:
            text_chunks.append(page.get_text())
        text = "\n".join(text_chunks)
    except Exception as exc:
        raise FileProcessingError(f"Failed while reading PDF pages: {os.path.basename(filepath)} ({exc})")
    finally:
        doc.close()

    if not text.strip():
        raise FileProcessingError(
            f"No extractable text found in '{os.path.basename(filepath)}'. "
            f"The PDF may be a scanned image without OCR text."
        )

    return clean_text(text)


def extract_text_from_docx(filepath: str) -> str:
    """
    Extract text from a DOCX file, including paragraphs and table cells.

    Args:
        filepath: Absolute path to the DOCX file.

    Returns:
        Extracted plain text.

    Raises:
        FileProcessingError: If the DOCX cannot be opened or is corrupted.
    """
    try:
        document = docx.Document(filepath)
    except Exception as exc:
        raise FileProcessingError(f"Could not open DOCX file: {os.path.basename(filepath)} ({exc})")

    parts = []

    for para in document.paragraphs:
        if para.text and para.text.strip():
            parts.append(para.text)

    # Some resumes / JDs place content inside tables (e.g. skill tables).
    for table in document.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_text:
                parts.append(" | ".join(row_text))

    text = "\n".join(parts)

    if not text.strip():
        raise FileProcessingError(f"No extractable text found in '{os.path.basename(filepath)}'.")

    return clean_text(text)


def extract_text_from_txt(filepath: str) -> str:
    """
    Extract text from a plain-text file, trying a couple of common
    encodings before giving up.

    Args:
        filepath: Absolute path to the TXT file.

    Returns:
        Extracted plain text.

    Raises:
        FileProcessingError: If the file cannot be decoded/read.
    """
    encodings_to_try = ("utf-8", "utf-8-sig", "latin-1")
    last_error: Exception = None

    for encoding in encodings_to_try:
        try:
            with open(filepath, "r", encoding=encoding) as f:
                text = f.read()
            if not text.strip():
                raise FileProcessingError(f"'{os.path.basename(filepath)}' is empty.")
            return clean_text(text)
        except FileProcessingError:
            raise
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue

    raise FileProcessingError(f"Could not decode text file: {os.path.basename(filepath)} ({last_error})")


def extract_text(filepath: str) -> str:
    """
    Dispatch to the correct extraction function based on file extension.

    Args:
        filepath: Absolute path to the uploaded file.

    Returns:
        Extracted plain text.

    Raises:
        FileProcessingError: For unsupported formats or extraction failures.
    """
    if not os.path.exists(filepath):
        raise FileProcessingError(f"File not found: {filepath}")

    if os.path.getsize(filepath) == 0:
        raise FileProcessingError(f"Uploaded file '{os.path.basename(filepath)}' is empty (0 bytes).")

    ext = get_file_extension(filepath)

    if ext == "pdf":
        return extract_text_from_pdf(filepath)
    elif ext == "docx":
        return extract_text_from_docx(filepath)
    elif ext == "txt":
        return extract_text_from_txt(filepath)
    else:
        raise FileProcessingError(f"Unsupported file format: '.{ext}'. Allowed formats: PDF, DOCX, TXT.")
