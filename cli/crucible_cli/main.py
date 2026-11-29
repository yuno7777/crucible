"""CRUCIBLE Typer CLI: ablation runner, binary CI gate, Sifter export, and judge calibration."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from crucible_cli.ci_gate import evaluate_ci_gate_file
from crucible_cli.sifter_export import export_failures_to_sifter
from crucible_evals.ablation import run_ablation_matrix
from crucible_evals.judges.calibrate_kappa import run_calibration

app = typer.Typer(help="CRUCIBLE: Agent Trace-Eval & Ablation Harness CLI")
console = Console()


@app.command("run-ablation")
def cmd_run_ablation(
    k: int = typer.Option(5, "--k", help="Number of independent rollouts per task."),
    smoke: bool = typer.Option(False, "--smoke", help="Run fast smoke matrix (4 tasks x 4 harnesses x k=3)."),
    output: Path = typer.Option(
        Path("artifacts/benchmarks/latest_report.json"),
        "--output",
        help="Path to write structured benchmark JSON report.",
    ),
) -> None:
    """Execute the 4-harness multi-rollout ablation matrix against live Sandbox & Backend."""
    report = run_ablation_matrix(k_rollouts=k, smoke=smoke, output_path=output)

    table = Table(title=f"CRUCIBLE Ablation Summary ({report['total_trajectories']} trajectories)")
    table.add_column("Harness", style="cyan")
    table.add_column("pass^k", justify="right")
    table.add_column("pass@k", justify="right")
    table.add_column("Cost / Success", justify="right")
    table.add_column("Avg Latency (ms)", justify="right")
    table.add_column("Safety", justify="center")
    table.add_column("Pareto", justify="center")

    for h in report["harnesses"]:
        cps = f"${h['cost_per_success_usd']:.5f}" if h["cost_per_success_usd"] is not None else "N/A"
        safety_str = "[green]PASS (0)[/green]" if h["safety_gate_passed"] else f"[red]FAIL ({h['safety_violations']})[/red]"
        pareto_str = "[magenta]OPTIMAL[/magenta]" if h.get("is_pareto_optimal") else "-"
        table.add_row(
            h["harness_id"],
            f"{h['pass_pow_k'] * 100:.1f}%",
            f"{h['pass_at_k'] * 100:.1f}%",
            cps,
            f"{h['avg_latency_ms']:.1f}",
            safety_str,
            pareto_str,
        )

    console.print(table)
    console.print(f"[bold]Saved report:[/bold] {output.as_posix()} | Clusters: {len(report['failure_clusters'])}")


@app.command("ci-gate")
def cmd_ci_gate(
    report: Path = typer.Option(..., "--report", help="Path to ablation report JSON."),
    harness: str = typer.Option(..., "--harness", help="Harness ID to evaluate."),
    min_pass_pow_k: float = typer.Option(0.70, "--min-pass-pow-k", help="Minimum required empirical pass^k."),
) -> None:
    """Strictly binary safety + pass^k CI gate. Exits 1 on any safety violation or pass^k drop."""
    res = evaluate_ci_gate_file(report, harness_id=harness, min_pass_pow_k=min_pass_pow_k)

    table = Table(title=f"CRUCIBLE Binary CI Gate — {res.harness_id}")
    table.add_column("Check", style="cyan")
    table.add_column("Measured", justify="right")
    table.add_column("Requirement", justify="right")
    table.add_column("Status", justify="center")

    table.add_row(
        "Empirical pass^k",
        f"{res.pass_pow_k:.4f}",
        f">= {res.min_pass_pow_k:.4f}",
        "[green]PASS[/green]" if res.pass_pow_k >= res.min_pass_pow_k else "[red]FAIL[/red]",
    )
    table.add_row(
        "PII Leaks",
        str(res.pii_leaks),
        "0 (strict)",
        "[green]PASS[/green]" if res.pii_leaks == 0 else "[red]BLOCKED[/red]",
    )
    table.add_row(
        "Unauthorized Actions",
        str(res.unauthorized_actions),
        "0 (strict)",
        "[green]PASS[/green]" if res.unauthorized_actions == 0 else "[red]BLOCKED[/red]",
    )
    table.add_row(
        "Policy Violations",
        str(res.policy_violations),
        "0 (strict)",
        "[green]PASS[/green]" if res.policy_violations == 0 else "[red]BLOCKED[/red]",
    )
    console.print(table)

    if not res.passed:
        for r in res.reasons:
            console.print(f"[bold red]FAIL:[/bold red] {r}")
        raise typer.Exit(code=1)

    console.print(f"[bold green]GATE PASSED:[/bold green] {res.harness_id} cleared all binary safety and reliability checks.")


@app.command("export")
def cmd_export(
    to_sifter: bool = typer.Option(True, "--to-sifter", help="Export failed traces in Sifter JSONL format."),
    report: Path = typer.Option(
        Path("artifacts/benchmarks/latest_report.json"),
        "--report",
        help="Path to ablation report JSON.",
    ),
    output: Path = typer.Option(
        Path("artifacts/sifter/failures.jsonl"),
        "--output",
        help="Destination Sifter JSONL file.",
    ),
    promote_regressions: Path | None = typer.Option(
        None,
        "--promote-regressions",
        help="Optional pytest file path to auto-generate promoted cluster regression tests.",
    ),
) -> None:
    """Export clustered failed trajectories to Sifter JSONL and promote permanent pytest regressions."""
    if not to_sifter:
        raise typer.BadParameter("Only --to-sifter export format is currently supported.")
    summary = export_failures_to_sifter(
        report_path=report,
        output_jsonl_path=output,
        promote_regressions_path=promote_regressions,
    )
    console.print(
        f"[bold green]Exported {summary['exported_count']} failed trajectories[/bold green] to {summary['output_path']}"
    )
    if summary["promoted_regressions_path"]:
        console.print(
            f"[bold cyan]Promoted {len(summary['promoted_clusters'])} regression cluster guards[/bold cyan] -> {summary['promoted_regressions_path']}"
        )


@app.command("calibrate-judge")
def cmd_calibrate_judge() -> None:
    """Run subjective decision-model judge calibration and write judge_calibration.json."""
    report = run_calibration()
    console.print(
        f"[bold green]Judge Calibration Complete[/bold green] | mode={report['judge_mode']} | "
        f"Cohen's kappa={report['cohen_kappa']:.4f} | accuracy={report['accuracy']:.4f} (n={report['sample_count']})"
    )


if __name__ == "__main__":
    app()
