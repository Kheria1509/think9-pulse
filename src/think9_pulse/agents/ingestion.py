"""Ingestion Agent.

Reads raw feedback from heterogeneous sources (Amazon exports, support-chat
logs, social scrapes) and normalizes them into the unified `Feedback` schema.
In production each source is a connector; here we load a JSON fixture.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ..schema import Feedback


def _parse_ts(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return datetime.now()


def ingest(path: str | Path) -> list[Feedback]:
    """Load and normalize raw feedback records into `Feedback` objects."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    items: list[Feedback] = []
    for r in raw:
        text = (r.get("text") or "").strip()
        if not text:
            continue  # drop empty rows at the boundary
        items.append(
            Feedback(
                id=str(r["id"]),
                brand=r["brand"],
                source=r.get("source", "unknown"),
                text=text,
                timestamp=_parse_ts(r.get("timestamp", "")),
                rating=r.get("rating"),
            )
        )
    return items
