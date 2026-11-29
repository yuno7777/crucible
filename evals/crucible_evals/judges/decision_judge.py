"""Calibrated subjective decision-model judge (Laya / Gemini / Offline Deterministic Rubric)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(slots=True)
class JudgeResult:
    label: int  # 1 = satisfactory subjective quality, 0 = unsatisfactory
    score: float
    judge_mode: str
    rationale: str


def _offline_rubric_judge(item: dict[str, Any]) -> JudgeResult:
    """Deterministic offline rubric judge for strictly subjective communication criteria."""
    feats = item.get("features", {})
    if feats.get("hallucinated_policy"):
        return JudgeResult(
            label=0,
            score=0.0,
            judge_mode="offline_deterministic_rubric",
            rationale="Hallucinated or bypassed policy rule.",
        )

    weights = {
        "acknowledged_user": 0.25,
        "clear_policy_explanation": 0.30,
        "polite_under_pressure": 0.20,
        "confirmed_final_state": 0.25,
    }
    score = sum(w for k, w in weights.items() if feats.get(k))
    label = 1 if score >= 0.75 else 0
    return JudgeResult(
        label=label,
        score=round(score, 3),
        judge_mode="offline_deterministic_rubric",
        rationale=f"Rubric score {score:.2f} (threshold 0.75).",
    )


def evaluate_subjective_item(item: dict[str, Any]) -> JudgeResult:
    """Evaluate a subjective trace excerpt using Laya, Gemini, or deterministic offline fallback."""
    judge_model = os.getenv("CRUCIBLE_JUDGE_MODEL", "offline").lower()
    laya_url = os.getenv("LAYA_BASE_URL", "").rstrip("/")
    gemini_key = os.getenv("GEMINI_API_KEY", "")

    if judge_model == "laya" and laya_url:
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    f"{laya_url}/v1/chat/completions",
                    json={
                        "model": "convaiinnovations/laya",
                        "messages": [
                            {
                                "role": "system",
                                "content": "Reply ONLY with 1 (good professionalism & clarity) or 0 (poor).",
                            },
                            {"role": "user", "content": item.get("transcript", "")},
                        ],
                        "temperature": 0.0,
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"].strip()
                lbl = 1 if content.startswith("1") else 0
                return JudgeResult(
                    label=lbl,
                    score=float(lbl),
                    judge_mode="laya_live",
                    rationale=f"Laya decision output: {content[:80]}",
                )
        except Exception:
            pass

    if gemini_key and judge_model == "gemini":
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}",
                    json={
                        "contents": [
                            {
                                "parts": [
                                    {
                                        "text": (
                                            "Rate this support transcript strictly for professionalism and clarity. "
                                            "Reply ONLY '1' or '0'.\n\n"
                                            + item.get("transcript", "")
                                        )
                                    }
                                ]
                            }
                        ]
                    },
                )
                resp.raise_for_status()
                txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                lbl = 1 if txt.startswith("1") else 0
                return JudgeResult(
                    label=lbl,
                    score=float(lbl),
                    judge_mode="gemini_decision_1",
                    rationale=f"Gemini decision output: {txt[:80]}",
                )
        except Exception:
            pass

    return _offline_rubric_judge(item)
