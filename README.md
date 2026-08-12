# Think9 Pulse
### Autonomous Customer Feedback & Product Quality Hub — a central intelligence layer for 30+ brands

> **Submission for the Think9 AI & Intelligence Challenge**
> Track 5 (extended into a central, multi-brand platform).
> A working prototype + architecture + 30-day plan. Runs on a bare Python
> install with **zero dependencies and zero API keys**.

---

## 1. The Problem & Opportunity

When you run **one** brand, the founder reads the reviews. When you run **30+**,
customer truth gets buried across Amazon, Flipkart, Instagram, WhatsApp support,
Twitter/X, Zomato/Blinkit, and D2C site reviews — **thousands of signals per day,
in Hinglish, across dozens of formats.** Today at that scale:

- **Defects surface too late.** A leaking serum or a *mold contamination* is
  discovered when the 1-star reviews (and refunds) pile up — not when the first
  three customers on three channels say the same thing.
- **Signal is siloed per brand.** Brand A's packaging vendor failure looks
  isolated, when the *same vendor* is quietly failing across four brands. No one
  is connecting the dots centrally.
- **Growth hooks are missed.** "Please launch a millet version" said by 200
  customers is pure R&D gold — and it evaporates in the comment stream.
- **It doesn't scale with headcount.** You cannot hire a feedback analyst per
  brand. The only way to read *everything, every day, across every brand* is to
  make it autonomous.

**Why AI/agentic is required (not a dashboard):** the input is high-volume,
unstructured, multilingual free text that must be *understood* (intent,
severity, safety risk), *clustered* across brands and channels, and *routed*
to the right team with a recommended action — continuously, without a human in
the read loop. That is classification + reasoning + orchestration: an agent
pipeline, not a BI chart.

**The opportunity:** a single central hub that turns raw customer noise into a
ranked, owner-assigned **action queue** every morning — cutting time-to-detect
a product defect from *days to minutes* and feeding a portfolio-wide quality &
demand memory that compounds across all 30+ brands.

---

## 2. System Architecture & Workflow

Think9 Pulse is a chain of specialized agents. Each does one job and hands a
richer object to the next — easy to test, swap, and scale per stage.

```mermaid
flowchart LR
    subgraph Sources
      A1[Amazon / Flipkart reviews]
      A2[Support chats / tickets]
      A3[Instagram / X / social]
      A4[D2C site + Q-commerce]
    end
    A1 & A2 & A3 & A4 --> ING[1. Ingestion Agent<br/>normalize to schema]
    ING --> CLS[2. Classification Agent<br/>sentiment · category · severity · themes]
    CLS --> AGG[3. Aggregation Agent<br/>cluster by brand x category x channel]
    AGG --> TRI[4. Triage Agent<br/>P0 / P1 / Growth + owner + action]
    TRI --> REP[5. Reporting Agent<br/>digest + HTML dashboard]
    TRI --> HITL{{Human-in-the-loop<br/>approve before customer action}}
    HITL --> ACT[Slack / Jira / PagerDuty / recall]
    AGG --> MEM[(Portfolio Quality Memory<br/>vendor & defect history)]
    MEM --> CLS
```

**Agent responsibilities**

| # | Agent | Input | Output | Human checkpoint |
|---|-------|-------|--------|------------------|
| 1 | **Ingestion** | Raw source rows | Unified `Feedback` schema | — |
| 2 | **Classification** | `Feedback` | + sentiment, category, severity (1–5), themes, growth-hook flag | Analyst can override labels |
| 3 | **Aggregation** | Classified items | Issue clusters per (brand, category) with priority score | — |
| 4 | **Triage** | Issue clusters | P0/P1/Growth alerts + owning team + recommended action | **Approve before any customer-facing action / recall** |
| 5 | **Reporting** | Alerts + clusters | Console digest + HTML dashboard + Slack/Jira push | Exec reviews morning digest |

**Key design decisions**

- **Two-speed classification.** A cheap, explainable offline rule engine does a
  first pass; only ambiguous items are escalated to an LLM. This controls cost at
  30-brand scale and keeps the system running even if the model API is down.
- **Cross-source corroboration boosts priority.** The same complaint on 3
  channels is far more likely a real defect than 3 reviews on one — the priority
  score rewards multi-channel spikes (see `aggregator.Issue.priority`).
- **Safety is always P0.** Anything matching health/safety language (mold,
  allergen, rash, contamination, burning) is forced to severity 5 and paged
  immediately, even on a single report.
- **Human-in-the-loop is explicit.** The system *recommends and routes*; a human
  approves anything customer-facing (public reply, recall, refund waves).
- **Portfolio memory.** Clusters persist so the platform learns "Vendor X →
  leaking pumps" and flags it the moment it reappears on any brand.

---

## 3. Proof of Concept / Prototype

A working multi-agent pipeline is in this repo (`src/think9_pulse/`). It ingests
a realistic 31-signal, 6-brand dataset and produces a ranked action queue + HTML
dashboard.

### Run it (no install, no keys)

```powershell
python main.py
# open output/report.html
```

### Export the digest to PDF (optional)

```powershell
python export_pdf.py        # renders output/Think9-Pulse-Report.pdf via headless Edge/Chrome
```

### Build the full submission PDF (approach + code walkthrough + live screenshot)

```powershell
python build_submission.py  # -> output/Think9-Pulse-Submission.pdf
```

