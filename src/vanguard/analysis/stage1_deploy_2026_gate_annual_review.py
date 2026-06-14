"""FPA010 起因の 2026 劣化切り分け — 月次ゲート年次見直し (カウンターファクト + MILP 購入比較)."""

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
    collect_focus_purchased_v3,
)
from vanguard.analysis.stage1_deploy_q3_gate_sensitivity import (
    FPA009_BASELINE,
    GateScenario,
    apply_gate_scenario,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_FPA010_REMEDIATION_CONFIG

logger = structlog.get_logger()

DEFAULT_BASELINE_CACHE = Q3_DEFAULT_OUTPUT / "focus_purchased_v3_cache.csv"
DEFAULT_FPA010_CACHE = (
    Path("artifacts/monitoring/stage1_deploy_2026_gate_annual_review") / "focus_purchased_fpa010_cache.csv"
)
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_2026_gate_annual_review")

FPA010_MILP_BASELINE: dict[str, float | None] = {
    "overall_recovery_rate_pct": 91.97,
    "year_2025_recovery_rate_pct": 102.96,
    "year_2026_ytd_recovery_rate_pct": 71.37,
    "q_2025_q3_recovery_rate_pct": 133.43,
}

HALT_ROI_THRESHOLD_PCT = 80.0

METRIC_SLICES: tuple[tuple[str, str, str, str], ...] = (
    ("overall", "全体", PERFORMANCE_TEST_START, PERFORMANCE_TEST_END),
    ("year_2025", "2025通年", "2025-01-01", "2025-12-31"),
    ("year_2026_ytd", "2026 YTD", "2026-01-01", PERFORMANCE_TEST_END),
    ("q_2025_q3", "2025 Q3", "2025-07-01", "2025-09-30"),
)


@dataclass(frozen=True, slots=True)
class YearAwareGateScenario:
    """年次限定を含む購入後ゲートシナリオ."""

    key: str
    label: str
    excluded_odds_bands: frozenset[str] = frozenset()
    excluded_months: frozenset[int] = frozenset()
    apply_only_years: frozenset[int] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "excluded_odds_bands": sorted(self.excluded_odds_bands),
            "excluded_months": sorted(self.excluded_months),
            "apply_only_years": sorted(self.apply_only_years) if self.apply_only_years is not None else None,
        }


DEFAULT_ANNUAL_REVIEW_SCENARIOS: tuple[YearAwareGateScenario, ...] = (
    YearAwareGateScenario(key="baseline", label="現行 (ゲートなし)"),
    YearAwareGateScenario(
        key="fpa010_global",
        label="FPA010 ゲート (全年)",
        excluded_odds_bands=frozenset({"10〜20"}),
        excluded_months=frozenset({8, 9}),
    ),
    YearAwareGateScenario(
        key="fpa010_2025_only",
        label="FPA010 ゲート (2025 のみ)",
        excluded_odds_bands=frozenset({"10〜20"}),
        excluded_months=frozenset({8, 9}),
        apply_only_years=frozenset({2025}),
    ),
    YearAwareGateScenario(
        key="odds_10_20_global",
        label="10〜20 倍除外のみ (全年)",
        excluded_odds_bands=frozenset({"10〜20"}),
    ),
    YearAwareGateScenario(
        key="halt_08_09_global",
        label="8〜9 月停止のみ (全年)",
        excluded_months=frozenset({8, 9}),
    ),
)


def _month_key_from_date(series: pd.Series) -> pd.Series:
    dates = pd.to_datetime(series, errors="coerce")
    return dates.dt.strftime("%Y-%m")


