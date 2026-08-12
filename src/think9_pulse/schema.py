"""Think9 Pulse - shared data schema.

Unified representation of a single piece of customer feedback as it flows
through the agent pipeline. Kept as plain dataclasses so the prototype runs
on the Python standard library with zero external dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


# Canonical issue categories used across every Think9 brand.
CATEGORIES = [
    "product_quality",
    "formulation_safety",
    "packaging",
    "delivery_logistics",
    "cold_chain",
    "pricing_value",
    "customer_service",
    "billing",
    "growth_signal",
    "other",
]

SENTIMENTS = ["positive", "neutral", "negative"]


@dataclass
class Feedback:
    """A single normalized feedback item plus enrichment added by agents."""

    id: str
    brand: str
    source: str
    text: str
    timestamp: datetime
    rating: Optional[int] = None

    # Enrichment fields (populated by the Classification agent).
    sentiment: Optional[str] = None
    category: Optional[str] = None
    severity: int = 0  # 1 (minor) .. 5 (critical / safety)
    themes: list[str] = field(default_factory=list)
    is_growth_hook: bool = False

    def to_dict(self) -> dict:
        d = asdict(self)
        d["timestamp"] = self.timestamp.isoformat()
        return d
