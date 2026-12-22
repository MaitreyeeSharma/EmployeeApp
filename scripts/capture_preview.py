"""Capture a full-page screenshot of the running dashboard for the README.

Start the app first (``panel serve app.py``), then run::

    pip install -e ".[capture]" && playwright install chromium
    python scripts/capture_preview.py --output docs/dashboard.png
"""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

DEFAULT_URL = "http://127.0.0.1:5006/app"
DEFAULT_OUTPUT = Path("docs/dashboard.png")
READY_TEXT = "Executive overview"
TIMEOUT_MS = 120_000
SETTLE_MS = 2_000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1500)
    return parser.parse_args()


def capture(url: str, output: Path, width: int, height: int) -> None:
    """Wait for the first chart to render, let animations settle, then screenshot."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_MS)
            page.get_by_text(READY_TEXT, exact=False).first.wait_for(timeout=TIMEOUT_MS)
            page.locator(".plotly").first.wait_for(timeout=TIMEOUT_MS)
            page.wait_for_timeout(SETTLE_MS)
            page.screenshot(path=str(output), full_page=True, animations="disabled")
        finally:
            browser.close()


def main() -> None:
    args = parse_args()
    capture(args.url, args.output, args.width, args.height)
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
