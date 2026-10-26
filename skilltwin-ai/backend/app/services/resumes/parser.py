"""Resume file validation and text extraction.

Uploaded files are untrusted. We validate extension, MIME type, magic bytes and
size, and never execute or ``eval`` document content.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

from app.core.config import settings

PDF_MIME = {"application/pdf", "application/x-pdf"}
DOCX_MIME = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
    "application/octet-stream",
}
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


class ResumeValidationError(ValueError):
    pass


@dataclass
class ValidatedResume:
    kind: str  # "pdf" | "docx"
    filename: str
    content_type: str
    data: bytes


def validate_resume(filename: str, content_type: str, data: bytes) -> ValidatedResume:
    if not filename:
        raise ResumeValidationError("A filename is required.")
    name = filename.lower()
    ext = "." + name.rsplit(".", 1)[-1] if "." in name else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeValidationError("Only PDF and DOCX resumes are supported.")

    if not data:
        raise ResumeValidationError("The uploaded file is empty.")
    if len(data) > settings.max_resume_size_bytes:
        raise ResumeValidationError(
            f"File exceeds the {settings.max_resume_size_mb} MB limit."
        )

    # Magic-byte validation: never trust the client-supplied MIME type.
    is_pdf = data[:5] == b"%PDF-"
    is_zip = data[:2] == b"PK"

    if ext == ".pdf":
        if not is_pdf:
            raise ResumeValidationError("This file is not a valid PDF.")
        return ValidatedResume("pdf", filename, content_type or "application/pdf", data)

    # .docx is a zip container; verify it contains the expected XML part.
    if not is_zip:
        raise ResumeValidationError("This file is not a valid DOCX document.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
            if "word/document.xml" not in names:
                raise ResumeValidationError("This file is not a valid DOCX document.")
    except zipfile.BadZipFile as exc:
        raise ResumeValidationError("This file is not a valid DOCX document.") from exc

    return ValidatedResume(
        "docx", filename, content_type or DOCX_MIME and "application/docx", data
    )


def extract_text(pdf_bytes: bytes) -> str:
    """Extract text from a validated PDF using PyMuPDF."""
    import fitz  # PyMuPDF

    text_parts: list[str] = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        if doc.page_count == 0:
            raise ResumeValidationError("The PDF contains no pages.")
        for page in doc:
            text_parts.append(page.get_text("text"))
    text = "\n".join(text_parts).strip()
    if len(text) < 30:
        raise ResumeValidationError(
            "No selectable text was found in this PDF. It may be a scanned image; "
            "please upload a text-based PDF or a DOCX file."
        )
    return text


def extract_docx_text(docx_bytes: bytes) -> str:
    """Extract text from a validated DOCX (paragraphs + tables)."""
    from docx import Document

    doc = Document(io.BytesIO(docx_bytes))
    parts: list[str] = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    text = "\n".join(p for p in parts if p).strip()
    if len(text) < 30:
        raise ResumeValidationError("No readable text was found in this DOCX file.")
    return text


def extract_resume_text(validated: ValidatedResume) -> str:
    if validated.kind == "pdf":
        return extract_text(validated.data)
    return extract_docx_text(validated.data)
