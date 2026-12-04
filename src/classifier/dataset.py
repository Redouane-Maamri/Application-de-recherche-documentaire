"""Labelled dataset for the document classifier: manifest, validation, segments.

The manifest (data/training/labels.csv) lists one PDF per row:

    filename,category[,language,source_url,license]

Only ``filename`` and ``category`` are required. Validation rejects unknown
categories, missing files, unreadable PDFs, duplicated content (SHA-256) and
any overlap with the demo/evaluation corpus in data/sample/.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LABELS_FILE = PROJECT_ROOT / "data/training/labels.csv"
PDF_FOLDER = PROJECT_ROOT / "data/training/pdfs"
SAMPLE_FOLDER = PROJECT_ROOT / "data/sample"
PROCESSED_FILE = PROJECT_ROOT / "data/training/processed_documents.csv"

VALID_CATEGORIES = ("academic", "technical", "business", "administrative", "legal")
MANIFEST_COLUMNS = ["filename", "category", "language", "source_url", "license"]

MIN_TEXT_CHARS = 100
MIN_DOCS_PER_CLASS = 2

SEGMENT_CHARS = 2000
MAX_SEGMENTS = 8
MIN_SEGMENT_CHARS = 200


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    excluded_classes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract text from all pages of a PDF."""
    reader = PdfReader(str(pdf_path))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def segment_text(
    text: str,
    segment_chars: int = SEGMENT_CHARS,
    max_segments: int = MAX_SEGMENTS,
) -> list[str]:
    """Split a document into segments of ~segment_chars characters.

    Long documents are sampled evenly (beginning, middle, end) so that a
    300-page document does not weigh more than a 3-page one.
    """
    words = text.split()
    segments, current, length = [], [], 0

    for word in words:
        current.append(word)
        length += len(word) + 1
        if length >= segment_chars:
            segments.append(" ".join(current))
            current, length = [], 0

    if current and (length >= MIN_SEGMENT_CHARS or not segments):
        segments.append(" ".join(current))

    if len(segments) > max_segments:
        step = (len(segments) - 1) / (max_segments - 1)
        segments = [segments[round(i * step)] for i in range(max_segments)]

    return segments


def load_manifest(labels_file: Path = LABELS_FILE) -> pd.DataFrame:
    if not labels_file.exists():
        raise FileNotFoundError(f"Labels file not found: {labels_file}")

    manifest = pd.read_csv(labels_file, dtype=str).fillna("")
    missing = {"filename", "category"} - set(manifest.columns)
    if missing:
        raise ValueError(f"labels.csv is missing columns: {sorted(missing)}")

    for column in MANIFEST_COLUMNS:
        if column not in manifest.columns:
            manifest[column] = ""

    manifest["filename"] = manifest["filename"].str.strip()
    manifest["category"] = manifest["category"].str.strip().str.lower()
    return manifest[MANIFEST_COLUMNS]


def build_dataset(
    labels_file: Path = LABELS_FILE,
    pdf_folder: Path = PDF_FOLDER,
    sample_folder: Path = SAMPLE_FOLDER,
) -> tuple[pd.DataFrame, ValidationReport]:
    """Validate the manifest and extract the text of every training PDF.

    Returns one row per document (filename, category, text, sha256, ...) and
    the validation report. Classes with fewer than MIN_DOCS_PER_CLASS
    documents are excluded (with a warning) because they cannot be evaluated.
    """
    report = ValidationReport()
    manifest = load_manifest(labels_file)

    if manifest.empty:
        report.errors.append("The labels file contains no documents.")
        return pd.DataFrame(), report

    for name in manifest.loc[manifest["filename"].duplicated(), "filename"]:
        report.errors.append(f"Duplicate filename in labels.csv: {name}")

    sample_hashes = {
        file_sha256(path): path.name for path in sorted(sample_folder.glob("*.pdf"))
    } if sample_folder.exists() else {}

    records: list[dict] = []
    seen_hashes: dict[str, str] = {}

    for row in manifest.itertuples(index=False):
        if row.category not in VALID_CATEGORIES:
            report.errors.append(f"{row.filename}: invalid category '{row.category}'")
            continue

        path = pdf_folder / row.filename
        if not path.is_file():
            report.errors.append(f"{row.filename}: file not found in {pdf_folder}")
            continue

        digest = file_sha256(path)
        if digest in seen_hashes:
            report.errors.append(f"{row.filename}: same content as {seen_hashes[digest]}")
            continue
        if digest in sample_hashes:
            report.errors.append(
                f"{row.filename}: identical to evaluation document {sample_hashes[digest]} "
                "(training and test data must not overlap)"
            )
            continue
        seen_hashes[digest] = row.filename

        try:
            text = extract_pdf_text(path)
        except Exception as exc:  # unreadable or corrupted PDF
            report.errors.append(f"{row.filename}: cannot be read ({exc})")
            continue

        if len(text) < MIN_TEXT_CHARS:
            report.errors.append(
                f"{row.filename}: only {len(text)} characters of extractable text"
            )
            continue

        if not row.source_url or not row.license:
            report.warnings.append(f"{row.filename}: source_url or license not documented")

        records.append({
            "filename": row.filename,
            "category": row.category,
            "language": row.language,
            "source_url": row.source_url,
            "license": row.license,
            "sha256": digest,
            "character_count": len(text),
            "text": text,
        })

    dataset = pd.DataFrame(records)
    if dataset.empty:
        return dataset, report

    counts = dataset["category"].value_counts()
    for category, count in counts.items():
        if count < MIN_DOCS_PER_CLASS:
            report.excluded_classes.append(str(category))
            report.warnings.append(
                f"Class '{category}' has {count} document(s); at least "
                f"{MIN_DOCS_PER_CLASS} are needed, so it is excluded."
            )

    dataset = dataset[~dataset["category"].isin(report.excluded_classes)]
    if dataset["category"].nunique() < 2:
        report.errors.append("At least two classes with enough documents are required.")

    return dataset.reset_index(drop=True), report


def to_segments(documents: pd.DataFrame) -> pd.DataFrame:
    """One row per segment, with the document id used for grouped CV."""
    rows = []
    for doc_id, doc in enumerate(documents.itertuples(index=False)):
        segments = segment_text(doc.text)
        for segment in segments:
            rows.append({
                "doc_id": doc_id,
                "filename": doc.filename,
                "category": doc.category,
                "text": segment,
                # Every document weighs 1 in total, whatever its length.
                "weight": 1.0 / len(segments),
            })
    return pd.DataFrame(rows)


def prepare_dataset() -> pd.DataFrame:
    """Validate, extract and cache the training documents (CLI entry point)."""
    dataset, report = build_dataset()
    for warning in report.warnings:
        print("WARNING:", warning)
    if not report.ok:
        raise ValueError("Invalid training data:\n- " + "\n- ".join(report.errors))

    PROCESSED_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(PROCESSED_FILE, index=False)
    return dataset
