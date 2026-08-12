"""Build the full Think9 Pulse SUBMISSION document (HTML) and export it to PDF.

Unlike `export_pdf.py` (which exports just the live dashboard), this assembles a
complete pitch deliverable:
  * the approach (problem, architecture, agent workflow),
  * a real screenshot of the running dashboard web page,
  * annotated excerpts of the actual codebase (what each part does & why),
  * the implementation plan.

Runs on a bare Python install; uses a local Edge/Chrome only for the screenshot
and PDF steps.

    python build_submission.py
"""
from __future__ import annotations

import html
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src" / "think9_pulse"
OUT = ROOT / "output"
REPORT_HTML = OUT / "report.html"
SHOT_PNG = OUT / "dashboard.png"
SUBMISSION_HTML = OUT / "submission.html"
SUBMISSION_PDF = OUT / "Think9-Pulse-Submission.pdf"

sys.path.insert(0, str(ROOT / "src"))

_BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
]


def find_browser() -> str | None:
    return next((b for b in _BROWSERS if Path(b).exists()), None)


def build_dashboard() -> bool:
    """(Re)generate output/report.html from the live pipeline."""
    from think9_pulse import pipeline
    from think9_pulse.agents import reporter

    result = pipeline.run(ROOT / "data" / "sample_feedback.json")
    reporter.render_html(result.items, result.issues, result.alerts,
                         REPORT_HTML, result.live_llm)
    return True


def capture_screenshot(browser: str) -> bool:
    url = REPORT_HTML.resolve().as_uri()
    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         f"--screenshot={SHOT_PNG}", "--window-size=1240,1150", url],
        check=False,
    )
    return SHOT_PNG.exists()


# --- code excerpt extraction -------------------------------------------------

def extract(rel: str, start: str, end: str) -> str:
    text = (SRC / rel).read_text(encoding="utf-8")
    i = text.index(start)
    j = text.index(end, i) + len(end)
    nl = text.find("\n", j)
    if nl != -1:
        j = nl
    return text[i:j]


# (filename label, source file, start marker, end marker, WHAT, WHY)
EXCERPTS = [
    (
        "schema.py",
        "schema.py",
        "@dataclass\nclass Feedback:",
        "        return d",
        "One unified object that every brand and every channel (Amazon, support "
        "chat, Instagram, X) is normalized into, with slots for the enrichment "
        "agents add later.",
        "At 30+ brands, integration is the hard part. Collapsing everything to a "
        "single contract turns cross-brand aggregation into a simple grouping "
        "key instead of a bespoke pipeline per source.",
    ),
    (
        "agents/classifier.py",
        "agents/classifier.py",
        "    # severity 1-5",
        "    fb.severity = severity",
        "Rule-based severity scoring that force-escalates any health/safety "
        "language (mold, allergen, rash, contamination) straight to 5.",
        "A safety issue must never wait for a volume spike to be noticed. The "
        "rules are explainable and run offline, so the system keeps triaging "
        "even if the LLM API is down.",
    ),
    (
        "agents/aggregator.py",
        "agents/aggregator.py",
        "    @property\n    def priority",
        "channel_boost, 2)",
        "The priority score multiplies volume x severity, then boosts it when the "
        "same issue appears on multiple channels at once.",
        "Three identical complaints across Amazon + support + Twitter is a far "
        "stronger defect signal than three on one channel. Corroboration is what "
        "separates a real recall-worthy issue from noise.",
    ),
    (
        "agents/triage.py",
        "agents/triage.py",
        "        if issue.category == \"growth_signal\" or (",
        "            continue  # not alert-worthy",
        "The autonomous triage policy that sorts every issue cluster into P0 "
        "(urgent), P1 (review) or GROWTH, and drops anything not worth an alert.",
        "This is the layer that turns thousands of raw signals into a short, "
        "owner-assigned action queue every morning — the core 'days to minutes' "
        "speed win.",
    ),
    (
        "llm.py",
        "llm.py",
        "    @property\n    def is_live",
        "            return None",
        "A single LLM interface with a transparent offline fallback: no key -> "
        "the rule engine runs; key present -> a model does the classification.",
        "Zero-dependency demo today, and swapping GPT-4o / Claude / a fine-tuned "
        "Think9 model in production is a one-line change that never touches agent "
        "logic.",
    ),
]


def esc(s: str) -> str:
    return html.escape(s)