def summarize_monthly_yoy(purchased: pd.DataFrame) -> list[dict[str, Any]]:
    """暦月ごとに 2025 / 2026 の回収率を並べる."""
    if purchased.empty or "race_date" not in purchased.columns:
        return []

    frame = purchased.copy()
    frame["_month_key"] = _month_key_from_date(frame["race_date"])
    frame["_cal_month"] = pd.to_datetime(frame["race_date"], errors="coerce").dt.month
    rows: list[dict[str, Any]] = []
    for cal_month in range(1, 13):
        month_key_2025 = f"2025-{cal_month:02d}"
        month_key_2026 = f"2026-{cal_month:02d}"
        slice_2025 = frame.loc[frame["_month_key"] == month_key_2025]
        slice_2026 = frame.loc[frame["_month_key"] == month_key_2026]
        summary_2025 = _aggregate_purchased_slice(slice_2025)
        summary_2026 = _aggregate_purchased_slice(slice_2026)
        roi_2025 = summary_2025.get("recovery_rate_pct")
        roi_2026 = summary_2026.get("recovery_rate_pct")
        delta = (
            float(roi_2026) - float(roi_2025)
            if isinstance(roi_2025, (int, float)) and isinstance(roi_2026, (int, float))
            else None
        )
        rows.append(
            {
                "calendar_month": cal_month,
                "month_label": f"{cal_month}月",
                "2025": {"month_key": month_key_2025, **summary_2025},
                "2026": {"month_key": month_key_2026, **summary_2026},
                "yoy_delta_pt": delta,
            }
        )
    return rows


def identify_halt_candidates(
    monthly_yoy: list[dict[str, Any]],
    *,
    threshold_pct: float = HALT_ROI_THRESHOLD_PCT,
) -> dict[str, Any]:
    """年ごとに閾値未満の月を停止候補として列挙する."""
    by_year: dict[str, list[dict[str, Any]]] = {"2025": [], "2026": []}
    for row in monthly_yoy:
        cal_month = int(row["calendar_month"])
        for year_key in ("2025", "2026"):
            year_block = row.get(year_key)
            if not isinstance(year_block, dict):
                continue
            roi = year_block.get("recovery_rate_pct")
            n_bets = int(year_block.get("n_bets") or 0)
            if n_bets <= 0 or not isinstance(roi, (int, float)):
                continue
            if float(roi) < threshold_pct:
                by_year[year_key].append(
                    {
                        "calendar_month": cal_month,
                        "month_label": row.get("month_label"),
                        "recovery_rate_pct": float(roi),
                        "n_bets": n_bets,
                        "total_profit_jpy": year_block.get("total_profit_jpy"),
                    }
                )
    overlap = sorted(
        {item["calendar_month"] for item in by_year["2025"]} & {item["calendar_month"] for item in by_year["2026"]}
    )
    fpa010_months = {8, 9}
    overlap_with_fpa010 = sorted(set(overlap) & fpa010_months)
    return {
        "threshold_pct": threshold_pct,
        "candidates_2025": by_year["2025"],
        "candidates_2026": by_year["2026"],
        "overlap_months": overlap,
        "fpa010_halt_months": sorted(fpa010_months),
        "fpa010_overlap_with_2026_weak": overlap_with_fpa010,
        "static_08_09_valid_for_2026": len(overlap_with_fpa010) == 0,
    }


def apply_year_aware_gate(purchased: pd.DataFrame, scenario: YearAwareGateScenario) -> pd.DataFrame:
    """年次限定付きゲートを購入行に適用する."""
    if scenario.apply_only_years is None:
        inner = GateScenario(
            key=scenario.key,
            label=scenario.label,
            excluded_odds_bands=scenario.excluded_odds_bands,
            excluded_months=scenario.excluded_months,
        )
        return apply_gate_scenario(purchased, inner)

    if purchased.empty or "race_date" not in purchased.columns:
        return purchased.iloc[0:0].copy()

    years = pd.to_datetime(purchased["race_date"], errors="coerce").dt.year
    gated_mask = years.isin(scenario.apply_only_years)
    gated_rows = apply_gate_scenario(
        purchased.loc[gated_mask].copy(),
        GateScenario(
            key=scenario.key,
            label=scenario.label,
            excluded_odds_bands=scenario.excluded_odds_bands,
            excluded_months=scenario.excluded_months,
        ),
    )
    untouched = purchased.loc[~gated_mask].copy()
    return pd.concat([gated_rows, untouched], ignore_index=True)


