"""Aggregation Agent.

Clusters enriched feedback into issue groups per (brand, category), computes
volume, average severity, sentiment mix and a simple priority score. This is
the layer that turns thousands of individual signals into a handful of
decision-ready issues.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from ..schema import Feedback


@dataclass
class Issue:
    brand: str
    category: str
    count: int = 0
    max_severity: int = 0
    avg_severity: float = 0.0
    negative: int = 0
    positive: int = 0
    sources: set[str] = field(default_factory=set)
    themes: dict[str, int] = field(default_factory=dict)
    examples: list[str] = field(default_factory=list)
    item_ids: list[str] = field(default_factory=list)

    @property
    def priority(self) -> float:
        # Volume x severity, with a multiplier when many channels light up
        # at once (cross-source corroboration => more likely a real defect).
        channel_boost = 1 + 0.25 * (len(self.sources) - 1)
        return round(self.count * self.max_severity * channel_boost, 2)


def aggregate(items: list[Feedback]) -> list[Issue]:
    buckets: dict[tuple[str, str], Issue] = {}
    sev_totals: dict[tuple[str, str], int] = defaultdict(int)

    for fb in items:
        key = (fb.brand, fb.category or "other")
        issue = buckets.get(key)
        if issue is None:
            issue = Issue(brand=fb.brand, category=key[1])
            buckets[key] = issue

        issue.count += 1
        issue.max_severity = max(issue.max_severity, fb.severity)
        sev_totals[key] += fb.severity
        issue.sources.add(fb.source)
        issue.item_ids.append(fb.id)

        if fb.sentiment == "negative":
            issue.negative += 1
        elif fb.sentiment == "positive":
            issue.positive += 1

        for t in fb.themes:
            issue.themes[t] = issue.themes.get(t, 0) + 1

        if len(issue.examples) < 3:
            issue.examples.append(fb.text)

    for key, issue in buckets.items():
        issue.avg_severity = round(sev_totals[key] / issue.count, 2)

    return sorted(buckets.values(), key=lambda i: i.priority, reverse=True)
