"""P5 Phase 5.C 草案: Decision 閾値 4 段階 Shadow スイープ (層 B).

本番 ``decision_score_threshold=0`` を維持し、Shadow TOML または variant ラベルで
0.05 / 0.10 / 0.20 / 0.50 を週次 replay する。P3 Prod GO 前は dry-run モードのみ。

Usage:
    uv run python scripts/run_p5_stage2_shadow_sweep.py --dry-run
    uv run python scripts/run_p5_stage2_shadow_sweep.py --week-labels 2026w10,2026w11
"""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

DEFAULT_THRESHOLDS: tuple[float, ...] = (0.05, 0.10, 0.20, 0.50)
DEFAULT_WEEKS: tuple[str, ...] = ("2026w10", "2026w11", "2026w12", "2026w13")
DEFAULT_PROD_TOML = Path("configs/portfolio/budget_profile_5000_180000.toml")
DEFAULT_META_FALLBACK = Path("artifacts/portfolio_opt/soft_20260525/run_meta.json")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")


@dataclass(frozen=True)
class SweepSpec:
    threshold: float
    variant_suffix: str


def _threshold_specs() -> list[SweepSpec]:
    return [
        SweepSpec(threshold=t, variant_suffix=f"p5_stage2_thr_{str(t).replace('.', '')}") for t in DEFAULT_THRESHOLDS
    ]


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P5 Stage 2 Shadow 閾値スイープ (草案)")
    p.add_argument("--week-labels", default=",".join(DEFAULT_WEEKS))
    p.add_argument("--prod-toml", type=Path, default=DEFAULT_PROD_TOML)
    p.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    p.add_argument("--dry-run", action="store_true", help="コマンド列のみ出力し実行しない")
    p.add_argument(
        "--run-fnr",
        action="store_true",
        help="層 B FNR 集計 (scripts/run_p5_fnr_shadow_layer_b.py) を実行する",
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/decision_dataset/p5_stage2_shadow_sweep_20260527"),
    )
    return p.parse_args()


def _build_rerun_command(
    *,
    week_label: str,
    run_meta_path: Path,
    portfolio_config_path: Path,
    variant_label: str,
) -> list[str]:
    pred = MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"
    return [
        "uv",
        "run",
        "task",
        "analysis:rerun-portfolio-audit-week",
        "--",
        "--week-label",
        week_label,
        "--run-meta-path",
        str(run_meta_path),
        "--predictions-week-path",
        str(pred),
        "--portfolio-config-path",
        str(portfolio_config_path),
        "--variant-label",
        variant_label,
        "--no-sync-run-meta",
    ]


def plan_sweep(*, week_labels: list[str], prod_toml: Path, meta_fallback: Path) -> dict[str, Any]:
    """実行計画を構築する (Shadow TOML 複製は Phase 5.C 本実装で追加)."""
    commands: list[dict[str, Any]] = []
    for week_label in week_labels:
        run_meta = meta_fallback
        weekly_json = MVP_WEEKLY_DIR / f"{week_label}.json"
        if weekly_json.is_file():
            payload = json.loads(weekly_json.read_text(encoding="utf-8"))
            raw = str(payload.get("run_meta_path", "")).strip()
            if raw and Path(raw).is_file():
                run_meta = Path(raw)
        for spec in _threshold_specs():
            variant = f"gate3_p5_{spec.variant_suffix}_{week_label}"
            commands.append(
                {
                    "week_label": week_label,
                    "threshold": spec.threshold,
                    "variant_label": variant,
                    "note": (
                        "decision_score_threshold を Shadow TOML に書く実装は未接続。現状は variant ラベルのみ予約。"
                    ),
                    "cmd": _build_rerun_command(
                        week_label=week_label,
                        run_meta_path=run_meta,
                        portfolio_config_path=prod_toml,
                        variant_label=variant,
                    ),
                }
            )
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "status": "DRAFT",
        "blockers": [
            "portfolio TOML への decision_score_threshold Shadow 反映が未実装",
            "P3 Prod GO 前は本番 threshold>0 禁止",
        ],
        "thresholds": list(DEFAULT_THRESHOLDS),
        "week_labels": week_labels,
        "commands": commands,
    }


def main() -> None:
    args = _parse_args()
    weeks = [w.strip() for w in str(args.week_labels).split(",") if w.strip()]
    plan = plan_sweep(week_labels=weeks, prod_toml=args.prod_toml, meta_fallback=args.meta_fallback)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plan_path = args.output_dir / "p5_stage2_shadow_sweep_plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("スイープ計画を出力", path=str(plan_path), n_commands=len(plan["commands"]))
    if args.run_fnr:
        fnr_cmd = [
            "uv",
            "run",
            "python",
            "scripts/run_p5_fnr_shadow_layer_b.py",
            "--week-labels",
            ",".join(weeks),
            "--output-dir",
            str(args.output_dir / "fnr_layer_b"),
        ]
        logger.info("FNR 層 B 集計を実行", cmd=" ".join(fnr_cmd))
        result = subprocess.run(fnr_cmd, check=False, text=True)
        if result.returncode != 0:
            raise SystemExit(result.returncode)
        fnr_summary_path = args.output_dir / "fnr_layer_b" / "p5_fnr_shadow_summary.json"
        if fnr_summary_path.is_file():
            fnr_payload = json.loads(fnr_summary_path.read_text(encoding="utf-8"))
            plan["fnr_layer_b"] = {
                "summary_path": str(fnr_summary_path),
                "all_weeks_pass_under_5pct": fnr_payload.get("all_weeks_pass_under_5pct"),
                "weekly_results": fnr_payload.get("weekly_results"),
            }
            plan["status"] = "FNR_LAYER_B"
            plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.dry_run:
        print(json.dumps({"dry_run": True, "plan_path": str(plan_path)}, ensure_ascii=False))  # noqa: T201
        return
    logger.info(
        "portfolio replay は Shadow TOML 未接続のためスキップ。FNR は --run-fnr を使用",
        fnr_hint="uv run python scripts/run_p5_fnr_shadow_layer_b.py",
    )


if __name__ == "__main__":
    main()
