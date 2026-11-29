"""Capture crisp 1920x1080 (1080p) screenshots of the live Astryx CRUCIBLE dashboard for README.md."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS_DIR = Path("docs") / "assets"
DASHBOARD_URL = "http://localhost:3000"


def _scroll_to_heading(page, text_substr: str) -> None:
    page.evaluate(
        """(needle) => {
            const headings = Array.from(document.querySelectorAll('h1, h2, h3, h4'));
            const match = headings.find(el => (el.textContent || '').includes(needle));
            if (match) {
                match.scrollIntoView({block: 'start'});
                window.scrollBy(0, -48);
            }
        }""",
        text_substr,
    )


def capture() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            color_scheme="light",
        )
        page = context.new_page()
        page.goto(DASHBOARD_URL, wait_until="networkidle")

        # Wait until live Pareto, Safety, and Trace telemetry have rendered
        page.wait_for_selector("text=H3_retry_capped_routed", timeout=20000)
        page.wait_for_selector("text=OTLP Span Waterfall", timeout=20000)
        page.wait_for_timeout(900)

        # 1. Top view: Header + Binary Safety Banner + KPI Row + Pareto Frontier
        shot_1 = ASSETS_DIR / "dashboard_pareto_1080p.png"
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(350)
        page.screenshot(path=str(shot_1), full_page=False)

        # 2. Failure Autopsy view (pgvector clusters table)
        shot_2 = ASSETS_DIR / "dashboard_autopsy_1080p.png"
        _scroll_to_heading(page, "Semantic Failure Autopsy")
        page.wait_for_timeout(350)
        page.screenshot(path=str(shot_2), full_page=False)

        # 3. Trace Explorer & Sandbox State-Diff Replay view
        shot_3 = ASSETS_DIR / "dashboard_trace_replay_1080p.png"
        _scroll_to_heading(page, "Multi-Turn Trace Explorer")
        page.wait_for_timeout(350)
        page.screenshot(path=str(shot_3), full_page=False)

        browser.close()

    for path in (shot_1, shot_2, shot_3):
        print(f"Captured {path.as_posix()} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    capture()
