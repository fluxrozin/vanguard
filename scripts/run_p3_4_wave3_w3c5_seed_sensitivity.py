#!/usr/bin/env python3
"""P3-4 第3波 W3-C5 — seed 感度バッチ."""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import structlog
import tomli_w

from vanguard.analysis.p3_4_wave3_layer1_ablation import (
    DEFAULT_BASELINE_CONFIG,
    DEFAULT_WORK_ROOT,
    WAVE3_CANDIDATES,
    _collect_run_metrics,
    _latest_run_dir,
    _verdict,
    build_wave3_inventory,
    write_candidate_config,
)
from vanguard.analysis.profitability_runner import run as run_profitability_backtest

logger = structlog.get_logger()

DEFAULT_SEEDS: tuple[int, ...] = (42, 43, 44, 45, 46)
W3C5_SPEC = next(c for c in WAVE3_CANDIDATES if c.candidate_id == "W3-C5")
DEFAULT_OUTPUT_JSON = DEFAULT_WORK_ROOT / "w3c5_seed_sensitivity_20260621.json"
DEFAULT_EVIDENCE_MD = Path("docs/analysis/evidence/p3_4_wave3_w3c5_seed_sensitivity_20260621.md")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="W3-C5 seed 感度 — Layer1 shadow WF")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--baseline-config", type=Path, default=DEFAULT_BASELINE_CONFIG)
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_EVIDENCE_MD)
    parser.add_argument("--skip-baseline", action="store_true", default=True)
    return parser.parse_args()


def _write_seeded_config(*, base_config: Path, seed: int, output_path: Path) -> Path:
    base_dict = tomllib.loads(base_config.read_text(encoding="utf-8"))
    base_dict["seed"] = seed
    run_section = base_dict.setdefault("run", {})
    if isinstance(run_section, dict):
        run_section["name"] = f"p3_4_wave3_w3c5_mining_seed{seed}"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(tomli_w.dumps(base_dict), encoding="utf-8")
    return output_path


def run_seed_sensitivity(args: argparse.Namespace) -> dict[str, object]:
    build_wave3_inventory(work_root=args.work_root, baseline_config=args.baseline_config)
    base_dict = tomllib.loads(args.baseline_config.read_text(encoding="utf-8"))
    baseline_run_name = str(base_dict.get("run", {}).get("name", "p3_4_wave3_baseline"))

    if not args.skip_baseline:
        run_profitability_backtest(config_path=args.baseline_config, output_root=args.output_root)
    baseline_dir = _latest_run_dir(args.output_root, baseline_run_name)
    baseline_metrics = _collect_run_metrics(baseline_dir)
    baseline_ll = baseline_metrics.get("mean_logloss_calibrated")
    if baseline_ll is None:
        msg = "baseline mean_logloss_calibrated が取得できない"
        raise RuntimeError(msg)
    baseline_ndcg = baseline_metrics.get("ndcg_at_3_mean")

    seed_rows: list[dict[str, object]] = []
    for seed in args.seeds:
        config_path = args.work_root / "configs" / f"w3c5_mining_seed{seed}.toml"
        write_candidate_config(
            baseline_config=args.baseline_config,
            spec=W3C5_SPEC,
            output_path=config_path,
        )
        _write_seeded_config(base_config=config_path, seed=seed, output_path=config_path)
        cand_dict = tomllib.loads(config_path.read_text(encoding="utf-8"))
        run_name = str(cand_dict.get("run", {}).get("name", f"w3c5_seed{seed}"))
        logger.info("w3c5_seed_start", seed=seed, config=str(config_path))
        run_profitability_backtest(config_path=config_path, output_root=args.output_root)
        run_dir = _latest_run_dir(args.output_root, run_name)
        metrics = _collect_run_metrics(run_dir)
        cand_ll = metrics.get("mean_logloss_calibrated")
        if cand_ll is None:
            msg = f"seed={seed} mean_logloss_calibrated が取得できない"
            raise RuntimeError(msg)
        verdict = _verdict(
            baseline_logloss=float(baseline_ll),
            candidate_logloss=float(cand_ll),
            baseline_ndcg3=baseline_ndcg if isinstance(baseline_ndcg, float) else None,
            candidate_ndcg3=metrics.get("ndcg_at_3_mean") if isinstance(metrics.get("ndcg_at_3_mean"), float) else None,
        )
        seed_rows.append({"seed": seed, "config_path": str(config_path), **metrics, **verdict})

    pass_count = sum(1 for r in seed_rows if r.get("stage_a_verdict") == "PASS")
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": "p3_4_wave3_w3c5_seed_sensitivity",
        "baseline_config": str(args.baseline_config),
        "baseline_metrics": baseline_metrics,
        "seeds": list(args.seeds),
        "seed_results": seed_rows,
        "pass_count": pass_count,
        "n_seeds": len(seed_rows),
        "sensitivity_verdict": "stable" if pass_count == len(seed_rows) else "unstable",
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_evidence_md(args.md_path, artifact)
    logger.info("w3c5_seed_complete", pass_count=pass_count, n=len(seed_rows))
    return artifact


def _write_evidence_md(path: Path, artifact: dict[str, object]) -> None:
    rows = artifact.get("seed_results", [])
    lines = [
        "# P3-4 W3-C5 — seed 感度 — 2026-06-21",
        "",
        "## 要点",
        "",
        f"- **pass_count**: {artifact.get('pass_count')}/{artifact.get('n_seeds')}",
        f"- **sensitivity_verdict**: {artifact.get('sensitivity_verdict')}",
        f"- **JSON**: `{artifact.get('output_json', DEFAULT_OUTPUT_JSON)}`",
        "",
        "## 1. seed 別結果",
        "",
        "| seed | logloss_rel_improvement | stage_a | ndcg_delta |",
        "| ---- | ----------------------- | ------- | ---------- |",
    ]
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                continue
            seed_row = cast(dict[str, object], row)
            lines.append(
                f"| {seed_row.get('seed')} | {seed_row.get('logloss_rel_improvement')} | "
                f"{seed_row.get('stage_a_verdict')} | {seed_row.get('ndcg_delta')} |"
            )
    lines.extend(["", "## 2. 更新履歴", "", "| 日付 | 内容 |", "| ---- | ---- |", "| 2026-06-21 | 初版 |", ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = _parse_args()
    artifact = run_seed_sensitivity(args)
    artifact["output_json"] = str(args.output_json)
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