def evaluate_year_aware_scenario(
    purchased: pd.DataFrame,
    scenario: YearAwareGateScenario,
) -> dict[str, Any]:
    """年次限定シナリオの主要指標を返す."""
    gated = apply_year_aware_gate(purchased, scenario)
    slices = [
        {
            "slice_id": sid,
            "slice_label": label,
            "period": {"start": start, "end": end},
            **_aggregate_purchased_slice(_filter_purchased_by_dates(gated, start=start, end=end)),
        }
        for sid, label, start, end in METRIC_SLICES
    ]
    by_id = {row["slice_id"]: row for row in slices}
    return {
        **scenario.to_dict(),
        "slices": slices,
        "overall_recovery_rate_pct": (by_id.get("overall") or {}).get("recovery_rate_pct"),
        "year_2025_recovery_rate_pct": (by_id.get("year_2025") or {}).get("recovery_rate_pct"),
        "year_2026_ytd_recovery_rate_pct": (by_id.get("year_2026_ytd") or {}).get("recovery_rate_pct"),
        "q_2025_q3_recovery_rate_pct": (by_id.get("q_2025_q3") or {}).get("recovery_rate_pct"),
        "bets_removed_vs_baseline": len(purchased) - len(gated),
    }


def compare_milp_monthly_purchased(
    baseline_purchased: pd.DataFrame,
    milp_purchased: pd.DataFrame,
) -> list[dict[str, Any]]:
    """FPA009 vs FPA010 MILP 購入の月次比較."""
    baseline_monthly = {row["calendar_month"]: row for row in summarize_monthly_yoy(baseline_purchased)}
    milp_monthly = {row["calendar_month"]: row for row in summarize_monthly_yoy(milp_purchased)}
    rows: list[dict[str, Any]] = []
    for cal_month in range(1, 13):
        base_row = baseline_monthly.get(cal_month, {})
        milp_row = milp_monthly.get(cal_month, {})
        base_2026 = base_row.get("2026") if isinstance(base_row, dict) else {}
        milp_2026 = milp_row.get("2026") if isinstance(milp_row, dict) else {}
        base_2025 = base_row.get("2025") if isinstance(base_row, dict) else {}
        milp_2025 = milp_row.get("2025") if isinstance(milp_row, dict) else {}
        b26 = base_2026.get("recovery_rate_pct") if isinstance(base_2026, dict) else None
        m26 = milp_2026.get("recovery_rate_pct") if isinstance(milp_2026, dict) else None
        delta_2026 = (
            float(m26) - float(b26) if isinstance(b26, (int, float)) and isinstance(m26, (int, float)) else None
        )
        rows.append(
            {
                "calendar_month": cal_month,
                "month_label": f"{cal_month}月",
                "baseline_2025": base_2025,
                "milp_2025": milp_2025,
                "baseline_2026": base_2026,
                "milp_2026": milp_2026,
                "milp_vs_baseline_2026_delta_pt": delta_2026,
            }
        )
    return rows


def _slice_roi(purchased: pd.DataFrame, start: str, end: str) -> float | None:
    subset = _filter_purchased_by_dates(purchased, start=start, end=end)
    roi = _aggregate_purchased_slice(subset).get("recovery_rate_pct")
    return float(roi) if isinstance(roi, (int, float)) else None


