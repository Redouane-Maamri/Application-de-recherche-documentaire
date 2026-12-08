"""Central configuration, read once from environment variables.

Every value has a sensible default so the application runs without a .env
file. See .env.example for the documented list of variables.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _env_str(name: str, default: str) -> str:
    return os.getenv(name, default)


def _env_int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


def _env_float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _env_bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Models (served by Ollama; OLLAMA_HOST is read by the ollama client itself)
    chat_model: str = field(default_factory=lambda: _env_str("DOCUMIND_CHAT_MODEL", "qwen2.5:3b"))
    embed_model: str = field(default_factory=lambda: _env_str("DOCUMIND_EMBED_MODEL", "nomic-embed-text"))
    # nomic-embed-text supports task prefixes ("search_query: ", "search_document: ").
    # Off by default: on our evaluation set they lowered Recall@5 from 100% to 96%
    # (results/eval/ablation_B_prefixes.md).
    embed_prefixes: bool = field(default_factory=lambda: _env_bool("DOCUMIND_EMBED_PREFIXES", False))

    # Vector store
    chroma_path: Path = field(default_factory=lambda: Path(
        _env_str("DOCUMIND_CHROMA_PATH", str(PROJECT_ROOT / "chroma_db"))))
    distance: str = field(default_factory=lambda: _env_str("DOCUMIND_DISTANCE", "cosine"))
    # The default name encodes the embedding scheme, so vectors built with
    # different settings are never mixed in one collection.
    collection: str = field(default_factory=lambda: _env_str(
        "DOCUMIND_COLLECTION",
        "documind_{model}_{distance}{prefix}".format(
            model=_env_str("DOCUMIND_EMBED_MODEL", "nomic-embed-text").replace(":", "-"),
            distance=_env_str("DOCUMIND_DISTANCE", "cosine"),
            prefix="_prefixed" if _env_bool("DOCUMIND_EMBED_PREFIXES", False) else "",
        ),
    ))

    # Chunking
    chunk_size: int = field(default_factory=lambda: _env_int("DOCUMIND_CHUNK_SIZE", 1000))
    chunk_overlap: int = field(default_factory=lambda: _env_int("DOCUMIND_CHUNK_OVERLAP", 150))

    # Retrieval
    top_k: int = field(default_factory=lambda: _env_int("DOCUMIND_TOP_K", 5))
    candidates: int = field(default_factory=lambda: _env_int("DOCUMIND_CANDIDATES", 15))
    max_per_source: int = field(default_factory=lambda: _env_int("DOCUMIND_MAX_PER_SOURCE", 3))
    # Abstain without calling the LLM when the best passage is farther than this
    # (cosine distance). <= 0 disables the guard. Calibrated on the eval set:
    # answerable questions <= 0.37, off-topic question 0.56.
    max_distance: float = field(default_factory=lambda: _env_float("DOCUMIND_MAX_DISTANCE", 0.45))

    # Generation
    num_ctx: int = field(default_factory=lambda: _env_int("DOCUMIND_NUM_CTX", 4096))
    temperature: float = field(default_factory=lambda: _env_float("DOCUMIND_TEMPERATURE", 0.1))
    # ~3,000 tokens of context leaves room for the prompt and the answer in num_ctx.
    max_context_chars: int = field(default_factory=lambda: _env_int("DOCUMIND_MAX_CONTEXT_CHARS", 9000))
    # Check every sentence of the answer against the passage it cites (src/verification.py).
    verify_answers: bool = field(default_factory=lambda: _env_bool("DOCUMIND_VERIFY_ANSWERS", True))

    # Upload guardrails
    max_file_mb: int = field(default_factory=lambda: _env_int("DOCUMIND_MAX_FILE_MB", 25))
    max_pages: int = field(default_factory=lambda: _env_int("DOCUMIND_MAX_PAGES", 500))

    # Uploaded documents and the document registry (metadata, categories)
    documents_dir: Path = field(default_factory=lambda: Path(
        _env_str("DOCUMIND_DOCUMENTS_DIR", str(PROJECT_ROOT / "data/documents"))))

    # Audit log (JSON lines)
    log_dir: Path = field(default_factory=lambda: Path(
        _env_str("DOCUMIND_LOG_DIR", str(PROJECT_ROOT / "logs"))))


    @property
    def registry_path(self) -> Path:
        # Lives next to the vector index so both are persisted (and reset) together.
        return self.chroma_path / "registry.sqlite3"


settings = Settings()
