"""Export the generated dashboard (output/report.html) to a print-quality PDF.

Uses a locally installed Chromium browser (Edge or Chrome) in headless mode, so
there are no Python dependencies. Run `python main.py` first to build the HTML.

    python export_pdf.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
HTML = ROOT / "output" / "report.html"
PDF = ROOT / "output" / "Think9-Pulse-Report.pdf"

_CANDIDATES = [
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
    for c in _CANDIDATES:
        if Path(c).exists():
            return c
    return None


def main() -> None:
    if not HTML.exists():
        sys.exit("output/report.html not found. Run `python main.py` first.")
    browser = find_browser()
    if not browser:
        sys.exit("No Edge/Chrome found. Open output/report.html and print to PDF manually.")

    url = HTML.resolve().as_uri()
    subprocess.run(
        [
            browser, "--headless", "--disable-gpu",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=6000",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={PDF}", url,
        ],
        check=False,
    )
    if PDF.exists():
        print(f"PDF written to: {PDF} ({PDF.stat().st_size} bytes)")
    else:
        sys.exit("PDF generation failed.")


if __name__ == "__main__":
    main()