def build_2026_decomposition(
    *,
    baseline_purchased: pd.DataFrame,
    milp_purchased: pd.DataFrame | None,
    counterfactual_global: dict[str, Any],
    counterfactual_2025_only: dict[str, Any],
) -> dict[str, Any]:
    """2026 YTD 劣化を baseline / カウンターファクト / MILP に分解する."""
    baseline_2026 = _slice_roi(baseline_purchased, "2026-01-01", PERFORMANCE_TEST_END)
    cf_global_2026 = counterfactual_global.get("year_2026_ytd_recovery_rate_pct")
    cf_2025_only_2026 = counterfactual_2025_only.get("year_2026_ytd_recovery_rate_pct")
    milp_2026 = (
        _slice_roi(milp_purchased, "2026-01-01", PERFORMANCE_TEST_END)
        if milp_purchased is not None and not milp_purchased.empty
        else FPA010_MILP_BASELINE.get("year_2026_ytd_recovery_rate_pct")
    )
    cf_global_f = float(cf_global_2026) if isinstance(cf_global_2026, (int, float)) else None
    milp_f = float(milp_2026) if isinstance(milp_2026, (int, float)) else None
    milp_selection_delta = milp_f - cf_global_f if milp_f is not None and cf_global_f is not None else None
    return {
        "baseline_fpa009_2026_ytd_pct": baseline_2026,
        "counterfactual_fpa010_global_2026_ytd_pct": cf_global_2026,
        "counterfactual_fpa010_2025_only_2026_ytd_pct": cf_2025_only_2026,
        "milp_fpa010_2026_ytd_pct": milp_2026,
        "gate_filter_effect_on_fixed_portfolio_pt": (
            cf_global_f - float(baseline_2026)
            if cf_global_f is not None and isinstance(baseline_2026, (int, float))
            else None
        ),
        "milp_reselection_effect_pt": milp_selection_delta,
        "primary_2026_degradation_driver": (
            "milp_reselection"
            if isinstance(milp_selection_delta, (int, float)) and milp_selection_delta < -5.0
            else "gate_filter_or_mixed"
        ),
        "fpa010_audit_reference": FPA010_MILP_BASELINE,
        "fpa009_audit_reference": FPA009_BASELINE,
    }


