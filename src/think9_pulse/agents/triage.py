"""Triage Agent.

Applies routing policy to aggregated issues and produces actionable alerts:
  * P0 URGENT  - safety/health issues or high-severity multi-channel spikes.
  * P1 REVIEW  - meaningful negative clusters worth a team look this week.
  * GROWTH     - positive demand signals to amplify (marketing / R&D).

Each alert names the owning team and a recommended action. In production this
is where the system opens a Slack thread / Jira ticket / PagerDuty page with a
human-in-the-loop approval before any customer-facing action.
"""
from __future__ import annotations

from dataclasses import dataclass

from .aggregator import Issue

# category -> owning team + default playbook action
_ROUTING = {
    "formulation_safety": ("R&D / QA + Regulatory", "Freeze batch, pull samples, open safety review."),
    "cold_chain": ("Supply Chain / Logistics", "Switch to insulated packaging + expedited lane for heat-sensitive SKUs."),
    "packaging": ("Packaging / QA", "Audit current packaging vendor batch; add transit drop-test."),
    "delivery_logistics": ("Ops / 3PL", "Escalate to courier partner; review lane SLAs."),
    "billing": ("Finance / Payments", "Audit subscription billing job for double-charges; issue refunds."),
    "pricing_value": ("Brand / Pricing", "Review price-perception; communicate value or revisit MRP."),
    "customer_service": ("CX", "Review response-time SLAs and staffing."),
    "product_quality": ("R&D / QA", "Investigate batch consistency; tighten QC spec."),
    "growth_signal": ("Brand / R&D / Growth", "Evaluate new variant/flavour demand; feed into roadmap."),
    "other": ("Brand", "Manual review."),
}


@dataclass
class Alert:
    level: str  # P0 | P1 | GROWTH
    brand: str
    category: str
    headline: str
    owner: str
    action: str
    priority: float
    evidence: list[str]


def triage(issues: list[Issue]) -> list[Alert]:
    alerts: list[Alert] = []
    for issue in issues:
        owner, action = _ROUTING.get(issue.category, _ROUTING["other"])

        if issue.category == "growth_signal" or (
            issue.positive > issue.negative and issue.category == "growth_signal"
        ):
            level = "GROWTH"
            headline = f"Demand signal for {issue.brand}: {issue.count} customers requesting more"
        elif issue.max_severity >= 5 or (
            issue.max_severity >= 4 and len(issue.sources) >= 2 and issue.count >= 3
        ):
            level = "P0"
            ch = len(issue.sources)
            ch_word = "channel" if ch == 1 else "channels"
            rep_word = "report" if issue.count == 1 else "reports"
            headline = (
                f"URGENT: {issue.brand} {issue.category.replace('_', ' ')} "
                f"spike across {ch} {ch_word} ({issue.count} {rep_word})"
            )
        elif issue.negative >= 2:
            level = "P1"
            headline = (
                f"{issue.brand} {issue.category.replace('_', ' ')}: "
                f"{issue.negative} negative reports"
            )
        else:
            continue  # not alert-worthy

        alerts.append(
            Alert(
                level=level,
                brand=issue.brand,
                category=issue.category,
                headline=headline,
                owner=owner,
                action=action,
                priority=issue.priority,
                evidence=issue.examples,
            )
        )

    order = {"P0": 0, "P1": 1, "GROWTH": 2}
    return sorted(alerts, key=lambda a: (order[a.level], -a.priority))
