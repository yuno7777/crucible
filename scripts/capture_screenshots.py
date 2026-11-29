"""Capture crisp 1920x1080 (1080p) screenshots of the live CRUCIBLE dashboard for README.md."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS_DIR = Path("docs") / "assets"
DASHBOARD_URL = "http://localhost:3000"


def capture() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            color_scheme="dark",
        )
        page = context.new_page()
        page.goto(DASHBOARD_URL, wait_until="networkidle")

        # Wait until live Pareto & Safety telemetry has rendered
        page.wait_for_selector("text=H3_retry_capped_routed", timeout=20000)
        page.wait_for_selector("text=OTLP Span Waterfall", timeout=20000)
        page.wait_for_timeout(800)

        # 1. Top view: Header + Binary Safety Gate Banner + Pareto Frontier Chart
        shot_1 = ASSETS_DIR / "dashboard_pareto_1080p.png"
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(300)
        page.screenshot(path=str(shot_1), full_page=False)

        # 2. Failure Autopsy view (pgvector clusters) — align cleanly to top of viewport
        shot_2 = ASSETS_DIR / "dashboard_autopsy_1080p.png"
        page.evaluate(
            """() => {
                const h = Array.from(document.querySelectorAll('h3')).find(el => el.textContent.includes('Semantic Failure Autopsy'));
                if (h) { const card = h.closest('.glass-card') || h; card.scrollIntoView({block: 'start'}); window.scrollBy(0, -24); }
            }"""
        )
        page.wait_for_timeout(350)
        page.screenshot(path=str(shot_2), full_page=False)

        # 3. Trace Explorer & Sandbox State-Diff Replay view — align cleanly to top of viewport
        shot_3 = ASSETS_DIR / "dashboard_trace_replay_1080p.png"
        page.evaluate(
            """() => {
                const h = Array.from(document.querySelectorAll('h3')).find(el => el.textContent.includes('Multi-Turn Trace Explorer'));
                if (h) { const card = h.closest('.glass-card') || h; card.scrollIntoView({block: 'start'}); window.scrollBy(0, -24); }
            }"""
        )
        page.wait_for_timeout(350)
        page.screenshot(path=str(shot_3), full_page=False)

        browser.close()

    for path in (shot_1, shot_2, shot_3):
        print(f"Captured {path.as_posix()} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    capture()