def _build_annual_review_conclusions(
    *,
    monthly_yoy: list[dict[str, Any]],
    halt_candidates: dict[str, Any],
    decomposition: dict[str, Any],
    scenario_results: list[dict[str, Any]],
    milp_monthly: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """年次見直しの採否判断をまとめる."""
    by_key = {row["key"]: row for row in scenario_results if isinstance(row.get("key"), str)}
    global_row = by_key.get("fpa010_global") or {}
    y2025_only = by_key.get("fpa010_2025_only") or {}

    worst_2026_months = sorted(
        (
            row
            for row in monthly_yoy
            if isinstance((row.get("2026") or {}).get("recovery_rate_pct"), (int, float))
            and int((row.get("2026") or {}).get("n_bets") or 0) > 0
        ),
        key=lambda row: float((row.get("2026") or {})["recovery_rate_pct"]),
    )[:3]

    milp_2026_drops: list[str] = []
    if milp_monthly:
        for row in milp_monthly:
            delta = row.get("milp_vs_baseline_2026_delta_pt")
            base_2026 = row.get("baseline_2026") or {}
            milp_2026 = row.get("milp_2026") or {}
            if (
                isinstance(delta, (int, float))
                and float(delta) <= -20.0
                and int((base_2026.get("n_bets") if isinstance(base_2026, dict) else 0) or 0) > 0
            ):
                milp_2026_drops.append(
                    f"{row.get('month_label')} MILP Δ {float(delta):+.1f} pt "
                    f"(baseline {base_2026.get('recovery_rate_pct')}% → MILP {milp_2026.get('recovery_rate_pct')}%)"
                )

    static_valid = bool(halt_candidates.get("static_08_09_valid_for_2026"))
    milp_driver = decomposition.get("primary_2026_degradation_driver") == "milp_reselection"
    reselection_pt = decomposition.get("milp_reselection_effect_pt")

    recommendations: list[str] = []
    if milp_driver:
        recommendations.append(
            "8〜9 月停止 + 10〜20 倍除外を MILP 前に固定組込みしない。2026 劣化の主因は MILP 再選別である。"
        )
    if static_valid:
        recommendations.append(
            "静止的 8〜9 月停止は 2026 弱点月と重ならないが、"
            "2025 向けルールを全年に適用すると MILP が別年の買い方まで変える。"
        )
    recommendations.append("月次停止は年次見直し (rolling 12 か月) と購入後カウンターファクト検証をセットで行う。")
    recommendations.append("本番反映は引き続き不可 — L3 単一窓再学習 (~5 h) を優先。")

    return {
        "verdict": "continue_review",
        "primary_driver": "milp_reselection" if milp_driver else decomposition.get("primary_2026_degradation_driver"),
        "milp_reselection_effect_pt": reselection_pt,
        "static_08_09_halt_valid_for_2026_data": static_valid,
        "counterfactual_2026_ytd_global_pct": global_row.get("year_2026_ytd_recovery_rate_pct"),
        "counterfactual_2026_ytd_2025_only_gates_pct": y2025_only.get("year_2026_ytd_recovery_rate_pct"),
        "worst_2026_baseline_months": [
            {
                "month_label": row.get("month_label"),
                "recovery_rate_pct": (row.get("2026") or {}).get("recovery_rate_pct"),
                "n_bets": (row.get("2026") or {}).get("n_bets"),
            }
            for row in worst_2026_months
        ],
        "largest_milp_2026_drops": milp_2026_drops[:5],
        "recommended_actions": recommendations,
    }


def collect_focus_purchased_fpa010(
    *,
    remediation_config_path: Path = DEFAULT_FPA010_REMEDIATION_CONFIG,
    output_cache: Path = DEFAULT_FPA010_CACHE,
) -> pd.DataFrame:
    """FPA010 設定 (ticket_gates 込み) で集中購入を再収集する."""
    purchased, _ = collect_focus_purchased_v3(remediation_config_path=remediation_config_path)
    output_cache.parent.mkdir(parents=True, exist_ok=True)
    purchased.to_csv(output_cache, index=False)
    logger.info("fpa010_purchased_cache_written", path=str(output_cache), n_rows=len(purchased))
    return purchased


def run_2026_gate_annual_review(
    *,
    baseline_cache: Path = DEFAULT_BASELINE_CACHE,
    fpa010_cache: Path = DEFAULT_FPA010_CACHE,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    scenarios: tuple[YearAwareGateScenario, ...] = DEFAULT_ANNUAL_REVIEW_SCENARIOS,
    skip_milp_replay: bool = False,
    remediation_config_path: Path = DEFAULT_FPA010_REMEDIATION_CONFIG,
) -> dict[str, Any]:
    """2026 劣化 · 月次ゲート年次見直しを実行する."""
    if not baseline_cache.is_file():
        msg = f"baseline 購入キャッシュが無い: {baseline_cache}"
        raise FileNotFoundError(msg)

    output_root.mkdir(parents=True, exist_ok=True)
    baseline_purchased = pd.read_csv(baseline_cache)

    milp_purchased: pd.DataFrame | None = None
    if fpa010_cache.is_file() and skip_milp_replay:
        milp_purchased = pd.read_csv(fpa010_cache)
    else:
        milp_purchased = collect_focus_purchased_fpa010(
            remediation_config_path=remediation_config_path,
            output_cache=fpa010_cache,
        )

    monthly_yoy = summarize_monthly_yoy(baseline_purchased)
    halt_candidates = identify_halt_candidates(monthly_yoy)
    scenario_results = [evaluate_year_aware_scenario(baseline_purchased, sc) for sc in scenarios]
    by_key = {row["key"]: row for row in scenario_results}
    decomposition = build_2026_decomposition(
        baseline_purchased=baseline_purchased,
        milp_purchased=milp_purchased,
        counterfactual_global=by_key.get("fpa010_global") or {},
        counterfactual_2025_only=by_key.get("fpa010_2025_only") or {},
    )
    milp_monthly = (
        compare_milp_monthly_purchased(baseline_purchased, milp_purchased) if milp_purchased is not None else None
    )
    conclusions = _build_annual_review_conclusions(
        monthly_yoy=monthly_yoy,
        halt_candidates=halt_candidates,
        decomposition=decomposition,
        scenario_results=scenario_results,
        milp_monthly=milp_monthly,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "baseline_cache": str(baseline_cache),
        "fpa010_cache": str(fpa010_cache),
        "method": "counterfactual_plus_milp_purchased_comparison",
        "monthly_yoy_baseline": monthly_yoy,
        "halt_candidates": halt_candidates,
        "counterfactual_scenarios": scenario_results,
        "decomposition_2026_ytd": decomposition,
        "milp_monthly_comparison": milp_monthly,
        "conclusions": conclusions,
    }
    json_path = output_root / "stage1_deploy_2026_gate_annual_review.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("gate_annual_review_complete", json_path=str(json_path))
    artifact["json_path"] = str(json_path)
    return artifact
