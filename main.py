"""Think9 Pulse - runnable demo entrypoint.

Usage:
    python main.py                     # uses data/sample_feedback.json
    python main.py path/to/data.json   # custom dataset

Runs the full agent pipeline and writes output/report.html. Works with zero
dependencies and zero API keys (offline classifier). Set OPENAI_API_KEY to
switch the classification agent to a live LLM.
"""
from __future__ import annotations

import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from think9_pulse import pipeline  # noqa: E402
from think9_pulse.agents import reporter  # noqa: E402

ROOT = Path(__file__).parent
DEFAULT_DATA = ROOT / "data" / "sample_feedback.json"
OUT_HTML = ROOT / "output" / "report.html"


def main() -> None:
    data_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DATA
    result = pipeline.run(data_path)

    print(reporter.console_digest(result.items, result.alerts))

    out = reporter.render_html(
        result.items, result.issues, result.alerts, OUT_HTML, result.live_llm
    )
    print(f"Dashboard written to: {out}")
    try:
        webbrowser.open(out.as_uri())
    except Exception:
        pass


if __name__ == "__main__":
    main()
