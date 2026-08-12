"""Classification Agent.

Enriches each `Feedback` item with sentiment, issue category, severity, themes
and a growth-hook flag.

Two modes:
  * LLM mode  - if an OpenAI key is configured, a single JSON prompt does the work.
  * Offline   - a transparent, explainable lexicon + rule engine (default).

The offline path guarantees the demo runs anywhere and also serves as a cheap
first-pass filter in production (route only ambiguous items to the LLM).
"""
from __future__ import annotations

import re

from ..llm import LLMClient
from ..schema import Feedback

# --- Lexicons for the offline classifier -----------------------------------

_NEG = {
    "leak", "leaking", "leaked", "broke", "broken", "burning", "burn", "rash",
    "irritation", "mold", "mould", "stale", "melted", "melt", "jammed",
    "crushed", "torn", "tear", "tears", "residue", "harsh", "disgusting",
    "hazard", "contamination", "allergen", "waste", "terrible", "poor", "bad",
    "delayed", "delay", "slow", "overpriced", "expensive", "twice", "smaller",
    "inconsistent", "bland", "bitter", "spilled", "hardened", "clump",
}
_POS = {
    "love", "loved", "great", "amazing", "best", "glowing", "smooth", "perfect",
    "premium", "gorgeous", "stunning", "tasty", "healthy", "works", "long",
    "lasting", "beautiful", "value", "filling", "repurchasing", "repurchase",
}

# category -> keyword triggers (checked in priority order)
_CATEGORY_RULES: list[tuple[str, set[str]]] = [
    ("formulation_safety", {"rash", "allergen", "burning", "burn", "irritation",
                             "broke me out", "mold", "mould", "contamination",
                             "hazard", "safety", "harsh", "chemical"}),
    ("cold_chain", {"melted", "melt", "cold-chain", "cold chain", "heat"}),
    ("packaging", {"leak", "leaking", "leaked", "pump", "seal", "wrapper",
                    "torn", "tear", "tears", "crushed", "box", "bottle",
                    "zip-lock", "zip lock", "spilled", "clump", "hardened",
                    "packaging"}),
    ("delivery_logistics", {"delivery", "delayed", "delay", "transit", "courier",
                             "last-mile", "shipping", "days"}),
    ("billing", {"charged", "billing", "subscription", "twice", "refund"}),
    ("pricing_value", {"overpriced", "expensive", "price", "pricey", "smaller",
                        "quantity", "value for money"}),
    ("customer_service", {"support", "service", "response", "respond", "reply"}),
    ("product_quality", {"stale", "hard", "inconsistent", "bland", "bitter",
                          "residue", "quality", "batch"}),
]

# growth signals = feature requests / demand we should amplify
_GROWTH_TRIGGERS = {
    "please launch", "please make", "would love", "wish there", "want it",
    "more flavours", "more flavors", "more matte", "version", "asking for it",
    "launch more",
}


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z][a-z\-]+", text.lower()))


def _offline_classify(fb: Feedback) -> None:
    text = fb.text.lower()
    words = _words(text)

    neg = len(words & _NEG)
    pos = len(words & _POS)

    # rating is a strong prior when present
    if fb.rating is not None:
        if fb.rating <= 2:
            neg += 2
        elif fb.rating >= 4:
            pos += 2

    if neg > pos:
        fb.sentiment = "negative"
    elif pos > neg:
        fb.sentiment = "positive"
    else:
        fb.sentiment = "neutral"

    # growth hook detection (independent of sentiment)
    fb.is_growth_hook = any(t in text for t in _GROWTH_TRIGGERS)

    # category
    category = "other"
    for cat, triggers in _CATEGORY_RULES:
        if any((" " in t and t in text) or (t in words) for t in triggers):
            category = cat
            break
    if fb.is_growth_hook and fb.sentiment != "negative":
        category = "growth_signal"
    fb.category = category

    # severity 1-5
    severity = 1
    if fb.sentiment == "negative":
        severity = 2 + min(neg, 2)  # 2..4
    if category in {"formulation_safety", "cold_chain"}:
        severity = max(severity, 4)
    if any(k in text for k in ("mold", "mould", "contamination", "hazard",
                               "rash", "allergen", "burning")):
        severity = 5  # safety / health -> critical
    if fb.sentiment == "positive":
        severity = 1
    fb.severity = severity

    # themes = the concrete words that triggered the classification
    fb.themes = sorted(list(words & (_NEG | _POS)))[:6]


def _llm_prompt(fb: Feedback) -> str:
    return (
        "Classify this consumer feedback. Return JSON with keys: "
        "sentiment (positive|neutral|negative), "
        "category (product_quality|formulation_safety|packaging|"
        "delivery_logistics|cold_chain|pricing_value|customer_service|"
        "billing|growth_signal|other), "
        "severity (1-5 integer, 5=safety/health critical), "
        "is_growth_hook (boolean), themes (list of short strings).\n\n"
        f"Brand: {fb.brand}\nSource: {fb.source}\nRating: {fb.rating}\n"
        f"Text: {fb.text}"
    )


def classify(items: list[Feedback], llm: LLMClient | None = None) -> list[Feedback]:
    """Enrich every item in-place and return the list."""
    llm = llm or LLMClient()
    for fb in items:
        result = llm.classify(_llm_prompt(fb)) if llm.is_live else None
        if result:
            fb.sentiment = result.get("sentiment", "neutral")
            fb.category = result.get("category", "other")
            fb.severity = int(result.get("severity", 1))
            fb.is_growth_hook = bool(result.get("is_growth_hook", False))
            fb.themes = list(result.get("themes", []))[:6]
        else:
            _offline_classify(fb)
    return items
