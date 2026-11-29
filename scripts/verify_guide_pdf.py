"""Automated layout, integrity, and visual preview verification for docs/CRUCIBLE_GUIDE.pdf."""

from __future__ import annotations

import json
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader

PDF_PATH = Path("docs") / "CRUCIBLE_GUIDE.pdf"
PREVIEW_DIR = Path("artifacts") / "pdf_preview"


def verify_pdf() -> None:
    assert PDF_PATH.exists(), f"Missing {PDF_PATH}"
    size_bytes = PDF_PATH.stat().st_size
    assert size_bytes > 30_000, f"PDF too small ({size_bytes} bytes)"

    report = json.loads(
        Path("artifacts/benchmarks/latest_report.json").read_text(encoding="utf-8")
    )
    calib = json.loads(
        Path("artifacts/benchmarks/judge_calibration.json").read_text(encoding="utf-8")
    )

    reader = PdfReader(str(PDF_PATH))
    num_pages = len(reader.pages)
    assert 6 <= num_pages <= 10, f"Expected 6-10 pages, got {num_pages}"

    all_text_parts: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        assert len(txt) > 80, f"Page {idx} appears blank or nearly empty ({len(txt)} chars)"
        all_text_parts.append(txt)

    full_text = "\n".join(all_text_parts)

    # Confirm zero placeholder tokens
    for bad in ("TODO", "TBD", "NaN", "undefined"):
        assert bad not in full_text, f"Found forbidden token '{bad}' in PDF text"

    # Confirm real measured numbers appear verbatim
    h0 = next(h for h in report["harnesses"] if h["harness_id"] == "H0_baseline")
    h3 = next(h for h in report["harnesses"] if h["harness_id"] == "H3_retry_capped_routed")
    expected_snippets = [
        f"{report['total_trajectories']}",
        f"{h0['pass_pow_k'] * 100:.1f}%",
        f"{h3['pass_pow_k'] * 100:.1f}%",
        f"${h3['cost_per_success_usd']:.5f}",
        f"{calib['cohen_kappa']:.4f}",
    ]
    for snip in expected_snippets:
        assert snip in full_text, f"Expected measured metric '{snip}' not found in PDF"

    # Render every page to PNG via pypdfium2 for visual verification
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(PDF_PATH))
    for i in range(len(doc)):
        page = doc[i]
        bitmap = page.render(scale=1.5)
        pil_img = bitmap.to_pil()
        out_png = PREVIEW_DIR / f"page_{i + 1}.png"
        pil_img.save(out_png)
        assert out_png.stat().st_size > 10_000, f"Rendered PNG {out_png} looks empty"
    doc.close()

    print(
        f"PDF VERIFIED OK: {PDF_PATH} ({size_bytes:,} bytes, {num_pages} pages, "
        f"{num_pages} preview PNGs rendered to {PREVIEW_DIR.as_posix()})"
    )


if __name__ == "__main__":
    verify_pdf()