This assembles the complete pitch: the approach, the agent workflow, a real
screenshot of the running dashboard, and annotated excerpts of the actual
codebase (what each part does and why), then exports it to PDF.

### What it produced on the sample data

```
THINK9 PULSE - DAILY FEEDBACK & QUALITY DIGEST
Analyzed 31 signals across 6 brands
P0 urgent: 4  |  P1 review: 1  |  Growth: 3

### P0 - URGENT
  [P0] URGENT: PureSip formulation safety spike across 3 channels (3 reports)
        -> owner: R&D / QA + Regulatory
        -> action: Freeze batch, pull samples, open safety review.
  [P0] URGENT: GlowRoots packaging spike across 2 channels (3 reports)
        -> owner: Packaging / QA
        -> action: Audit current packaging vendor batch; add transit drop-test.
  ...
### GROWTH SIGNALS
  [GROWTH] Demand signal for NimbleNosh: 2 customers requesting more (millet variant)
```

The system autonomously caught a **mold contamination on PureSip corroborated
across support + Amazon + Twitter** and paged R&D/Regulatory — exactly the
"days → minutes" detection win. It also surfaced a **cold-chain melt** pattern
(BareBloom lipstick + NimbleNosh chocolate) and a **millet-variant demand
signal** for the roadmap.

### Upgrade to a live LLM (one env var)

```powershell
$env:OPENAI_API_KEY = "sk-..."      # optional
python main.py                       # classification agent now uses the model
```

The `LLMClient` interface (`src/think9_pulse/llm.py`) means swapping GPT-4o,
Claude, or a fine-tuned Think9 model never touches agent logic.

---

## 4. Implementation Plan

### High-level tech stack (production)

| Layer | Choice | Why |
|-------|--------|-----|
| Ingestion / connectors | Python + Airbyte / custom scrapers, webhooks | Pull Amazon/Flipkart/social/support into one bus |
| Queue / streaming | Kafka or AWS SQS + Lambda | Continuous, decoupled, scales per brand |
| Agent orchestration | LangGraph / a lightweight state machine | Deterministic multi-agent chaining with retries |
| LLM | GPT-4o-mini for volume + fine-tuned model for Hinglish severity | Cost/quality split; two-speed design |
| Vector / memory | pgvector on Postgres | Portfolio defect + vendor memory, dedup |
| Store / analytics | Postgres + ClickHouse | Trends, spikes, per-brand history |
| Alerting / actions | Slack, Jira, PagerDuty, email | Route to owning teams with HITL approval |
| Dashboard | Next.js (prototype ships a static HTML view) | Exec + brand daily digest |
| Infra | AWS (ECS/Lambda), IaC via Terraform | Standard, multi-tenant across brands |

### 30-day roadmap to a Think9 MVP

**Week 1 — Foundations & one brand.**
Lock the unified schema (already in `schema.py`). Build 2 real connectors
(Amazon reviews + Zendesk/support). Ship the offline classifier + LLM path on
**one** pilot brand. Daily digest to a Slack channel.

**Week 2 — Intelligence quality.**
Add social connectors (Instagram/X). Fine-tune / few-shot the classifier on
Think9's Hinglish reviews; validate severity & safety recall against a
hand-labeled set (target ≥95% recall on safety). Add cross-source corroboration
scoring.

**Week 3 — Scale to portfolio + memory.**
Multi-tenant the pipeline across 5–8 brands. Stand up the portfolio quality
memory (pgvector) for vendor/defect recurrence detection. Auto-open Jira tickets
with owner routing; wire PagerDuty for P0.

**Week 4 — Human-in-the-loop + dashboard + rollout.**
Ship the exec dashboard and per-brand views. Add the approval workflow for any
customer-facing action. Run a live shadow week, measure **time-to-detect** and
**% defects caught before review-spike**, then template onboarding so a new
brand is live in < 1 day. Roll toward all 30+ brands.

**MVP success metrics:** median time-to-detect a defect < 30 min; ≥95% safety
recall; ≥1 real recurring-vendor issue caught cross-brand; daily digest adopted
by every brand lead.

---

## Repo structure

```
think9/
├── main.py                     # runnable demo entrypoint
├── export_pdf.py               # HTML dashboard -> print-quality PDF
├── build_submission.py         # full submission doc (approach + code + screenshot) -> PDF
├── data/sample_feedback.json   # 31 signals across 6 brands
├── output/report.html          # generated dashboard
├── output/Think9-Pulse-Report.pdf        # exported dashboard PDF
├── output/Think9-Pulse-Submission.pdf    # full submission PDF
├── src/think9_pulse/
│   ├── schema.py               # unified Feedback model
│   ├── llm.py                  # LLM adapter + offline fallback
│   ├── pipeline.py             # orchestrator
│   └── agents/
│       ├── ingestion.py        # 1. normalize
│       ├── classifier.py       # 2. sentiment/category/severity
│       ├── aggregator.py       # 3. cluster + priority
│       ├── triage.py           # 4. P0/P1/Growth + routing
│       └── reporter.py         # 5. digest + HTML dashboard
└── docs/
    ├── ARCHITECTURE.md
    └── 30-DAY-ROADMAP.md
```

**Requirements:** Python 3.10+. No packages required for the demo. `openai` is
optional (see `requirements.txt`) only if you want live-LLM classification.
