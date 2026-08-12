"""Reporting Agent.

Renders the triaged output into (a) a console executive digest and (b) a
self-contained HTML dashboard. No templating dependency - plain string
building keeps the prototype runnable on a bare Python install.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import datetime
from pathlib import Path

from ..schema import Feedback
from .aggregator import Issue
from .triage import Alert

# Single restrained accent (terracotta) expressed only in shades, plus a warm
# neutral for growth. Keeps the report editorial and calm rather than "rainbow".
_LEVEL_COLOR = {"P0": "#8a2e12", "P1": "#bc6b4a", "GROWTH": "#7a756a"}


def console_digest(items: list[Feedback], alerts: list[Alert]) -> str:
    lines: list[str] = []
    p0 = [a for a in alerts if a.level == "P0"]
    p1 = [a for a in alerts if a.level == "P1"]
    growth = [a for a in alerts if a.level == "GROWTH"]
    brands = sorted({i.brand for i in items})

    lines.append("=" * 68)
    lines.append("THINK9 PULSE - DAILY FEEDBACK & QUALITY DIGEST")
    lines.append(f"Analyzed {len(items)} signals across {len(brands)} brands")
    lines.append(f"P0 urgent: {len(p0)}  |  P1 review: {len(p1)}  |  Growth: {len(growth)}")
    lines.append("=" * 68)

    for bucket, title in ((p0, "P0 - URGENT"), (p1, "P1 - REVIEW"), (growth, "GROWTH SIGNALS")):
        if not bucket:
            continue
        lines.append(f"\n### {title}")
        for a in bucket:
            lines.append(f"  [{a.level}] {a.headline}")
            lines.append(f"        -> owner: {a.owner}")
            lines.append(f"        -> action: {a.action}")
    lines.append("")
    return "\n".join(lines)


def _esc(s: str) -> str:
    return html.escape(s)


def render_html(items: list[Feedback], issues: list[Issue], alerts: list[Alert],
                out_path: str | Path, live_llm: bool) -> Path:
    brands = sorted({i.brand for i in items})
    sent = Counter(i.sentiment for i in items)
    total = len(items)
    mode = "LLM (live)" if live_llm else "Offline rule engine"

    def level_label(level: str) -> str:
        return {"P0": "Urgent", "P1": "Review", "GROWTH": "Growth"}[level]

    def alert_card(a: Alert) -> str:
        color = _LEVEL_COLOR[a.level]
        ev = "".join(f"<li>{_esc(e)}</li>" for e in a.evidence)
        return f"""
        <article class="card" style="--accent:{color}">
          <div class="card-top">
            <span class="pill" style="color:{color};border-color:{color}">
              {a.level} · {level_label(a.level)}</span>
            <span class="brand">{_esc(a.brand)}</span>
            <span class="dot">·</span>
            <span class="muted">{_esc(a.category.replace('_',' '))}</span>
            <span class="prio">priority {a.priority}</span>
          </div>
          <h3 class="headline">{_esc(a.headline)}</h3>
          <dl class="meta">
            <div><dt>Owner</dt><dd>{_esc(a.owner)}</dd></div>
            <div><dt>Recommended action</dt><dd>{_esc(a.action)}</dd></div>
          </dl>
          <details><summary>Evidence ({len(a.evidence)})</summary><ul>{ev}</ul></details>
        </article>"""

    def issue_row(i: Issue) -> str:
        top_themes = ", ".join(
            t for t, _ in sorted(i.themes.items(), key=lambda x: -x[1])[:4]
        )
        return f"""
        <tr>
          <td class="strong">{_esc(i.brand)}</td>
          <td>{_esc(i.category.replace('_',' '))}</td>
          <td class="num">{i.count}</td>
          <td class="num">{i.max_severity}</td>
          <td class="num">{i.negative}</td>
          <td class="num">{i.positive}</td>
          <td class="muted">{_esc(", ".join(sorted(i.sources)))}</td>
          <td class="muted">{_esc(top_themes)}</td>
          <td class="num strong">{i.priority}</td>
        </tr>"""

    alert_html = "".join(alert_card(a) for a in alerts) or "<p class='muted'>No alerts today.</p>"
    issue_html = "".join(issue_row(i) for i in issues)
    p0 = sum(1 for a in alerts if a.level == "P0")
    p1 = sum(1 for a in alerts if a.level == "P1")
    gr = sum(1 for a in alerts if a.level == "GROWTH")

    def kpi(n, label, color=None) -> str:
        style = f' style="color:{color}"' if color else ""
        return (f'<div class="kpi"><div class="n"{style}>{n}</div>'
                f'<div class="l">{label}</div></div>')

    kpis = "".join([
        kpi(total, "Signals"),
        kpi(len(brands), "Brands"),
        kpi(p0, "Urgent", _LEVEL_COLOR["P0"]),
        kpi(p1, "Review", _LEVEL_COLOR["P1"]),
        kpi(gr, "Growth"),
        kpi(f"{sent.get('negative',0)} / {sent.get('positive',0)}", "Neg / Pos"),
    ])

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Think9 Pulse — Feedback &amp; Quality Digest</title>
<style>
  :root {{
    --paper:#faf7f1; --panel:#ffffff; --ink:#1b1a17; --ink-soft:#6c675e;
    --hair:#e7e1d6; --hair-soft:#f0ebe1;
    --serif:"Georgia","Times New Roman",serif;
    --sans:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  }}
  * {{ box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
  html,body {{ margin:0; background:var(--paper); color:var(--ink);
    font-family:var(--sans); font-size:15px; line-height:1.55; }}
  .sheet {{ max-width:920px; margin:0 auto; padding:56px 40px 72px; }}

  header {{ border-bottom:1px solid var(--ink); padding-bottom:24px; margin-bottom:36px; }}
  .eyebrow {{ font-size:12px; letter-spacing:3px; text-transform:uppercase;
    color:var(--ink-soft); margin:0 0 14px; }}
  h1 {{ font-family:var(--serif); font-weight:600; font-size:38px; line-height:1.1;
    letter-spacing:-.5px; margin:0 0 14px; }}
  .lede {{ color:var(--ink-soft); font-size:14px; margin:0; }}

  .kpis {{ display:grid; grid-template-columns:repeat(6,1fr);
    border:1px solid var(--hair); border-radius:2px; background:var(--panel);
    margin:0 0 44px; overflow:hidden; }}
  .kpi {{ padding:18px 16px; border-right:1px solid var(--hair-soft); }}
  .kpi:last-child {{ border-right:0; }}
  .kpi .n {{ font-family:var(--serif); font-size:26px; line-height:1; }}
  .kpi .l {{ font-size:10.5px; letter-spacing:1.2px; text-transform:uppercase;
    color:var(--ink-soft); margin-top:8px; }}

  h2 {{ font-family:var(--serif); font-weight:600; font-size:15px;
    letter-spacing:2px; text-transform:uppercase; color:var(--ink);
    margin:0 0 18px; padding-bottom:10px; border-bottom:1px solid var(--hair); }}
  section {{ margin-bottom:48px; }}

  .card {{ background:var(--panel); border:1px solid var(--hair);
    border-left:3px solid var(--accent); border-radius:2px;
    padding:18px 20px; margin-bottom:14px; break-inside:avoid; }}
  .card-top {{ display:flex; align-items:baseline; gap:10px; flex-wrap:wrap;
    font-size:13px; }}
  .pill {{ font-size:10.5px; letter-spacing:1px; text-transform:uppercase;
    font-weight:600; border:1px solid; border-radius:20px; padding:2px 10px; }}
  .brand {{ font-weight:600; }}
  .dot {{ color:var(--ink-soft); }}
  .muted {{ color:var(--ink-soft); }}
  .prio {{ margin-left:auto; color:var(--ink-soft); font-size:12px;
    font-variant-numeric:tabular-nums; }}
  .headline {{ font-family:var(--serif); font-weight:600; font-size:17px;
    margin:12px 0 12px; }}
  dl.meta {{ margin:0; display:grid; gap:6px; }}
  dl.meta div {{ display:grid; grid-template-columns:150px 1fr; gap:12px; }}
  dl.meta dt {{ font-size:11px; letter-spacing:1px; text-transform:uppercase;
    color:var(--ink-soft); margin:0; padding-top:1px; }}
  dl.meta dd {{ margin:0; font-size:13.5px; }}
  details {{ margin-top:12px; font-size:13px; color:var(--ink-soft); }}
  summary {{ cursor:pointer; letter-spacing:.3px; }}
  details ul {{ margin:10px 0 0; padding-left:18px; }}
  details li {{ margin-bottom:6px; }}

  table {{ width:100%; border-collapse:collapse; font-size:13px;
    background:var(--panel); border:1px solid var(--hair); }}
  th, td {{ padding:10px 12px; text-align:left; border-bottom:1px solid var(--hair-soft); }}
  th {{ font-size:10.5px; letter-spacing:1px; text-transform:uppercase;
    color:var(--ink-soft); font-weight:600; border-bottom:1px solid var(--hair); }}
  tr:last-child td {{ border-bottom:0; }}
  tbody tr:nth-child(even) {{ background:#fcfaf5; }}
  td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .strong {{ font-weight:600; color:var(--ink); }}

  footer {{ border-top:1px solid var(--hair); padding-top:18px;
    color:var(--ink-soft); font-size:11.5px; letter-spacing:.2px; }}

  @media print {{ .sheet {{ padding:24px 8px; max-width:none; }} }}
</style></head>
<body>
<div class="sheet">
  <header>
    <p class="eyebrow">Think9 Pulse</p>
    <h1>Customer Feedback &amp; Product&nbsp;Quality Digest</h1>
    <p class="lede">{total} signals · {len(brands)} brands · classifier: {mode}
      · generated {datetime.now():%d %b %Y, %H:%M}</p>
  </header>

  <div class="kpis">{kpis}</div>

  <section>
    <h2>Action Queue</h2>
    {alert_html}
  </section>

  <section>
    <h2>Issue Clusters — All Brands</h2>
    <table>
      <thead>
      <tr><th>Brand</th><th>Category</th><th class="num">Vol</th>
      <th class="num">Sev</th><th class="num">Neg</th><th class="num">Pos</th>
      <th>Channels</th><th>Themes</th><th class="num">Priority</th></tr>
      </thead>
      <tbody>{issue_html}</tbody>
    </table>
  </section>

  <footer>
    Signals → classify → cluster → triage → route.
    Human-in-the-loop approval precedes any customer-facing action.
    Think9 Pulse · Autonomous Customer Feedback &amp; Product Quality Hub.
  </footer>
</div>
</body></html>"""

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
