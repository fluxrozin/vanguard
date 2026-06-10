"""Phase T U4 — 標準失敗解剖の追加分解 (期待的中 vs 実的中 · 開催条件)."""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_entries
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import (
    aggregate_roi_table,
    build_popularity_lookup,
    enrich_tickets,
)
from vanguard.analysis.phase_t_u4_standard_failure_dissection import (
    DESIGN_END,
    DESIGN_START,
    EVAL_WINDOW_KEY,
    STANDARD_SLOT,
    load_design_material_oof,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _parse_race_dates, _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import _collect_slot_frames

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_standard_failure_followup"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_standard_failure_followup_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_standard_failure_followup_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_standard_failure_followup_20260610.md")

FOCUS_MONTHS: tuple[str, ...] = ("2025-10", "2026-01", "2026-02")
LOCAL_VENUE_CODES: frozenset[str] = frozenset({"01", "02", "03", "04", "10"})
TRACK_CONDITION_LABELS: dict[str, str] = {
    "1": "良",
    "2": "稍重",
    "3": "重",
    "4": "不良",
}


class FollowupArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    design_window: dict[str, str]
    focus_months: list[str]
    monthly_expected_vs_actual: list[dict[str, object]]
    focus_month_verdict: dict[str, object]
    condition_slices: dict[str, object]
    circuit_breaker_implication: list[str]
    notes: list[str]


def _collect_standard_purchased(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    normalize_budget_jpy: int = 3000,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    oof_df, coverage = load_design_material_oof(oof_path=oof_path)
    tmp_root = Path(f"artifacts/baseline_phase_t/{EVAL_WINDOW_KEY}")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/{EVAL_WINDOW_KEY}"),
        export_missing=True,
    )
    run_cfg = LongtermRunConfig(
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        max_races_per_window=0,
    )
    base_params = load_params_from_toml(params_toml)
    purchased, _skipped, _, _ = _collect_slot_frames(
        STANDARD_SLOT,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        cfg=run_cfg,
    )
    return purchased, oof_df, coverage


def _build_race_meta_extended(race_ids: list[str]) -> pd.DataFrame:
    entries = load_race_entries(start_date=DESIGN_START, end_date=DESIGN_END)
    if entries.empty:
        return pd.DataFrame()
    work = entries.loc[entries["race_id"].astype(str).isin(race_ids)].copy()
    if work.empty:
        return pd.DataFrame()
    race_level = (
        work.groupby("race_id", observed=True)
        .agg(
            race_date=("race_date", "first"),
            starter_count=("starter_count", "first"),
            grade_cd=("grade_cd", "first"),
            track_condition_cd=("track_condition_cd", "first"),
            course_cd=("course_cd", "first"),
            distance=("distance", "first"),
            track_cd=("track_cd", "first"),
            race_name=("race_name", "first"),
        )
        .reset_index()
    )
    race_level["race_id"] = race_level["race_id"].astype(str)
    dates = _parse_race_dates(race_level["race_date"])
    race_level["month"] = dates.dt.to_period("M").astype(str)
    race_level["venue_code"] = race_level["race_id"].str.slice(8, 10)
    race_level["is_local_venue"] = race_level["venue_code"].isin(LOCAL_VENUE_CODES)
    race_level["is_winter_season"] = dates.dt.month.isin([10, 11, 12, 1, 2])
    race_level["track_condition_label"] = race_level["track_condition_cd"].map(
        lambda x: TRACK_CONDITION_LABELS.get(str(x), str(x))
    )
    race_level["starter_count_band"] = pd.cut(
        pd.to_numeric(race_level["starter_count"], errors="coerce"),
        bins=[0, 12, 16, 20, np.inf],
        labels=["le_12", "13_16", "17_20", "gt_20"],
        include_lowest=True,
    ).astype(str)
    return race_level


