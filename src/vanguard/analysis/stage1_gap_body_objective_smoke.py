"""GAP-BODY-1 目的関数スモーク: 候補 TOML を順に影 WF → gap 計測."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_gap_body_period_smoke import run_gap_body_period_smoke

logger = structlog.get_logger()

APPROACH = "stage1_gap_body_objective_smoke"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_gap_body_objective_shadow_20260815")

OBJECTIVE_VARIANTS: tuple[tuple[str, Path], ...] = (
    ("obj_sqrt", Path("configs/backtest/layer1_pure_wf_gap_body_obj_sqrt_smoke_20260815.toml")),
    ("obj_lgbm_cap", Path("configs/backtest/layer1_pure_wf_gap_body_obj_lgbm_cap_smoke_20260815.toml")),
)


def run_gap_body_objective_smoke(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    variants: tuple[str, ...] | None = None,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    skip_train: bool = False,
    max_workers: int = 4,
    stop_on_go: bool = False,
) -> dict[str, Any]:
    """目的関数候補を順にスモークし、集約 JSON を書く."""
    out_root.mkdir(parents=True, exist_ok=True)
    selected = {v for v in variants} if variants is not None else {v for v, _ in OBJECTIVE_VARIANTS}
    results: dict[str, Any] = {}
    for variant_id, config_path in OBJECTIVE_VARIANTS:
        if variant_id not in selected:
            continue
        if not config_path.is_file():
            msg = f"候補 TOML が無い: {config_path}"
            raise FileNotFoundError(msg)
        variant_root = out_root / variant_id
        logger.info("gap_body_objective_variant_start", variant=variant_id, config=str(config_path))
        result = run_gap_body_period_smoke(
            out_root=variant_root,
            config_path=config_path,
            week_labels=week_labels,
            skip_train=skip_train,
            max_workers=max_workers,
        )
        # approach を上書きして識別しやすくする
        result = dict(result)
        result["approach"] = APPROACH
        result["objective_variant"] = variant_id
        (variant_root / "gap_result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
        verdict_raw = result.get("verdict")
        verdict: dict[str, Any] = dict(verdict_raw) if isinstance(verdict_raw, dict) else {}
        results[variant_id] = {
            "config_path": str(config_path),
            "out_root": str(variant_root),
            "verdict": verdict,
        }
        decision = str(verdict.get("decision") or "")
        logger.info(
            "gap_body_objective_variant_complete",
            variant=variant_id,
            decision=decision,
            gap_p50=verdict.get("gap_p50"),
            pass10=verdict.get("pass_rate_at_0_10"),
        )
        if stop_on_go and decision in {"go", "conditional_go"}:
            break

    any_go = any(
        str((r.get("verdict") or {}).get("decision") or "") in {"go", "conditional_go"} for r in results.values()
    )
    summary = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "GAP-BODY-1",
        "work_package": "GB-2",
        "variants": results,
        "any_go_or_conditional": any_go,
        "production_toml_auto_apply": False,
        "promote_models_to_canonical": False,
    }
    (out_root / "objective_smoke_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("gap_body_objective_smoke_complete", any_go=any_go, n_variants=len(results))
    return summary