def code_card(label: str, code: str, what: str, why: str) -> str:
    return f"""
    <figure class="code-figure">
      <div class="editor">
        <div class="chrome"><span class="tl"></span><span class="tl"></span>
          <span class="tl"></span><span class="fname">{esc(label)}</span></div>
        <pre><code>{esc(code)}</code></pre>
      </div>
      <figcaption>
        <p><span class="tag">What</span>{esc(what)}</p>
        <p><span class="tag">Why</span>{esc(why)}</p>
      </figcaption>
    </figure>"""


def build_submission_html() -> None:
    cards = "".join(code_card(lbl, extract(f, s, e), what, why)
                    for lbl, f, s, e, what, why in EXCERPTS)

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Think9 Pulse — Submission</title>
<style>
  :root {{
    --paper:#faf7f1; --panel:#ffffff; --ink:#1b1a17; --ink-soft:#6c675e;
    --hair:#e7e1d6; --hair-soft:#f0ebe1; --accent:#8a2e12;
    --serif:"Georgia","Times New Roman",serif;
    --sans:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    --mono:"SFMono-Regular",Consolas,"Liberation Mono",Menlo,monospace;
  }}
  * {{ box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
  html,body {{ margin:0; background:var(--paper); color:var(--ink);
    font-family:var(--sans); font-size:14.5px; line-height:1.6; }}
  .sheet {{ max-width:900px; margin:0 auto; padding:56px 44px 72px; }}

  .eyebrow {{ font-size:12px; letter-spacing:3px; text-transform:uppercase;
    color:var(--ink-soft); margin:0 0 14px; }}
  h1 {{ font-family:var(--serif); font-weight:600; font-size:40px; line-height:1.08;
    letter-spacing:-.5px; margin:0 0 14px; }}
  .lede {{ color:var(--ink-soft); font-size:15px; margin:0; max-width:64ch; }}
  .cover {{ border-bottom:1px solid var(--ink); padding-bottom:30px; margin-bottom:40px; }}
  .cover .meta {{ margin-top:18px; font-size:12.5px; color:var(--ink-soft);
    letter-spacing:.3px; }}

  h2 {{ font-family:var(--serif); font-weight:600; font-size:15px; letter-spacing:2px;
    text-transform:uppercase; margin:0 0 8px; }}
  .rule {{ height:1px; background:var(--hair); margin:0 0 20px; }}
  section {{ margin-bottom:44px; }}
  p {{ margin:0 0 14px; }}
  strong {{ color:var(--ink); }}
  .num {{ font-family:var(--serif); color:var(--accent); }}

  .pipeline {{ display:flex; align-items:stretch; gap:0; margin:6px 0 8px; }}
  .stage {{ flex:1; background:var(--panel); border:1px solid var(--hair);
    border-radius:2px; padding:12px 10px; text-align:center; }}
  .stage .k {{ font-family:var(--serif); color:var(--accent); font-size:15px; }}
  .stage .t {{ font-size:11px; letter-spacing:.4px; margin-top:4px; }}
  .stage .d {{ font-size:10px; color:var(--ink-soft); margin-top:3px; line-height:1.35; }}
  .arrow {{ align-self:center; color:var(--ink-soft); padding:0 6px; font-size:13px; }}

  .callout {{ border-left:3px solid var(--accent); background:var(--panel);
    border:1px solid var(--hair); border-left:3px solid var(--accent);
    border-radius:2px; padding:14px 18px; margin:18px 0; font-size:13.5px; }}

  figure {{ margin:0 0 26px; break-inside:avoid; }}
  .shot {{ border:1px solid var(--hair); border-radius:3px; overflow:hidden;
    background:var(--panel); }}
  .shot img {{ display:block; width:100%; }}
  figcaption {{ font-size:12px; color:var(--ink-soft); margin-top:8px;
    letter-spacing:.2px; }}

  .code-figure {{ margin:0 0 26px; break-inside:avoid; }}
  .editor {{ background:#1c1b19; border-radius:6px; overflow:hidden;
    box-shadow:0 1px 0 var(--hair); }}
  .chrome {{ display:flex; align-items:center; gap:6px; padding:9px 12px;
    background:#26241f; }}
  .chrome .tl {{ width:9px; height:9px; border-radius:50%; background:#4a463f; }}
  .chrome .fname {{ margin-left:10px; color:#c9c2b4; font-family:var(--mono);
    font-size:11.5px; letter-spacing:.3px; }}
  pre {{ margin:0; padding:14px 16px; overflow:auto; }}
  code {{ font-family:var(--mono); font-size:11.5px; line-height:1.55; color:#e7e2d6;
    white-space:pre; }}
  .code-figure figcaption p {{ margin:6px 0 0; color:var(--ink); font-size:13px; }}
  .tag {{ display:inline-block; min-width:44px; font-size:10px; letter-spacing:1px;
    text-transform:uppercase; color:var(--accent); font-weight:700; margin-right:8px; }}

  table {{ width:100%; border-collapse:collapse; font-size:13px; background:var(--panel);
    border:1px solid var(--hair); margin-top:6px; }}
  th,td {{ padding:9px 12px; text-align:left; border-bottom:1px solid var(--hair-soft);
    vertical-align:top; }}
  th {{ font-size:10.5px; letter-spacing:1px; text-transform:uppercase;
    color:var(--ink-soft); }}
  tr:last-child td {{ border-bottom:0; }}

  footer {{ border-top:1px solid var(--hair); padding-top:18px; color:var(--ink-soft);
    font-size:11.5px; }}
  .page-break {{ break-before:page; }}
  @media print {{ .sheet {{ padding:26px 10px; max-width:none; }} }}
</style></head>
<body>
<div class="sheet">

  <div class="cover">
    <p class="eyebrow">Think9 · AI &amp; Intelligence Challenge</p>
    <h1>Think9 Pulse</h1>
    <p class="lede">An autonomous, multi-agent Customer Feedback &amp; Product
      Quality Hub — a single central intelligence layer that reads every review,
      support chat and social signal across all 30+ brands, every day, and turns
      the noise into a ranked, owner-assigned action queue.</p>
    <p class="meta">Track 5, extended into a portfolio platform · working prototype +
      architecture + 30-day plan · generated {datetime.now():%d %b %Y}</p>
  </div>

  <section>
    <h2>The Problem &amp; Opportunity</h2>
    <div class="rule"></div>
    <p>With one brand, the founder reads the reviews. With <strong>30+</strong>,
      customer truth is buried across Amazon, Flipkart, Instagram, WhatsApp
      support, X and D2C reviews — thousands of signals a day, in Hinglish, in
      dozens of formats. So defects surface late (a mold contamination is found
      when the 1-star reviews pile up), signal stays siloed per brand (the same
      failing packaging vendor looks isolated), and growth hooks — "please launch
      a millet version" said by 200 people — evaporate.</p>
    <p>This needs an <strong>agentic system, not a dashboard</strong>: the input
      is high-volume, multilingual free text that must be understood (intent,
      severity, safety risk), clustered across brands and channels, and routed to
      the right team with a recommended action — continuously, with no human in
      the read loop.</p>
    <div class="callout"><strong>The win:</strong> time-to-detect a product defect
      drops from <span class="num">days</span> to <span class="num">minutes</span>,
      and every brand feeds one compounding, portfolio-wide quality &amp; demand
      memory.</div>
  </section>

  <section>
    <h2>System Architecture &amp; Workflow</h2>
    <div class="rule"></div>
    <p>Think9 Pulse is a chain of specialized agents — each does one job and hands
      a richer object to the next, so every stage is testable, swappable and
      scalable on its own.</p>
    <div class="pipeline">
      <div class="stage"><div class="k">1</div><div class="t">Ingestion</div><div class="d">normalize every source to one schema</div></div>
      <div class="arrow">&rarr;</div>
      <div class="stage"><div class="k">2</div><div class="t">Classification</div><div class="d">sentiment · category · severity · themes</div></div>
      <div class="arrow">&rarr;</div>
      <div class="stage"><div class="k">3</div><div class="t">Aggregation</div><div class="d">cluster by brand × category × channel</div></div>
      <div class="arrow">&rarr;</div>
      <div class="stage"><div class="k">4</div><div class="t">Triage</div><div class="d">P0 / P1 / Growth + owner + action</div></div>
      <div class="arrow">&rarr;</div>
      <div class="stage"><div class="k">5</div><div class="t">Reporting</div><div class="d">digest + dashboard + routing</div></div>
    </div>
    <p style="font-size:12.5px;color:var(--ink-soft);margin-top:10px">A
      human-in-the-loop checkpoint sits before any customer-facing action (public
      reply, refund wave, recall). A portfolio quality memory persists issue
      clusters so recurring vendor/defect patterns are caught across brands.</p>
  </section>

  <section>
    <h2>The Live System — Actual Web Page</h2>
    <div class="rule"></div>
    <p>Running <code style="font-family:var(--mono);font-size:12px">python main.py</code>
      on a realistic 31-signal, 6-brand dataset produces this dashboard. It
      autonomously flagged a <strong>PureSip mold contamination</strong>
      corroborated across support + Amazon + X as a P0, caught a cross-brand
      <strong>cold-chain melt</strong> pattern, and surfaced a
      <strong>millet-variant demand signal</strong> for the roadmap.</p>
    <figure>
      <div class="shot"><img src="dashboard.png" alt="Think9 Pulse dashboard screenshot"></div>
      <figcaption>Screenshot of the generated dashboard (output/report.html) — header,
        KPI strip and the autonomous P0/P1/Growth action queue.</figcaption>
    </figure>
  </section>

  <section>
    <h2>Inside the Codebase — What &amp; Why</h2>
    <div class="rule"></div>
    <p>Five excerpts from the actual prototype (<code style="font-family:var(--mono);font-size:12px">src/think9_pulse/</code>)
      that carry the core ideas.</p>
    {cards}
  </section>

  <section>
    <h2>Implementation Plan</h2>
    <div class="rule"></div>
    <table>
      <tr><th>Layer</th><th>Choice</th><th>Why</th></tr>
      <tr><td>Connectors</td><td>Python + Airbyte / webhooks</td><td>Pull Amazon/Flipkart/social/support into one bus</td></tr>
      <tr><td>Streaming</td><td>Kafka / SQS + Lambda</td><td>Continuous, decoupled, scales per brand</td></tr>
      <tr><td>Orchestration</td><td>LangGraph / state machine</td><td>Deterministic multi-agent chaining with retries</td></tr>
      <tr><td>LLM</td><td>GPT-4o-mini + fine-tuned Hinglish model</td><td>Two-speed: cheap first pass, model on ambiguity</td></tr>
      <tr><td>Memory</td><td>Postgres + pgvector</td><td>Portfolio defect / vendor recurrence memory</td></tr>
      <tr><td>Actions</td><td>Slack · Jira · PagerDuty</td><td>Route to owning teams with HITL approval</td></tr>
    </table>

    <p style="margin-top:20px"><strong>30-day roadmap.</strong>
      <strong>Wk1</strong> — schema + 2 connectors + classifier on one pilot brand,
      daily Slack digest. <strong>Wk2</strong> — social connectors, fine-tune the
      Hinglish classifier, target ≥95% safety recall. <strong>Wk3</strong> —
      multi-tenant across 5–8 brands, stand up the quality memory, auto-open Jira
      + PagerDuty for P0. <strong>Wk4</strong> — dashboard, human-approval
      workflow, shadow week measuring time-to-detect, then &lt;1-day brand
      onboarding toward all 30+.</p>
    <div class="callout"><strong>MVP metrics:</strong> median time-to-detect
      &lt; 30 min · ≥95% safety recall · ≥1 recurring cross-brand vendor issue
      caught · daily digest adopted by every brand lead.</div>
  </section>

  <footer>
    Think9 Pulse · Autonomous Customer Feedback &amp; Product Quality Hub ·
    prototype runs on the Python standard library with zero API keys ·
    signals → classify → cluster → triage → route, human-in-the-loop before action.
  </footer>
</div>
</body></html>"""

    SUBMISSION_HTML.write_text(doc, encoding="utf-8")


def export_pdf(browser: str) -> bool:
    if SUBMISSION_PDF.exists():
        SUBMISSION_PDF.unlink()
    url = SUBMISSION_HTML.resolve().as_uri()
    subprocess.run(
        [browser, "--headless", "--disable-gpu",
         "--run-all-compositor-stages-before-draw", "--virtual-time-budget=8000",
         "--print-to-pdf-no-header", f"--print-to-pdf={SUBMISSION_PDF}", url],
        check=False,
    )
    return SUBMISSION_PDF.exists()


def main() -> None:
    build_dashboard()
    browser = find_browser()
    if not browser:
        sys.exit("No Edge/Chrome found — cannot screenshot or export PDF.")

    if not capture_screenshot(browser):
        sys.exit("Screenshot failed.")
    print(f"Screenshot: {SHOT_PNG} ({SHOT_PNG.stat().st_size} bytes)")

    build_submission_html()
    print(f"Submission HTML: {SUBMISSION_HTML}")

    if export_pdf(browser):
        print(f"Submission PDF: {SUBMISSION_PDF} ({SUBMISSION_PDF.stat().st_size} bytes)")
    else:
        sys.exit("PDF export failed.")


if __name__ == "__main__":
    main()