def _ticket_probability_column(tickets: pd.DataFrame) -> pd.Series:
    if "predicted_probability" in tickets.columns:
        return pd.to_numeric(tickets["predicted_probability"], errors="coerce")
    if "confidence" in tickets.columns:
        return pd.to_numeric(tickets["confidence"], errors="coerce")
    return pd.Series(np.nan, index=tickets.index)


def build_monthly_expected_vs_actual(tickets: pd.DataFrame) -> list[dict[str, object]]:
    """月次の期待的中 vs 実的中と z スコアを構築する."""
    if tickets.empty or "race_date" not in tickets.columns:
        return []
    work = tickets.copy()
    work["race_date"] = _parse_race_dates(work["race_date"])
    work = work.dropna(subset=["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    work["p"] = _ticket_probability_column(work).clip(0.0, 1.0)
    work["is_hit"] = pd.to_numeric(work["is_hit"], errors="coerce").fillna(0.0)

    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        probs = grp["p"].to_numpy(dtype=float)
        hits = grp["is_hit"].to_numpy(dtype=float)
        expected_hits = float(np.sum(probs))
        actual_hits = float(np.sum(hits))
        hit_gap = actual_hits - expected_hits
        variance_sum = float(np.sum(probs * (1.0 - probs)))
        z_score: float | None = None
        if variance_sum > 1e-12:
            z_score = hit_gap / math.sqrt(variance_sum)
        rows.append(
            {
                "month": str(month),
                "n_bets": len(grp),
                "expected_hits": expected_hits,
                "actual_hits": int(actual_hits),
                "hit_gap": hit_gap,
                "variance_sum": variance_sum,
                "z_score": z_score,
                "is_focus_month": str(month) in FOCUS_MONTHS,
                "calibration_alert": z_score is not None and z_score < -2.0,
                "calibration_alert_strong": z_score is not None and z_score < -3.0,
            }
        )
    return sorted(rows, key=lambda r: str(r["month"]))


def _enrich_purchased_for_conditions(
    purchased: pd.DataFrame,
    *,
    oof_df: pd.DataFrame,
) -> pd.DataFrame:
    pop_lookup = build_popularity_lookup(oof_df)
    race_ids = sorted(purchased["race_id"].astype(str).unique().tolist())
    try:
        course_meta = load_race_entries(start_date=DESIGN_START, end_date=DESIGN_END)
        course_meta = course_meta.loc[course_meta["race_id"].astype(str).isin(race_ids)]
        race_meta = (
            course_meta.groupby("race_id", observed=True)
            .agg(course_cd=("course_cd", "first"), distance=("distance", "first"))
            .reset_index()
        )
    except Exception as exc:
        logger.warning("course_meta_load_failed", error=str(exc))
        race_meta = pd.DataFrame(columns=["race_id", "course_cd", "distance"])

    enriched = enrich_tickets(purchased, race_meta=race_meta, pop_lookup=pop_lookup)
    extended = _build_race_meta_extended(race_ids)
    if not extended.empty:
        enriched = enriched.merge(extended, on="race_id", how="left", suffixes=("", "_race"))
    enriched["race_date"] = _parse_race_dates(enriched["race_date"])
    enriched["month"] = enriched["race_date"].dt.to_period("M").astype(str)
    enriched["is_bad_month"] = enriched["month"].isin(FOCUS_MONTHS)
    enriched["is_top_popularity"] = pd.to_numeric(enriched.get("popularity_1"), errors="coerce") <= 3
    return enriched


def build_condition_slice_analysis(enriched: pd.DataFrame) -> dict[str, object]:
    """悪化月 vs その他月の開催条件スライスを構築する."""
    if enriched.empty:
        return {"available": False}

    group_cols = [
        "venue_label",
        "surface",
        "distance_category",
        "starter_count_band",
        "grade_cd",
        "track_condition_label",
        "is_local_venue",
        "is_winter_season",
        "popularity_band",
        "is_top_popularity",
    ]
    bad = enriched.loc[enriched["is_bad_month"]].copy()
    good = enriched.loc[~enriched["is_bad_month"]].copy()

    slices: dict[str, object] = {
        "bad_months": list(FOCUS_MONTHS),
        "bad_month_summary": aggregate_roi_table(bad, group_col="month", min_bets=1),
        "by_dimension": {},
        "bad_month_concentration": [],
    }

    by_dimension = as_dict(slices.get("by_dimension"))
    for col in group_cols:
        if col not in enriched.columns:
            continue
        bad_rows = aggregate_roi_table(bad, group_col=col, min_bets=3)
        good_rows = aggregate_roi_table(good, group_col=col, min_bets=5)
        by_dimension[col] = {"bad_months": bad_rows, "other_months": good_rows}
    slices["by_dimension"] = by_dimension

    total_bad = len(bad)
    concentration: list[dict[str, object]] = []
    for col in ["venue_label", "surface", "is_local_venue", "is_winter_season", "grade_cd"]:
        if col not in enriched.columns or total_bad == 0:
            continue
        counts = bad.groupby(col, observed=True).size()
        for group, n in counts.items():
            share = float(n / total_bad)
            concentration.append(
                {
                    "dimension": col,
                    "group": str(group),
                    "n_bets_bad_months": int(n),
                    "share_of_bad_month_bets_pct": share * 100.0,
                }
            )
    slices["bad_month_concentration"] = sorted(
        concentration,
        key=lambda r: -float(r.get("share_of_bad_month_bets_pct", 0.0)),
    )
    return slices


def build_focus_month_verdict(monthly_rows: Sequence[object]) -> dict[str, object]:
    focus = [as_dict(r) for r in monthly_rows if as_dict(r).get("is_focus_month")]
    alerts = [r for r in focus if r.get("calibration_alert")]
    strong = [r for r in focus if r.get("calibration_alert_strong")]
    zero_hit_focus = [
        r.get("month")
        for r in focus
        if (as_int(r.get("actual_hits")) == 0) and ((as_float(r.get("expected_hits")) or 0.0) >= 1.5)
    ]
    interpretation: str
    if strong:
        interpretation = "z < -3 の月あり。予測優位の一時消失。サーキットブレーカー優先。"
    elif alerts:
        interpretation = "z < -2 の月あり。較正ドリフト疑い。参戦縮小ルールを設計する。"
    elif zero_hit_focus:
        interpretation = (
            f"z < -2 は未満だが、期待的中≧1.5で実的中0の月あり ({', '.join(str(m) for m in zero_hit_focus)})。"
            "的中ゼロの損失は大きい。ROIベースのサーキットブレーカーも併用する。"
        )
    else:
        interpretation = "z < -2 は未検出。オッズ取り乖離など別因を開催条件と併せて見る。"
    return {
        "focus_months": list(FOCUS_MONTHS),
        "focus_rows": focus,
        "calibration_alert_months": [r.get("month") for r in alerts],
        "calibration_alert_strong_months": [r.get("month") for r in strong],
        "zero_hit_despite_material_expectation_months": zero_hit_focus,
        "interpretation": interpretation,
    }


def build_circuit_breaker_implications(
    verdict: dict[str, object],
    condition_slices: dict[str, object],
) -> list[str]:
    notes: list[str] = []
    strong = as_list(verdict.get("calibration_alert_strong_months"))
    alert = as_list(verdict.get("calibration_alert_months"))
    if strong:
        notes.append(
            f"z < -3 の月: {', '.join(str(m) for m in strong)}。"
            "静的な券種・帯修正よりローリング的中・期待回収のサーキットブレーカーを優先する。"
        )
    elif alert:
        notes.append(
            f"z < -2 の月: {', '.join(str(m) for m in alert)}。較正ドリフトの疑い。参戦縮小ルールの設計対象とする。"
        )

    conc = as_list(condition_slices.get("bad_month_concentration"))
    top = [as_dict(c) for c in conc[:5] if isinstance(c, dict)]
    if top:
        parts = [f"{c.get('dimension')}={c.get('group')}({c.get('share_of_bad_month_bets_pct'):.1f}%)" for c in top]
        notes.append(f"悪化月の買い目集中: {', '.join(parts)}。開催条件ゲートの候補を検討する。")
    if not notes:
        notes.append("追加分解では明確な較正アラート・開催偏りは限定的。引き続き監視層で設計する。")
    return notes


def render_followup_markdown(artifact: FollowupArtifact) -> str:
    monthly = as_list(artifact.get("monthly_expected_vs_actual"))
    verdict = as_dict(artifact.get("focus_month_verdict"))
    conditions = as_dict(artifact.get("condition_slices"))
    implications = artifact.get("circuit_breaker_implication") or []

    monthly_table = "\n".join(
        f"| {row.get('month')} | {row.get('n_bets')} | {as_float(row.get('expected_hits')):.2f} "
        f"| {row.get('actual_hits')} | {as_float(row.get('hit_gap')):.2f} "
        f"| {as_float(row.get('z_score')):.2f} | {'✓' if row.get('calibration_alert') else ''} |"
        for row_obj in monthly
        if (row := as_dict(row_obj)) and row.get("expected_hits") is not None
    )
    implication_lines = "\n".join(f"- {line}" for line in as_list(implications))

    return f"""# Phase T U4 — 標準失敗解剖 追加分解

## 要点

- **目的**: 期待的中 vs 実的中、悪化月の開催条件偏りを確認する。
- **結論**: status = **{artifact.get("status", "PENDING")}**
- **焦点月**: {", ".join(FOCUS_MONTHS)}

## 1. 月次 期待的中 vs 実的中

| 月 | 買い目 | 期待的中 | 実的中 | gap | z | z<-2 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
{monthly_table}

**判定**: {verdict.get("interpretation", "—")}

強アラート月 (z<-3): `{verdict.get("calibration_alert_strong_months", [])}`

## 2. 悪化月の開催条件

**悪化月サマリー（月別）**

{json.dumps(conditions.get("bad_month_summary", []), ensure_ascii=False, indent=2)}

**買い目集中（悪化月内シェア上位）**

{json.dumps(as_list(conditions.get("bad_month_concentration"))[:12], ensure_ascii=False, indent=2)}

## 3. サーキットブレーカー含意

{implication_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_u4_standard_failure_followup(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    normalize_budget_jpy: int = 3000,
) -> FollowupArtifact:
    purchased, oof_df, coverage = _collect_standard_purchased(
        oof_path=oof_path,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    monthly = build_monthly_expected_vs_actual(purchased)
    verdict = build_focus_month_verdict(monthly)
    enriched = _enrich_purchased_for_conditions(purchased, oof_df=oof_df)
    condition_slices = build_condition_slice_analysis(enriched)
    implications = build_circuit_breaker_implications(verdict, condition_slices)

    artifact: FollowupArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "followup_complete",
        "design_window": {
            "start": DESIGN_START,
            "end": DESIGN_END,
            "race_count": str(coverage.get("race_count", "")),
        },
        "focus_months": list(FOCUS_MONTHS),
        "monthly_expected_vs_actual": monthly,
        "focus_month_verdict": verdict,
        "condition_slices": condition_slices,
        "circuit_breaker_implication": implications,
        "notes": [
            "predicted_probability は購入時 ticket.confidence を使用。",
            "z = (actual - expected) / sqrt(sum p(1-p))。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_followup_markdown(artifact), encoding="utf-8")

    logger.info(
        "phase_t_u4_standard_failure_followup_complete",
        alert_months=verdict.get("calibration_alert_months"),
        strong_months=verdict.get("calibration_alert_strong_months"),
    )
    return artifact
