"""Compute Cohen's kappa and confusion metrics for the active subjective judge."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sklearn.metrics import cohen_kappa_score, confusion_matrix, precision_score, recall_score

from crucible_evals.judges.decision_judge import evaluate_subjective_item

DEFAULT_CALIBRATION_PATH = Path("evals") / "data" / "human_calibration_set.jsonl"
DEFAULT_OUTPUT_PATH = Path("artifacts") / "benchmarks" / "judge_calibration.json"


def run_calibration(
    calibration_path: Path = DEFAULT_CALIBRATION_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> dict[str, Any]:
    lines = [
        line.strip()
        for line in calibration_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    items = [json.loads(line) for line in lines]

    y_true: list[int] = []
    y_pred: list[int] = []
    judge_mode = "offline_deterministic_rubric"

    for item in items:
        res = evaluate_subjective_item(item)
        judge_mode = res.judge_mode
        y_true.append(int(item["human_label"]))
        y_pred.append(int(res.label))

    kappa = float(cohen_kappa_score(y_true, y_pred))
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    accuracy = sum(1 for a, b in zip(y_true, y_pred) if a == b) / max(1, len(y_true))

    report = {
        "judge_mode": judge_mode,
        "dataset_path": str(calibration_path.as_posix()),
        "sample_count": len(items),
        "cohen_kappa": round(kappa, 4),
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    report = run_calibration()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
