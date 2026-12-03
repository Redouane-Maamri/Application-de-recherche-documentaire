"""Validation and ingestion of PDF files into the vector store."""

from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from src.classifier.predict import classify_pdf
from src.documind import registry
from src.documind.audit import log_event
from src.documind.config import settings
from src.ingest import chunk_text, extract_pages
from src.vector_store import delete_source, set_category, store_chunks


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


def ingest_pdf(pdf_path: str, category: str | None = None) -> int:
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
                "category": category,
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
        category=category,
        seconds=round(time.perf_counter() - started, 2),
    )
    return count


# ---------------------------------------------------------------------------
# Document management (used by the interface)
# ---------------------------------------------------------------------------

class DuplicateDocumentError(InvalidDocumentError):
    """Raised when the same PDF content is already indexed under another name."""


def _classify(path: Path) -> dict:
    """Run the classifier; never blocks indexing if it fails."""
    try:
        return classify_pdf(path)
    except Exception as exc:
        return {"category": "unclassified", "confidence": None, "scores": {}, "error": str(exc)}


def process_upload(name: str, data: bytes, documents_dir: Path | None = None) -> dict:
    """Validate, store, classify, index and register one uploaded PDF."""
    validate_pdf_bytes(data)
    filename = safe_filename(name)
    digest = hashlib.sha256(data).hexdigest()

    duplicate = registry.find_by_hash(digest)
    if duplicate and duplicate.filename != filename:
        raise DuplicateDocumentError(f"This PDF is already indexed as '{duplicate.filename}'.")

    folder = documents_dir or settings.documents_dir
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    path.write_bytes(data)

    try:
        pages = validate_pdf(path)
        classification = _classify(path)
        chunks = ingest_pdf(str(path), category=classification["category"])
    except Exception:
        path.unlink(missing_ok=True)
        raise

    registry.upsert(registry.DocumentRecord(
        filename=filename, sha256=digest, pages=pages, size_bytes=len(data), chunks=chunks,
        category=classification["category"], confidence=classification.get("confidence"),
    ))
    return {"filename": filename, "pages": pages, "chunks": chunks,
            "replaced": duplicate is not None, **classification}


def rebuild_index(documents_dir: Path | None = None, progress=None) -> dict:
    """Re-index every stored PDF, keeping categories corrected by the user."""
    folder = documents_dir or settings.documents_dir
    pdfs = sorted(folder.glob("*.pdf")) if folder.exists() else []
    indexed, failed = 0, {}

    for number, path in enumerate(pdfs, start=1):
        try:
            data = path.read_bytes()
            pages = validate_pdf(path)
            known = registry.get(path.name)
            if known and known.category_source == "user":
                category, confidence, source = known.category, known.confidence, "user"
            else:
                result = _classify(path)
                category, confidence, source = result["category"], result.get("confidence"), "model"
            chunks = ingest_pdf(str(path), category=category)
            registry.upsert(registry.DocumentRecord(
                filename=path.name, sha256=hashlib.sha256(data).hexdigest(), pages=pages,
                size_bytes=len(data), chunks=chunks, category=category, confidence=confidence,
                category_source=source, uploaded_at=known.uploaded_at if known else "",
            ))
            indexed += 1
        except Exception as exc:
            failed[path.name] = str(exc)
        if progress:
            progress(number / len(pdfs), path.name)

    for record in registry.list_documents():
        if not (folder / record.filename).exists():
            registry.delete(record.filename)

    return {"indexed": indexed, "failed": failed}


def delete_document(filename: str, documents_dir: Path | None = None) -> None:
    """Remove a document from the index, the registry and the documents folder."""
    delete_source(filename)
    registry.delete(filename)
    folder = documents_dir or settings.documents_dir
    (folder / safe_filename(filename)).unlink(missing_ok=True)
    log_event("deletions", source=filename)


def set_document_category(filename: str, category: str) -> None:
    """Correct a document's category (registry + every indexed chunk)."""
    set_category(filename, category)
    registry.set_category(filename, category)
    log_event("corrections", source=filename, category=category)
