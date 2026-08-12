# Think9 Pulse — Architecture Deep-Dive

This document expands the README architecture with the data contracts, scaling
model, and failure-handling that make Think9 Pulse a *central* layer across 30+
brands rather than a per-brand script.

## 1. Data contract (the backbone)

Everything in the system speaks one schema (`src/think9_pulse/schema.py`). A
connector's only job is to map its raw payload into this shape:

```
Feedback
  id, brand, source, text, timestamp, rating          # raw
  sentiment, category, severity(1-5), themes[], is_growth_hook   # enrichment
```

Because every brand and every channel collapses to the same object, aggregation
and cross-brand pattern detection are trivial — the "30-brand" problem becomes a
grouping key, not an integration nightmare.

## 2. Agent-by-agent

### 1) Ingestion Agent
- One connector per source (Amazon/Flipkart exports, Zendesk/Freshdesk webhooks,
  social APIs, D2C review DB, Q-commerce).
- Responsibilities: dedup, language detect, PII stripping, boundary validation
  (drop empty rows). Emits normalized `Feedback`.

### 2) Classification Agent (two-speed)
- **Pass A — offline rule engine:** fast, deterministic, explainable lexicon +
  rules. Handles the bulk and provides a safety net when the LLM is unavailable.
- **Pass B — LLM (optional):** only ambiguous/low-confidence items escalate,
  controlling cost at volume. A fine-tuned Hinglish model improves severity and
  safety recall.
- Outputs sentiment, category (10 canonical classes), severity 1–5, themes, and
  a growth-hook flag. **Safety language forces severity 5.**

### 3) Aggregation Agent
- Clusters into `Issue` objects keyed by `(brand, category)`.
- Computes volume, max/avg severity, sentiment mix, distinct channels, theme
  frequency, and a **priority score = volume × max_severity × channel_boost**.
- The channel boost is the key insight: corroboration across Amazon + support +
  social is a much stronger defect signal than the same count on one channel.

### 4) Triage Agent
- Policy engine mapping issues → `Alert(level, owner, action)`:
  - **P0** — safety (sev 5) or high-sev multi-channel spike → page immediately.
  - **P1** — meaningful negative cluster → review this week.
  - **GROWTH** — demand/feature-request signal → route to R&D/Brand.
- Each category has a default owning team + playbook action (see `_ROUTING`).
- **Human-in-the-loop gate**: nothing customer-facing (public reply, recall,
  refund wave) executes without approval.

### 5) Reporting Agent
- Renders a console executive digest and a self-contained HTML dashboard.
- In production also pushes to Slack (digest), Jira (tickets), PagerDuty (P0).

## 3. Portfolio Quality Memory

Aggregated issues persist to a vector + relational store. This enables:
- **Recurrence detection:** "leaking pump" seen on GlowRoots last month reappears
  on a new brand → instantly correlated to a shared packaging vendor.
- **Dedup & trend:** distinguish a one-off from a rising spike over time.
- **Feedback into classification:** known defect embeddings improve routing.

This is what turns 30 isolated feedback streams into one compounding asset.

## 4. Scaling & reliability

- **Streaming, decoupled:** Kafka/SQS between stages → back-pressure safe, each
  agent scales independently; a spike on one brand can't stall others.
- **Multi-tenant:** brand is a first-class dimension end-to-end; onboarding a new
  brand = adding connectors + a config row.
- **Graceful degradation:** LLM outage → offline classifier keeps running.
- **Cost control:** two-speed classification + batching keeps per-signal cost low
  enough to read *everything* daily across all brands.
- **Observability:** every classification is explainable (rules) or logged with
  model + confidence; analysts can override, and overrides become training data.

## 5. Security & governance

- PII stripped at ingestion; least-privilege connector credentials.
- Human approval required before any customer-facing or regulatory action.
- Full audit trail from raw signal → alert → action for compliance (esp. for
  formulation/safety P0s).
