# Think9 Pulse — 30-Day MVP Roadmap

Goal: from this prototype to a production MVP running across a first cohort of
Think9 brands, with autonomous daily detection and human-approved action.

## Week 1 — Foundations & one pilot brand
- [ ] Freeze the unified `Feedback` schema (done in prototype) and event bus.
- [ ] Build 2 real connectors: Amazon reviews export + support tool (Zendesk/Freshdesk).
- [ ] Deploy offline classifier + LLM escalation path for **one** pilot brand.
- [ ] Daily digest posted to a Slack channel; exec eyeballs it.
- **Exit:** one brand's feedback read autonomously every morning.

## Week 2 — Intelligence quality
- [ ] Add Instagram/X social connectors.
- [ ] Few-shot / fine-tune the classifier on Think9 Hinglish reviews.
- [ ] Build a hand-labeled eval set; target **≥95% recall on safety** issues.
- [ ] Implement cross-source corroboration scoring in aggregation.
- **Exit:** measurable, trusted classification quality on real data.

## Week 3 — Scale to portfolio + memory
- [ ] Multi-tenant the pipeline across 5–8 brands (config-driven onboarding).
- [ ] Stand up Portfolio Quality Memory (Postgres + pgvector) for recurrence/dedup.
- [ ] Auto-open Jira tickets with owner routing; PagerDuty for P0.
- **Exit:** first real cross-brand recurring-vendor issue caught automatically.

## Week 4 — Human-in-the-loop + dashboard + rollout
- [ ] Ship exec + per-brand dashboard (Next.js).
- [ ] Add approval workflow for any customer-facing action / recall.
- [ ] Run a live shadow week; measure time-to-detect and %-caught-before-spike.
- [ ] Template onboarding so a new brand is live in < 1 day; begin full rollout.
- **Exit:** MVP adopted by every pilot brand lead; ready to scale to 30+.

## MVP success metrics
- Median time-to-detect a defect: **< 30 minutes** (from days).
- Safety-issue recall: **≥ 95%**.
- **≥ 1** recurring cross-brand vendor/defect issue caught.
- Daily digest adopted by 100% of pilot brand leads.

## Team & effort (indicative)
- 1 ML/AI engineer (classifier, memory), 1 backend engineer (connectors,
  orchestration), 0.5 frontend (dashboard), 0.5 PM/analyst (labeling, rollout).
