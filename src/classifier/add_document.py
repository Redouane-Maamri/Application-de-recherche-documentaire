"""Add a labelled PDF to the training set (then retrain to use it).

Usage:
    python -m src.classifier.add_document path/to/file.pdf technical \
        --language en --source-url https://... --license "CC BY 4.0"
"""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

from src.classifier import dataset as ds


def add_document(
    pdf: Path,
    category: str,
    language: str = "",
    source_url: str = "",
    license_name: str = "",
    labels_file: Path = ds.LABELS_FILE,
    pdf_folder: Path = ds.PDF_FOLDER,
) -> Path:
    """Copy ``pdf`` into the training folder and append it to the manifest."""
    category = category.strip().lower()
    if category not in ds.VALID_CATEGORIES:
        raise ValueError(f"Unknown category '{category}'. Choose from {ds.VALID_CATEGORIES}.")
    if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
        raise ValueError(f"Not a PDF file: {pdf}")
    if len(ds.extract_pdf_text(pdf)) < ds.MIN_TEXT_CHARS:
        raise ValueError("The PDF has no extractable text (scanned?).")

    digest = ds.file_sha256(pdf)
    manifest = ds.load_manifest(labels_file) if labels_file.exists() else None
    if manifest is not None:
        if pdf.name in set(manifest["filename"]):
            raise ValueError(f"{pdf.name} is already in the training set.")
        for name in manifest["filename"]:
            existing = pdf_folder / name
            if existing.exists() and ds.file_sha256(existing) == digest:
                raise ValueError(f"Same content as {name}, already in the training set.")

    pdf_folder.mkdir(parents=True, exist_ok=True)
    target = pdf_folder / pdf.name
    shutil.copy2(pdf, target)

    new_file = not labels_file.exists()
    rows = [] if new_file else ds.load_manifest(labels_file).to_dict("records")
    rows.append({"filename": pdf.name, "category": category, "language": language,
                 "source_url": source_url, "license": license_name})
    with labels_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ds.MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("category", choices=ds.VALID_CATEGORIES)
    parser.add_argument("--language", default="")
    parser.add_argument("--source-url", default="")
    parser.add_argument("--license", dest="license_name", default="")
    args = parser.parse_args()

    target = add_document(args.pdf, args.category, args.language, args.source_url, args.license_name)
    print(f"Added {target.name} as {args.category}. Retrain with: python -m src.classifier.train")


if __name__ == "__main__":
    main()
