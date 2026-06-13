"""新馬戦明示除外の Shadow BT (除外前後比較)."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import load_calibrators
from vanguard.analysis.maiden_race import (
    clear_maiden_flag_cache,
    is_race_id_maiden_cached,
    prefetch_maiden_flags_for_race_ids,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions
from vanguard.analysis.phase_t_t6_q_asset_reconnect import materialize_t6_eval_oof_paths
from vanguard.analysis.portfolio_simulator import SimulationMetrics, load_params_from_toml, simulate_window

logger = structlog.get_logger()

APPROACH = "maiden_skip_shadow_bt"
APPROACH_VERSION = "maiden_skip_v1"
DEFAULT_JSON = Path("artifacts/monitoring/maiden_skip_shadow_bt_20260613.json")
DEFAULT_MD = Path("docs/analysis/evidence/maiden_skip_shadow_bt_20260613.md")


class MaidenSkipShadowArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    bt_status: str
    policy: str
    oof_windows: dict[str, str]
    baseline: dict[str, object]
    variant: dict[str, object]
    delta: dict[str, object]
    notes: list[str]


def _as_dict(value: object) -> dict[str, object]:
    return cast(dict[str, object], value) if isinstance(value, dict) else {}


def _metrics_payload(metrics: SimulationMetrics) -> dict[str, object]:
    return asdict(metrics)


def _count_maiden_decisions(race_decision: pd.DataFrame) -> dict[str, int]:
    if race_decision.empty or "is_maiden" not in race_decision.columns:
        return {"maiden_races": 0, "maiden_no_bet_race_type_skip": 0, "maiden_bet": 0}
    maiden_df = race_decision.loc[race_decision["is_maiden"].fillna(False)]
    skip_count = int(
        maiden_df["no_bet_reason"].astype(str).str.contains("race_type_skip", na=False).sum()
        if "no_bet_reason" in maiden_df.columns
        else 0
    )
    bet_count = int((maiden_df["decision"] == "BET").sum()) if "decision" in maiden_df.columns else 0
    return {
        "maiden_races": len(maiden_df),
        "maiden_no_bet_race_type_skip": skip_count,
        "maiden_bet": bet_count,
    }


def _run_window(
    *,
    window_key: str,
    pred_path: Path,
    params,
    calibrators,
) -> dict[str, object]:
    clear_maiden_flag_cache()
    pred_df = _load_oof_predictions(pred_path)
    race_ids = [str(x) for x in pred_df["race_id"].unique()]
    prefetch_maiden_flags_for_race_ids(race_ids)
    result = simulate_window(window_key, pred_df, params, calibrators=calibrators)
    race_decision = result.race_decision.copy()
    if not race_decision.empty:
        race_decision["is_maiden"] = [is_race_id_maiden_cached(str(rid)) for rid in race_decision["race_id"]]
    maiden_stats = _count_maiden_decisions(race_decision)
    tickets = result.tickets
    hit_rate: float | None = None
    if not tickets.empty and "is_hit" in tickets.columns:
        hit_rate = float(tickets["is_hit"].mean())
    roi = float(result.metrics.total_return / result.metrics.total_bet) if result.metrics.total_bet > 0 else 0.0
    return {
        "window_key": window_key,
        "metrics": _metrics_payload(result.metrics),
        "roi": roi,
        "hit_rate": hit_rate,
        "maiden_stats": maiden_stats,
    }


def _aggregate_windows(per_window: list[dict[str, object]]) -> dict[str, object]:
    total_bet = sum(as_int(_as_dict(w.get("metrics")).get("total_bet"), 0) for w in per_window)
    total_return = sum(as_int(_as_dict(w.get("metrics")).get("total_return"), 0) for w in per_window)
    n_bets = sum(as_int(_as_dict(w.get("metrics")).get("n_bets"), 0) for w in per_window)
    maiden_races = sum(as_int(_as_dict(w.get("maiden_stats")).get("maiden_races"), 0) for w in per_window)
    maiden_skip = sum(
        as_int(_as_dict(w.get("maiden_stats")).get("maiden_no_bet_race_type_skip"), 0) for w in per_window
    )
    maiden_bet = sum(as_int(_as_dict(w.get("maiden_stats")).get("maiden_bet"), 0) for w in per_window)
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    return {
        "n_bets": n_bets,
        "total_bet": total_bet,
        "total_return": total_return,
        "roi": roi,
        "maiden_races": maiden_races,
        "maiden_no_bet_race_type_skip": maiden_skip,
        "maiden_bet": maiden_bet,
        "per_window": per_window,
    }


def run_maiden_skip_shadow_bt(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> MaidenSkipShadowArtifact:
    """新馬除外 OFF (baseline) vs ON (variant) を eval 窓で比較する."""
    window_paths = materialize_t6_eval_oof_paths()
    calibrators = load_calibrators(Path("models"))
    if calibrators is None:
        calibrators = load_calibrators(Path("artifacts/models"))

    prod_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    baseline_params = prod_params.model_copy(update={"skip_maiden_races_enabled": False})
    variant_params = prod_params.model_copy(update={"skip_maiden_races_enabled": True})

    baseline_windows: list[dict[str, object]] = []
    variant_windows: list[dict[str, object]] = []
    for window_key, pred_path in window_paths.items():
        logger.info("maiden_skip_shadow_window", window=window_key, path=str(pred_path))
        baseline_windows.append(
            _run_window(window_key=window_key, pred_path=pred_path, params=baseline_params, calibrators=calibrators)
        )
        variant_windows.append(
            _run_window(window_key=window_key, pred_path=pred_path, params=variant_params, calibrators=calibrators)
        )

    baseline = _aggregate_windows(baseline_windows)
    variant = _aggregate_windows(variant_windows)
    baseline_n_bets = as_int(baseline.get("n_bets"), 0)
    variant_n_bets = as_int(variant.get("n_bets"), 0)
    baseline_roi = as_float(baseline.get("roi"))
    variant_roi = as_float(variant.get("roi"))
    baseline_maiden_bet = as_int(baseline.get("maiden_bet"), 0)
    variant_maiden_bet = as_int(variant.get("maiden_bet"), 0)
    baseline_maiden_skip = as_int(baseline.get("maiden_no_bet_race_type_skip"), 0)
    variant_maiden_skip = as_int(variant.get("maiden_no_bet_race_type_skip"), 0)
    delta: dict[str, object] = {
        "n_bets": variant_n_bets - baseline_n_bets,
        "maiden_bet_removed": baseline_maiden_bet - variant_maiden_bet,
        "maiden_race_type_skip_added": variant_maiden_skip - baseline_maiden_skip,
    }
    if baseline_roi is not None and variant_roi is not None:
        delta["roi_pp"] = (variant_roi - baseline_roi) * 100.0

    artifact = MaidenSkipShadowArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        bt_status="COMPLETE",
        policy="skip_maiden_races_enabled=true → RACE_TYPE_SKIP (eligibility_cd=701)",
        oof_windows={k: str(v) for k, v in window_paths.items()},
        baseline=baseline,
        variant=variant,
        delta=delta,
        notes=[
            "baseline = 本番 TOML 相当だが skip_maiden_races_enabled=false (従来挙動).",
            "variant = skip_maiden_races_enabled=true (新馬戦明示除外).",
            "新馬判定は DB eligibility_codes / race_name から prefetch.",
            "採用判断は Gate 合議前の参考 BT.",
        ],
    )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(_render_md(artifact), encoding="utf-8")
    logger.info("maiden_skip_shadow_bt_complete", json_path=str(json_path), delta=delta)
    return artifact


def _render_md(artifact: MaidenSkipShadowArtifact) -> str:
    baseline = _as_dict(artifact.get("baseline"))
    variant = _as_dict(artifact.get("variant"))
    delta = _as_dict(artifact.get("delta"))
    roi_pp = delta.get("roi_pp")
    roi_pp_line = f"- ROI Δ (pp): {float(roi_pp):+.2f}" if isinstance(roi_pp, (int, float)) else "- ROI Δ: —"
    baseline_roi = as_float(baseline.get("roi")) or 0.0
    variant_roi = as_float(variant.get("roi")) or 0.0
    return "\n".join(
        [
            "# 新馬戦明示除外 Shadow BT",
            "",
            f"- generated_at: {artifact.get('generated_at')}",
            f"- policy: {artifact.get('policy')}",
            "",
            "## 比較 (combined eval 窓)",
            "",
            "| 区分 | n_bets | ROI | 新馬レース数 | 新馬 BET | race_type_skip(新馬) |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
            f"| baseline (除外 OFF) | {baseline.get('n_bets')} | {baseline_roi:.4f} | "
            f"{baseline.get('maiden_races')} | {baseline.get('maiden_bet')} | "
            f"{baseline.get('maiden_no_bet_race_type_skip')} |",
            f"| variant (除外 ON) | {variant.get('n_bets')} | {variant_roi:.4f} | "
            f"{variant.get('maiden_races')} | {variant.get('maiden_bet')} | "
            f"{variant.get('maiden_no_bet_race_type_skip')} |",
            "",
            "## 差分",
            "",
            f"- n_bets Δ: {delta.get('n_bets')}",
            roi_pp_line,
            f"- 新馬 BET 削減: {delta.get('maiden_bet_removed')}",
            f"- 新馬 race_type_skip 増: {delta.get('maiden_race_type_skip_added')}",
            "",
        ]
    )


def main() -> None:
    run_maiden_skip_shadow_bt()


if __name__ == "__main__":
    main()
