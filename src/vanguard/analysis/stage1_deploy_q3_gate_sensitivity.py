"""2025 Q3 赤字窓向けオッズ帯 · 月次ゲートの感度試算 (モデル不変 · 購入後カウンターファクト)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import PERFORMANCE_TEST_END, PERFORMANCE_TEST_START
from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    DEFAULT_OUTPUT_ROOT as Q3_DEFAULT_OUTPUT,
)
from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    _aggregate_purchased_slice,
    _filter_purchased_by_dates,
)

logger = structlog.get_logger()

DEFAULT_PURCHASED_CACHE = Q3_DEFAULT_OUTPUT / "focus_purchased_v3_cache.csv"
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_q3_gate_sensitivity")

FPA009_BASELINE: dict[str, float | None] = {
    "overall_recovery_rate_pct": 91.12,
    "year_2025_recovery_rate_pct": 86.02,
    "year_2026_ytd_recovery_rate_pct": 103.34,
    "q_2025_q3_recovery_rate_pct": 55.35,
}

METRIC_SLICES: tuple[tuple[str, str, str, str], ...] = (
    ("overall", "全体", PERFORMANCE_TEST_START, PERFORMANCE_TEST_END),
    ("year_2025", "2025通年", "2025-01-01", "2025-12-31"),
    ("year_2026_ytd", "2026 YTD", "2026-01-01", PERFORMANCE_TEST_END),
    ("q_2025_q3", "2025 Q3", "2025-07-01", "2025-09-30"),
)

Q3_MONTH_KEYS: tuple[tuple[str, str, str, str], ...] = (
    ("2025-07", "2025年7月", "2025-07-01", "2025-07-31"),
    ("2025-08", "2025年8月", "2025-08-01", "2025-08-31"),
    ("2025-09", "2025年9月", "2025-09-01", "2025-09-30"),
)


@dataclass(frozen=True, slots=True)
class GateScenario:
    """購入後フィルタ / stake 縮小シナリオ."""

    key: str
    label: str
    excluded_odds_bands: frozenset[str] = frozenset()
    excluded_months: frozenset[int] = frozenset()
    stake_scale_by_month: frozenset[tuple[int, float]] = frozenset()

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "excluded_odds_bands": sorted(self.excluded_odds_bands),
            "excluded_months": sorted(self.excluded_months),
            "stake_scale_by_month": {str(m): s for m, s in sorted(self.stake_scale_by_month)},
        }


DEFAULT_GATE_SCENARIOS: tuple[GateScenario, ...] = (
    GateScenario(key="baseline", label="現行 (ゲートなし)"),
    GateScenario(
        key="exclude_odds_10_20",
        label="10〜20 倍帯除外",
        excluded_odds_bands=frozenset({"10〜20"}),
    ),
    GateScenario(
        key="exclude_odds_20_plus",
        label="20 倍超除外",
        excluded_odds_bands=frozenset({"20+"}),
    ),
    GateScenario(
        key="exclude_odds_mid_high",
        label="10 倍超除外 (10〜20 + 20+)",
        excluded_odds_bands=frozenset({"10〜20", "20+"}),
    ),
    GateScenario(
        key="exclude_months_08_09",
        label="8〜9 月停止",
        excluded_months=frozenset({8, 9}),
    ),
    GateScenario(
        key="shrink_08_09_half",
        label="8〜9 月 stake 50%",
        stake_scale_by_month=frozenset({(8, 0.5), (9, 0.5)}),
    ),
    GateScenario(
        key="exclude_10_20_and_08_09",
        label="10〜20 除外 + 8〜9 月停止",
        excluded_odds_bands=frozenset({"10〜20"}),
        excluded_months=frozenset({8, 9}),
    ),
    GateScenario(
        key="exclude_10_20_shrink_08_09",
        label="10〜20 除外 + 8〜9 月 stake 50%",
        excluded_odds_bands=frozenset({"10〜20"}),
        stake_scale_by_month=frozenset({(8, 0.5), (9, 0.5)}),
    ),
)


def _month_scale_map(scenario: GateScenario) -> dict[int, float]:
    return dict(scenario.stake_scale_by_month)


def apply_gate_scenario(purchased: pd.DataFrame, scenario: GateScenario) -> pd.DataFrame:
    """シナリオに従い購入行を除外または stake を縮小する."""
    if purchased.empty:
        return purchased.iloc[0:0].copy()

    frame = purchased.copy()
    if scenario.excluded_odds_bands and "odds_band" in frame.columns:
        frame = frame.loc[~frame["odds_band"].isin(scenario.excluded_odds_bands)].copy()

    if scenario.excluded_months and "race_date" in frame.columns:
        months = pd.to_datetime(frame["race_date"], errors="coerce").dt.month
        frame = frame.loc[~months.isin(scenario.excluded_months)].copy()

    scale_map = _month_scale_map(scenario)
    if scale_map and "race_date" in frame.columns and not frame.empty:
        months = pd.to_datetime(frame["race_date"], errors="coerce").dt.month
        bet = pd.to_numeric(frame["bet_amount"], errors="coerce").fillna(0).astype(float)
        payout = pd.to_numeric(frame["payout"], errors="coerce").fillna(0).astype(float)
        scale = pd.Series(1.0, index=frame.index, dtype=float)
        for month, factor in scale_map.items():
            scale.loc[months == month] = float(factor)
        frame = frame.copy()
        frame["bet_amount"] = (bet * scale).round().astype(int)
        frame["payout"] = (payout * scale).round().astype(int)
        frame["profit"] = frame["payout"] - frame["bet_amount"]

    return frame


def summarize_scenario_slice(
    purchased: pd.DataFrame,
    *,
    slice_id: str,
    slice_label: str,
    start: str,
    end: str,
) -> dict[str, Any]:
    subset = _filter_purchased_by_dates(purchased, start=start, end=end)
    summary = _aggregate_purchased_slice(subset)
    return {
        "slice_id": slice_id,
        "slice_label": slice_label,
        "period": {"start": start, "end": end},
        **summary,
    }


def evaluate_gate_scenario(
    purchased: pd.DataFrame,
    scenario: GateScenario,
) -> dict[str, Any]:
    """1 シナリオの主要スライス指標を返す."""
    gated = apply_gate_scenario(purchased, scenario)
    slices = [
        summarize_scenario_slice(gated, slice_id=sid, slice_label=label, start=start, end=end)
        for sid, label, start, end in METRIC_SLICES
    ]
    q3_months = [
        summarize_scenario_slice(gated, slice_id=sid, slice_label=label, start=start, end=end)
        for sid, label, start, end in Q3_MONTH_KEYS
    ]
    by_id = {row["slice_id"]: row for row in slices}
    baseline_q3 = FPA009_BASELINE.get("q_2025_q3_recovery_rate_pct")
    q3_roi = (by_id.get("q_2025_q3") or {}).get("recovery_rate_pct")
    q3_delta = (
        float(q3_roi) - float(baseline_q3)
        if isinstance(q3_roi, (int, float)) and isinstance(baseline_q3, (int, float))
        else None
    )
    year_2025_roi = (by_id.get("year_2025") or {}).get("recovery_rate_pct")
    overall_roi = (by_id.get("overall") or {}).get("recovery_rate_pct")
    return {
        **scenario.to_dict(),
        "slices": slices,
        "q3_month_breakdown": q3_months,
        "q3_vs_fpa009_delta_pt": q3_delta,
        "year_2025_recovery_rate_pct": year_2025_roi,
        "overall_recovery_rate_pct": overall_roi,
        "bets_removed_vs_baseline": len(purchased) - len(gated),
    }


def _pick_recommended_scenario(results: list[dict[str, Any]]) -> dict[str, Any]:
    """2025 通年 · Q3 改善 · 全体 ROI のトレードオフから推奨を選ぶ."""
    candidates = [row for row in results if row.get("key") != "baseline"]
    if not candidates:
        return {"key": None, "reason": "候補なし"}

    def _score(row: dict[str, Any]) -> tuple[float, float, float]:
        y2025 = row.get("year_2025_recovery_rate_pct")
        q3_d = row.get("q3_vs_fpa009_delta_pt")
        overall = row.get("overall_recovery_rate_pct")
        y_val = float(y2025) if isinstance(y2025, (int, float)) else 0.0
        q_val = float(q3_d) if isinstance(q3_d, (int, float)) else -999.0
        o_val = float(overall) if isinstance(overall, (int, float)) else 0.0
        return (y_val, q_val, o_val)

    ranked = sorted(candidates, key=_score, reverse=True)
    best = ranked[0]
    y2025 = best.get("year_2025_recovery_rate_pct")
    q3_d = best.get("q3_vs_fpa009_delta_pt")
    overall = best.get("overall_recovery_rate_pct")
    gate_100 = isinstance(y2025, (int, float)) and float(y2025) >= 100.0
    reason = (
        f"2025通年 {float(y2025):.1f}% · Q3 Δ {float(q3_d):+.1f} pt · 全体 {float(overall):.1f}%"
        if isinstance(y2025, (int, float)) and isinstance(q3_d, (int, float)) and isinstance(overall, (int, float))
        else "指標不足"
    )
    next_step = (
        "MILP 前オッズ帯/月次ゲートを remediation に組込み · FPA010 監査"
        if gate_100 or (isinstance(q3_d, (int, float)) and float(q3_d) >= 15.0)
        else "ゲート単独では 100% 未達 — pre-2025 単一窓再学習 (L3) を優先"
    )
    return {
        "key": best.get("key"),
        "label": best.get("label"),
        "year_2025_recovery_rate_pct": y2025,
        "q3_vs_fpa009_delta_pt": q3_d,
        "overall_recovery_rate_pct": overall,
        "gate_100_2025": gate_100,
        "reason": reason,
        "recommended_next_step": next_step,
    }


def run_q3_gate_sensitivity(
    *,
    purchased_cache: Path = DEFAULT_PURCHASED_CACHE,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    scenarios: tuple[GateScenario, ...] = DEFAULT_GATE_SCENARIOS,
) -> dict[str, Any]:
    """ゲート感度試算を実行し JSON を保存する."""
    if not purchased_cache.is_file():
        msg = f"購入キャッシュが無い: {purchased_cache} — 先に Q3 深掘りを実行すること"
        raise FileNotFoundError(msg)

    output_root.mkdir(parents=True, exist_ok=True)
    purchased = pd.read_csv(purchased_cache)
    baseline_eval = evaluate_gate_scenario(purchased, DEFAULT_GATE_SCENARIOS[0])
    results = [evaluate_gate_scenario(purchased, scenario) for scenario in scenarios]
    recommended = _pick_recommended_scenario(results)
    baseline_slices = baseline_eval.get("slices") or []
    q3_baseline = next(
        (s for s in baseline_slices if isinstance(s, dict) and s.get("slice_id") == "q_2025_q3"),
        {},
    )

    q3_roi_baseline = q3_baseline.get("recovery_rate_pct") if isinstance(q3_baseline, dict) else None

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "purchased_cache": str(purchased_cache),
        "method": "post_purchase_counterfactual",
        "fpa009_baseline": FPA009_BASELINE,
        "baseline_validation": {
            "overall_recovery_rate_pct": baseline_eval.get("overall_recovery_rate_pct"),
            "year_2025_recovery_rate_pct": baseline_eval.get("year_2025_recovery_rate_pct"),
            "q_2025_q3_recovery_rate_pct": q3_roi_baseline,
        },
        "scenarios": results,
        "conclusions": {
            "recommended_scenario": recommended,
            "best_q3_improvement": max(
                (
                    row
                    for row in results
                    if row.get("key") != "baseline" and isinstance(row.get("q3_vs_fpa009_delta_pt"), (int, float))
                ),
                key=lambda row: float(row["q3_vs_fpa009_delta_pt"]),
                default=None,
            ),
        },
    }
    json_path = output_root / "stage1_deploy_q3_gate_sensitivity.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("q3_gate_sensitivity_complete", json_path=str(json_path))
    artifact["json_path"] = str(json_path)
    return artifact
