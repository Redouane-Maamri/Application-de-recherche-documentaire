"""Validation and ingestion of PDF files into the vector store."""

from __future__ import annotations

import re
import time
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from src.documind.audit import log_event
from src.documind.config import settings
from src.ingest import chunk_text, extract_pages
from src.vector_store import store_chunks


class InvalidDocumentError(ValueError):
    """Raised when an uploaded file is rejected by the guardrails."""


def safe_filename(name: str) -> str:
    """Keep only the base name and replace characters unsafe on disk."""
    base = Path(name).name.strip()
    base = re.sub(r"[^\w\s.\-()À-ÿ]", "_", base)
    if not base or base.startswith("."):
        raise InvalidDocumentError("Invalid file name.")
    if not base.lower().endswith(".pdf"):
        raise InvalidDocumentError("Only PDF files are supported.")
    return base


def _check_size_and_header(size: int, header: bytes) -> None:
    if size > settings.max_file_mb * 1_048_576:
        raise InvalidDocumentError(
            f"File too large ({size / 1_048_576:.1f} MB, "
            f"limit {settings.max_file_mb} MB)."
        )
    if not header.startswith(b"%PDF-"):
        raise InvalidDocumentError("The file is not a valid PDF.")


def validate_pdf_bytes(data: bytes) -> None:
    """Checks that can run before the upload is written to disk."""
    _check_size_and_header(len(data), data[:5])


def validate_pdf(path: Path) -> int:
    """Validate a PDF on disk and return its page count."""
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise InvalidDocumentError("Only PDF files are supported.")

    with path.open("rb") as file:
        _check_size_and_header(path.stat().st_size, file.read(5))

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise InvalidDocumentError("Password-protected PDFs are not supported.")
        pages = len(reader.pages)
    except PdfReadError as exc:
        raise InvalidDocumentError(f"The PDF could not be read: {exc}") from exc

    if pages > settings.max_pages:
        raise InvalidDocumentError(
            f"Too many pages ({pages}, limit {settings.max_pages})."
        )
    return pages


def ingest_pdf(pdf_path: str) -> int:
    path = Path(pdf_path)
    started = time.perf_counter()
    validate_pdf(path)

    pages = extract_pages(str(path))
    chunks_to_store = []

    for page in pages:
        chunks = chunk_text(
            page["text"],
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )

        for chunk_index, chunk in enumerate(chunks):
            chunks_to_store.append({
                "source": page["source"],
                "page": page["page"],
                "chunk_index": chunk_index,
                "text": chunk,
            })

    if not chunks_to_store:
        raise InvalidDocumentError(
            "No extractable text found. The PDF may be scanned or empty."
        )

    count = store_chunks(chunks_to_store)
    log_event(
        "ingestions",
        source=path.name,
        pages=len(pages),
        chunks=count,
        seconds=round(time.perf_counter() - started, 2),
    )
    return count
