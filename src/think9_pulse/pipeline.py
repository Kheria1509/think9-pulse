"""Think9 Pulse pipeline orchestrator.

Chains the agents in sequence:
    ingest -> classify -> aggregate -> triage -> report
Returns everything the caller needs to render output.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .agents import aggregator, classifier, ingestion, triage
from .agents.aggregator import Issue
from .agents.triage import Alert
from .llm import LLMClient
from .schema import Feedback


@dataclass
class PipelineResult:
    items: list[Feedback]
    issues: list[Issue]
    alerts: list[Alert]
    live_llm: bool


def run(data_path: str | Path) -> PipelineResult:
    llm = LLMClient()
    items = ingestion.ingest(data_path)
    classifier.classify(items, llm)
    issues = aggregator.aggregate(items)
    alerts = triage.triage(issues)
    return PipelineResult(items=items, issues=issues, alerts=alerts, live_llm=llm.is_live)
