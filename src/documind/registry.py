"""SQLite registry of indexed documents (one row per PDF)."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from src.documind.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    filename        TEXT PRIMARY KEY,
    sha256          TEXT NOT NULL,
    pages           INTEGER NOT NULL,
    size_bytes      INTEGER NOT NULL,
    chunks          INTEGER NOT NULL,
    category        TEXT NOT NULL,
    confidence      REAL,
    category_source TEXT NOT NULL DEFAULT 'model',
    uploaded_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_documents_sha256 ON documents (sha256);
"""


@dataclass
class DocumentRecord:
    filename: str
    sha256: str
    pages: int
    size_bytes: int
    chunks: int
    category: str
    confidence: float | None
    category_source: str = "model"  # "model" or "user"
    uploaded_at: str = ""


def _connect(path: Path | None = None) -> sqlite3.Connection:
    db_path = path or settings.registry_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return connection


def upsert(record: DocumentRecord, path: Path | None = None) -> None:
    record.uploaded_at = record.uploaded_at or datetime.now(UTC).isoformat(timespec="seconds")
    values = asdict(record)
    columns = ", ".join(values)
    placeholders = ", ".join(f":{name}" for name in values)
    with closing(_connect(path)) as db, db:
        db.execute(f"INSERT OR REPLACE INTO documents ({columns}) VALUES ({placeholders})", values)


def get(filename: str, path: Path | None = None) -> DocumentRecord | None:
    with closing(_connect(path)) as db:
        row = db.execute("SELECT * FROM documents WHERE filename = ?", (filename,)).fetchone()
    return DocumentRecord(**dict(row)) if row else None


def find_by_hash(sha256: str, path: Path | None = None) -> DocumentRecord | None:
    with closing(_connect(path)) as db:
        row = db.execute("SELECT * FROM documents WHERE sha256 = ?", (sha256,)).fetchone()
    return DocumentRecord(**dict(row)) if row else None


def list_documents(path: Path | None = None) -> list[DocumentRecord]:
    with closing(_connect(path)) as db:
        rows = db.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
    return [DocumentRecord(**dict(row)) for row in rows]


def set_category(filename: str, category: str, path: Path | None = None) -> None:
    with closing(_connect(path)) as db, db:
        db.execute(
            "UPDATE documents SET category = ?, category_source = 'user' WHERE filename = ?",
            (category, filename),
        )


def delete(filename: str, path: Path | None = None) -> None:
    with closing(_connect(path)) as db, db:
        db.execute("DELETE FROM documents WHERE filename = ?", (filename,))
