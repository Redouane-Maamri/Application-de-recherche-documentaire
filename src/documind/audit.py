"""Append-only JSON-lines audit log of ingestions and questions."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from src.documind.config import settings

logger = logging.getLogger("documind")


def log_event(kind: str, log_dir: Path | None = None, **fields) -> None:
    """Write one event to <log_dir>/<kind>.jsonl. Never raises."""
    record = {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        **fields,
    }
    try:
        directory = log_dir or settings.log_dir
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / f"{kind}.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
    except OSError as exc:  # logging must never break the application
        logger.warning("Could not write audit log: %s", exc)
