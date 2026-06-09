"""Phase T U1 — 保守プリセット採用候補レビュー (第一候補 min_odds_wide=3.0)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_course_meta_for_race_ids
from vanguard.analysis.guide_backtest_metrics import (
    build_equity_curve_jpy,
    compute_advanced_risk_metrics,
    compute_rolling_roi_metrics,
)
from vanguard.analysis.guide_comparison_statistics import (
    DEFAULT_N_BOOTSTRAP,
    block_bootstrap_roi_difference,
    roi_z_test_one_system,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import (
    EVAL_KEY,
    _conservative_spec,
    load_v2c_eval_oof,
    write_eval_set_oof_window,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.standard_v3_audit_collect import filter_skipped_executable_not_selected
from vanguard.analysis.standard_v3_backtest_review import _preset_guide_analysis, _skip_metrics
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    build_extended_preset_metrics,
    count_oof_races_in_path,
)

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u1_conservative_preset_adoption_review"
APPROACH = EXPERIMENT_ID

DEFAULT_JSON = Path(f"artifacts/monitoring/{EXPERIMENT_ID}_20260610.json")
DEFAULT_MD = Path(f"docs/analysis/evidence/{EXPERIMENT_ID}_20260610.md")

PRIMARY_VARIANT_ID = "a_min_odds_wide_3_0"
PRIMARY_MIN_ODDS_WIDE = 3.0

RunMode = Literal["preflight", "full", "report"]

VENUE_LABELS: dict[str, str] = {
    "01": "札幌",
    "02": "函館",
    "03": "福島",
    "04": "新潟",
    "05": "東京",
    "06": "中山",
    "07": "中京",
    "08": "京都",
    "09": "阪神",
    "10": "小倉",
}


class ReviewVariantSpec(TypedDict):
    variant_id: str
    label: str
    role: str
    param_overrides: dict[str, float | bool]


ADOPTION_DECISION: dict[str, object] = {
    "next_phase": "conservative_preset_v1_applied",
    "primary_candidate": "min_odds_wide_3_0",
    "decision": "adopt_with_warning",
    "status": "adopted_v1",
    "code_applied_at": "2026-06-10",
    "cautions": [
        "月次プラス率 42.9% — 毎月黒字ではない",
        "compound 案 (3.0 + favorite EV penalty) は第2優先で保留",
    ],
}

COMPARE_VARIANTS: tuple[ReviewVariantSpec, ...] = (
    {
        "variant_id": "baseline",
        "label": "現行保守 (U1前・除外なし)",
        "role": "baseline",
        "param_overrides": {"wide_min_odds_exclude_enabled": False},
    },
    {
        "variant_id": "a_min_odds_wide_2_5",
        "label": "min_odds_wide=2.5",
        "role": "sensitivity",
        "param_overrides": {"min_odds_wide": 2.5, "wide_min_odds_exclude_enabled": True},
    },
    {
        "variant_id": PRIMARY_VARIANT_ID,
        "label": "min_odds_wide=3.0 (第一候補)",
        "role": "primary_candidate",
        "param_overrides": {"min_odds_wide": 3.0, "wide_min_odds_exclude_enabled": True},
    },
    {
        "variant_id": "a_min_odds_wide_3_5",
        "label": "min_odds_wide=3.5",
        "role": "sensitivity",
        "param_overrides": {"min_odds_wide": 3.5, "wide_min_odds_exclude_enabled": True},
    },
    {
        "variant_id": "a_min_odds_wide_4_0",
        "label": "min_odds_wide=4.0",
        "role": "reference",
        "param_overrides": {"min_odds_wide": 4.0, "wide_min_odds_exclude_enabled": True},
    },
)

OPTIONAL_COMPOUND_VARIANTS: tuple[ReviewVariantSpec, ...] = (
    {
        "variant_id": "compound_3_0_fav_penalty_0_90",
        "label": "3.0 + favorite EV penalty 0.90",
        "role": "optional_compound",
        "param_overrides": {
            "min_odds_wide": 3.0,
            "wide_min_odds_exclude_enabled": True,
            "favorite_included_wide_ev_penalty": 0.90,
        },
    },
    {
        "variant_id": "compound_3_0_fav_penalty_0_85",
        "label": "3.0 + favorite EV penalty 0.85",
        "role": "optional_compound",
        "param_overrides": {
            "min_odds_wide": 3.0,
            "wide_min_odds_exclude_enabled": True,
            "favorite_included_wide_ev_penalty": 0.85,
        },
    },
)


@dataclass(frozen=True)
class VariantRunResult:
    spec: ReviewVariantSpec
    metrics: dict[str, object]
    guide_analysis: dict[str, object]
    purchased: pd.DataFrame
    skipped: pd.DataFrame


def _distance_category(distance: float | None) -> str:
    if distance is None or not np.isfinite(distance):
        return "unknown"
    d = float(distance)
    if d <= 1400:
        return "sprint_lte1400"
    if d <= 1800:
        return "mile_1401_1800"
    if d <= 2200:
        return "middle_1801_2200"
    return "long_gt2200"


def _surface_label(course_cd: str | None) -> str:
    if not course_cd:
        return "unknown"
    try:
        val = int(str(course_cd).strip())
    except ValueError:
        return "unknown"
    if val < 30:
        return "turf"
    if val >= 50:
        return "dirt"
    return "other"


def build_popularity_lookup(oof: pd.DataFrame) -> dict[tuple[str, int], float]:
    if oof.empty or "popularity" not in oof.columns:
        return {}
    work = oof[["race_id", "horse_number", "popularity"]].copy()
    work["race_id"] = work["race_id"].astype(str)
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce")
    work["popularity"] = pd.to_numeric(work["popularity"], errors="coerce")
    work = work.dropna(subset=["race_id", "horse_number", "popularity"])
    return {(str(row.race_id), int(row.horse_number)): float(row.popularity) for row in work.itertuples(index=False)}


def enrich_tickets(
    tickets: pd.DataFrame,
    *,
    race_meta: pd.DataFrame,
    pop_lookup: dict[tuple[str, int], float],
) -> pd.DataFrame:
    """購入/見送り ticket に競馬場・距離・芝ダ・人気帯を付与する."""
    if tickets.empty:
        return tickets
    out = tickets.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["venue_code"] = out["race_id"].str.slice(8, 10)
    out["venue_label"] = out["venue_code"].map(VENUE_LABELS).fillna(out["venue_code"])

    if not race_meta.empty:
        meta = race_meta.copy()
        meta["race_id"] = meta["race_id"].astype(str)
        race_level = meta.drop_duplicates(subset=["race_id"], keep="first")
        out = out.merge(race_level[["race_id", "course_cd", "distance"]], on="race_id", how="left")
    else:
        out["course_cd"] = None
        out["distance"] = np.nan

    out["distance"] = pd.to_numeric(out["distance"], errors="coerce")
    out["distance_category"] = out["distance"].map(lambda d: _distance_category(as_float(d)))
    out["surface"] = out["course_cd"].map(lambda c: _surface_label(str(c) if c is not None else None))

    pops: list[float | None] = []
    fav_flags: list[bool | None] = []
    for _, row in out.iterrows():
        rid = str(row["race_id"])
        h1 = int(row.get("horse_number", 0) or 0)
        h2 = int(row.get("horse_number_2", 0) or 0)
        p1 = pop_lookup.get((rid, h1))
        p2 = pop_lookup.get((rid, h2)) if h2 > 0 else None
        pops.append(p1)
        if str(row.get("bet_type", "")) == "wide" and p1 is not None and p2 is not None:
            fav_flags.append(int(p1) == 1 or int(p2) == 1)
        else:
            fav_flags.append(None)
    out["popularity_1"] = pops
    out["favorite_included_wide"] = fav_flags
    pop_vals = pd.to_numeric(out["popularity_1"], errors="coerce")
    out["popularity_band"] = pd.cut(
        pop_vals.fillna(99.0),
        bins=[0, 3, 6, 9, 12, np.inf],
        labels=["fav1_3", "pop4_6", "pop7_9", "pop10_12", "pop13_plus"],
        include_lowest=True,
    ).astype(str)
    return out


def aggregate_roi_table(
    tickets: pd.DataFrame,
    *,
    group_col: str,
    min_bets: int = 5,
) -> list[dict[str, object]]:
    if tickets.empty or group_col not in tickets.columns:
        return []
    work = tickets.copy()
    grouped = (
        work.groupby(group_col, observed=True)
        .agg(
            n_bets=("race_id", "count"),
            n_hits=("is_hit", "sum"),
            total_bet=("bet_amount", "sum"),
            total_profit=("profit", "sum"),
        )
        .reset_index()
    )
    rows: list[dict[str, object]] = []
    for _, row in grouped.iterrows():
        n = int(row["n_bets"])
        if n < min_bets:
            continue
        bet = float(row["total_bet"])
        prof = float(row["total_profit"])
        roi = (bet + prof) / bet if bet > 0 else None
        rows.append(
            {
                "group": str(row[group_col]),
                "n_bets": n,
                "n_hits": int(row["n_hits"]),
                "total_bet_jpy": int(bet),
                "total_profit_jpy": int(prof),
                "roi": roi,
                "roi_pct": (roi * 100.0) if roi is not None else None,
            }
        )
    return sorted(rows, key=lambda r: str(r["group"]))


def monthly_breakdown(tickets: pd.DataFrame) -> list[dict[str, object]]:
    if tickets.empty or "race_date" not in tickets.columns:
        return []
    work = tickets.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work = work.dropna(subset=["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        bet = float(pd.to_numeric(grp["bet_amount"], errors="coerce").fillna(0.0).sum())
        prof = float(pd.to_numeric(grp["profit"], errors="coerce").fillna(0.0).sum())
        n_bets = len(grp)
        n_races = int(grp["race_id"].nunique())
        roi = (bet + prof) / bet if bet > 0 else None
        rows.append(
            {
                "month": str(month),
                "n_bets": n_bets,
                "n_bet_races": n_races,
                "total_bet_jpy": int(bet),
                "total_profit_jpy": int(prof),
                "roi": roi,
                "roi_pct": (roi * 100.0) if roi is not None else None,
            }
        )
    return sorted(rows, key=lambda r: str(r["month"]))


def race_block_bootstrap_roi(
    tickets: pd.DataFrame,
    *,
    n_bootstrap: int = DEFAULT_N_BOOTSTRAP,
    random_seed: int = 42,
) -> dict[str, object]:
    """レース単位ブートストラップで合算 ROI の 95% CI を推定する."""
    if tickets.empty or "race_id" not in tickets.columns:
        return {"available": False, "reason": "購入なし"}
    per_race = tickets.groupby("race_id", observed=True)
    stakes = per_race["bet_amount"].sum()
    profits = per_race["profit"].sum()
    valid = stakes > 0
    if not valid.any():
        return {"available": False, "reason": "購入額ゼロ"}
    race_rois = ((stakes[valid] + profits[valid]) / stakes[valid]).astype(float).to_numpy()
    n = race_rois.size
    if n < 3:
        return {"available": False, "reason": "レース数不足", "n_races": int(n)}
    rng = np.random.default_rng(random_seed)
    samples = np.empty(n_bootstrap, dtype=float)
    for i in range(n_bootstrap):
        picked = rng.choice(race_rois, size=n, replace=True)
        samples[i] = float(picked.mean())
    lo, hi = float(np.percentile(samples, 2.5)), float(np.percentile(samples, 97.5))
    point = float(race_rois.mean())
    total_bet = float(stakes.sum())
    total_profit = float(profits.sum())
    system_roi = (total_bet + total_profit) / total_bet if total_bet > 0 else None
    return {
        "available": True,
        "n_bootstrap": n_bootstrap,
        "n_races": int(n),
        "point_roi": system_roi,
        "mean_race_roi": point,
        "ci_95_low": lo,
        "ci_95_high": hi,
        "ci_excludes_1_0": lo > 1.0,
    }


def stability_summary(monthly: list[dict[str, object]], *, total_profit: int) -> dict[str, object]:
    if not monthly:
        return {"available": False}
    profits = [as_int(m.get("total_profit_jpy")) or 0 for m in monthly]
    rois = [as_float(m.get("roi")) for m in monthly]
    abs_total = sum(abs(p) for p in profits) or 1
    top_month = max(monthly, key=lambda m: as_int(m.get("total_profit_jpy")) or 0)
    top_share = (as_int(top_month.get("total_profit_jpy")) or 0) / abs_total if abs_total else 0.0
    below_100 = sum(1 for r in rois if r is not None and r < 1.0)
    return {
        "available": True,
        "n_months": len(monthly),
        "months_roi_below_100pct": below_100,
        "months_roi_gte_100pct": len(monthly) - below_100,
        "monthly_positive_rate": (len(monthly) - below_100) / len(monthly),
        "top_month": top_month.get("month"),
        "top_month_profit_jpy": top_month.get("total_profit_jpy"),
        "top_month_profit_share_of_abs": top_share,
        "concentration_warning": top_share > 0.50,
    }


def favorite_wide_breakdown(tickets: pd.DataFrame) -> list[dict[str, object]]:
    wide = tickets.loc[tickets["bet_type"] == "wide"].copy() if not tickets.empty else tickets
    if wide.empty or "favorite_included_wide" not in wide.columns:
        return []
    rows: list[dict[str, object]] = []
    for label, flag in (("favorite_included", True), ("non_favorite", False)):
        sub = wide.loc[wide["favorite_included_wide"] == flag]
        if sub.empty:
            continue
        bet = float(sub["bet_amount"].sum())
        prof = float(sub["profit"].sum())
        roi = (bet + prof) / bet if bet > 0 else None
        rows.append(
            {
                "segment": label,
                "n_bets": len(sub),
                "roi": roi,
                "roi_pct": (roi * 100.0) if roi is not None else None,
                "total_profit_jpy": int(prof),
            }
        )
    return rows


def skipped_executable_roi(skipped: pd.DataFrame) -> list[dict[str, object]]:
    exec_skip = filter_skipped_executable_not_selected(skipped)
    if exec_skip.empty:
        return []
    bet = float(exec_skip["bet_amount"].sum()) if "bet_amount" in exec_skip.columns else 0.0
    prof = float(exec_skip["profit"].sum()) if "profit" in exec_skip.columns else 0.0
    if bet <= 0:
        return []
    return [
        {
            "segment": "skipped_executable",
            "n_bets": len(exec_skip),
            "roi": (bet + prof) / bet,
            "total_profit_jpy": int(prof),
        }
    ]


def build_primary_deep_dive(
    *,
    purchased: pd.DataFrame,
    skipped: pd.DataFrame,
    metrics: dict[str, object],
    guide_analysis: dict[str, object],
    race_meta: pd.DataFrame,
    pop_lookup: dict[tuple[str, int], float],
) -> dict[str, object]:
    enriched = enrich_tickets(purchased, race_meta=race_meta, pop_lookup=pop_lookup)
    monthly = monthly_breakdown(enriched)
    total_profit = as_int(metrics.get("total_profit")) or 0
    return {
        "monthly": monthly,
        "monthly_stability": stability_summary(monthly, total_profit=total_profit),
        "equity_curve": build_equity_curve_jpy(enriched),
        "rolling_roi": compute_rolling_roi_metrics(enriched),
        "risk_advanced": compute_advanced_risk_metrics(
            enriched,
            total_profit=total_profit,
            max_drawdown_ratio=as_float(metrics.get("max_drawdown")) or 0.0,
        ),
        "max_losing_streak_races": metrics.get("max_losing_streak_races"),
        "max_losing_streak_bets": metrics.get("max_losing_streak_bets"),
        "by_venue": aggregate_roi_table(enriched, group_col="venue_label"),
        "by_distance_category": aggregate_roi_table(enriched, group_col="distance_category"),
        "by_surface": aggregate_roi_table(enriched, group_col="surface"),
        "by_popularity_band": aggregate_roi_table(enriched, group_col="popularity_band"),
        "by_odds_band": aggregate_roi_table(enriched, group_col="odds_band")
        if "odds_band" in enriched.columns
        else guide_analysis.get("odds_band_purchased"),
        "by_ev_band": aggregate_roi_table(enriched, group_col="ev_band")
        if "ev_band" in enriched.columns
        else guide_analysis.get("ev_band_purchased"),
        "favorite_wide_breakdown": favorite_wide_breakdown(enriched),
        "skipped_executable_roi": skipped_executable_roi(skipped),
        "bootstrap_roi": race_block_bootstrap_roi(enriched),
        "roi_z_test": roi_z_test_one_system(enriched),
        "guide_analysis": guide_analysis,
    }


def _collect_variant(
    spec: ReviewVariantSpec,
    *,
    window_to_path: dict[str, Path],
    base_params: object,
    supplements: dict[str, Path],
    cfg: LongtermRunConfig,
) -> VariantRunResult:
    from vanguard.analysis.portfolio_simulator import PortfolioParams
    from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
    from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames

    assert isinstance(base_params, PortfolioParams)
    exp_spec = _conservative_spec(spec["param_overrides"])
    purchased, skipped, audit_counters = collect_preset_audit_frames(
        spec=exp_spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
    )
    params = exp_spec.resolve_params(base_params)
    if cfg.normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    oof_total = sum(count_oof_races_in_path(p) for p in window_to_path.values())
    n_bet = int(purchased["race_id"].nunique()) if not purchased.empty and "race_id" in purchased.columns else 0
    _skip_metrics(
        n_bet_races=n_bet,
        oof_race_count=oof_total,
        skipped_df=skipped,
        audit_counters=audit_counters,
    )
    guide = _preset_guide_analysis(purchased=purchased, skipped=skipped)
    metrics = build_extended_preset_metrics(
        spec=exp_spec,
        tickets=purchased,
        race_budget_jpy=race_budget,
        target_tickets_min=cfg.target_tickets_min,
        target_tickets_max=cfg.target_tickets_max,
        oof_race_count_total=oof_total,
        oof_race_counts={k: count_oof_races_in_path(p) for k, p in window_to_path.items()},
        selector_mode=str(params.single_race_selector_mode),
    )
    metrics["key"] = exp_spec.key
    metrics["label"] = exp_spec.label
    metrics["risk_advanced"] = compute_advanced_risk_metrics(
        purchased,
        total_profit=as_int(metrics.get("total_profit")),
        max_drawdown_ratio=as_float(metrics.get("max_drawdown")),
    )
    metrics["rolling_roi"] = compute_rolling_roi_metrics(purchased)
    return VariantRunResult(
        spec=spec,
        metrics=metrics,
        guide_analysis=guide,
        purchased=purchased,
        skipped=skipped,
    )


def _summary_row(result: VariantRunResult) -> dict[str, object]:
    m = result.metrics
    return {
        "variant_id": result.spec["variant_id"],
        "label": result.spec["label"],
        "role": result.spec["role"],
        "param_overrides": result.spec["param_overrides"],
        "roi": m.get("roi"),
        "roi_pct": (as_float(m.get("roi")) or 0.0) * 100.0,
        "purchase_rate": m.get("purchase_rate"),
        "n_bet_races": m.get("n_bet_races"),
        "max_drawdown": m.get("max_drawdown"),
        "monthly_positive_rate": m.get("monthly_positive_rate"),
        "mean_tickets_per_bet_race": m.get("mean_tickets_per_bet_race"),
    }


def render_adoption_review_markdown(artifact: dict[str, object]) -> str:
    decision = as_dict(artifact.get("decision"))
    primary = as_dict(artifact.get("primary_deep_dive"))
    monthly = as_list(primary.get("monthly"))
    bootstrap = as_dict(primary.get("bootstrap_roi"))
    sensitivity = as_list(artifact.get("sensitivity_comparison"))
    compound = as_list(artifact.get("optional_compound"))

    lines = [
        "# Phase T U1 — 保守プリセット採用候補レビュー",
        "",
        "## 要点",
        "",
        "- **この文書の目的**: 保守 v1 (`min_odds_wide=3.0`) 採用判断の根拠を記録する。",
        "- **読者が取る判断**: 監視付き採用を継続する。compound 案は第2優先。",
        "- **結論**: **adopt_with_warning** — コード反映済み (2026-06-10)。",
        "",
        f"- generated_at: **{artifact.get('generated_at', '')}**",
        "- primary_candidate: **min_odds_wide=3.0**",
        f"- status: **{decision.get('status', '')}**",
        "",
        "## 1. 判断",
        "",
        "```yaml",
        "decision:",
        f"  next_phase: {decision.get('next_phase')}",
        f"  primary_candidate: {decision.get('primary_candidate')}",
        f"  decision: {decision.get('decision')}",
        f"  status: {decision.get('status')}",
        f"  code_applied_at: {decision.get('code_applied_at')}",
        "  cautions:",
        *[f"    - {c}" for c in as_list(decision.get("cautions"))],
        "```",
        "",
        "## 2. 感度比較 (A: min_odds_wide 除外)",
        "",
        "| variant | ROI | 購入率 | 購入レース | 最大DD | 役割 |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row_obj in sensitivity:
        row = as_dict(row_obj)
        lines.append(
            "| {label} | {roi:.2f}% | {pr:.2f}% | {nr} | {dd:.4f} | {role} |".format(
                label=row.get("label", ""),
                roi=as_float(row.get("roi_pct")) or 0.0,
                pr=(as_float(row.get("purchase_rate")) or 0.0) * 100.0,
                nr=row.get("n_bet_races", "—"),
                dd=as_float(row.get("max_drawdown")) or 0.0,
                role=row.get("role", ""),
            )
        )
    lines.extend(["", "## 3. 第一候補 (3.0) 深掘り", ""])
    bs_lo = bootstrap.get("ci_95_low")
    bs_hi = bootstrap.get("ci_95_high")
    lines.extend(
        [
            f"- bootstrap 95% CI (レース平均 ROI): **{bs_lo:.4f} 〜 {bs_hi:.4f}**"
            if bs_lo is not None and bs_hi is not None
            else "- bootstrap: データ不足",
            f"- CI が 1.0 を下回るか: **{bootstrap.get('ci_excludes_1_0')}**",
            "",
            "### 月別",
            "",
            "| 月 | ROI | 購入数 | 購入レース | 収支(円) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for row_obj in monthly:
        row = as_dict(row_obj)
        lines.append(
            "| {month} | {roi:.2f}% | {nb} | {nr} | {prof:,} |".format(
                month=row.get("month"),
                roi=as_float(row.get("roi_pct")) or 0.0,
                nb=row.get("n_bets"),
                nr=row.get("n_bet_races"),
                prof=as_int(row.get("total_profit_jpy")) or 0,
            )
        )
    stab = as_dict(primary.get("monthly_stability"))
    lines.extend(
        [
            "",
            f"- 月次プラス率: **{(as_float(stab.get('monthly_positive_rate')) or 0.0) * 100:.1f}%**",
            f"- 利益集中度警告 (>50%): **{stab.get('concentration_warning')}**",
            "",
        ]
    )
    if compound:
        lines.extend(["## 4. 任意 compound (3.0 + B)", "", "| variant | ROI | 購入率 |", "| --- | ---: | ---: |"])
        for row_obj in compound:
            row = as_dict(row_obj)
            lines.append(
                f"| {row.get('label')} | {(as_float(row.get('roi_pct')) or 0.0):.2f}% | "
                f"{(as_float(row.get('purchase_rate')) or 0.0) * 100.0:.2f}% |"
            )
        lines.append("")
    lines.extend(
        [
            "## 5. 次アクション",
            "",
            "- v1 (3.0) は **コード反映済み** — `apply_conservative_wide_odds_v1` (`tactic_profile.py`)。",
            "- compound は 3.0 単独の live 監視後に **第2優先** で試す。",
            "- `low_odds_wide_ev_penalty` (C) は **不採用** で固定。",
            "",
        ]
    )
    return "\n".join(lines)


def run_phase_t_u1_conservative_preset_adoption_review(
    *,
    mode: RunMode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    include_compound: bool = True,
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """第一候補 min_odds_wide=3.0 の採用レビューを実行する."""
    artifact: dict[str, object] = {
        "experiment_id": EXPERIMENT_ID,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "evaluation_set": EVAL_KEY,
        "model": "v2c_baseline",
        "decision": ADOPTION_DECISION,
        "rejected": ["low_odds_wide_ev_penalty"],
    }

    if mode == "preflight":
        load_v2c_eval_oof()
        artifact["status"] = "PREFLIGHT_OK"
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return artifact

    if mode == "report":
        if not json_path.is_file():
            msg = f"adoption review JSON が無い: {json_path}"
            raise FileNotFoundError(msg)
        loaded = json.loads(json_path.read_text(encoding="utf-8"))
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_adoption_review_markdown(loaded), encoding="utf-8")
        return loaded

    oof = load_v2c_eval_oof()
    pop_lookup = build_popularity_lookup(oof)
    race_ids = sorted(oof["race_id"].astype(str).unique().tolist())
    try:
        race_meta = load_race_course_meta_for_race_ids(race_ids)
    except Exception as exc:
        logger.warning("race_meta_load_failed", error=str(exc))
        race_meta = pd.DataFrame(columns=["race_id", "course_cd", "distance"])

    tmp_root = Path(f"artifacts/baseline_phase_t/u1_adoption_review_{EVAL_KEY}")
    window_to_path = write_eval_set_oof_window(oof, output_root=tmp_root, eval_key=EVAL_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=Path(f"artifacts/settlement_supplements/u1_adoption_review_{EVAL_KEY}"),
        export_missing=True,
    )
    cfg = LongtermRunConfig(
        params_toml=DEFAULT_PARAMS_TOML,
        normalize_budget_jpy=3000,
        max_races_per_window=max_races_per_window,
    )
    base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)

    results: dict[str, VariantRunResult] = {}
    for spec in COMPARE_VARIANTS:
        logger.info("adoption_review_variant", variant=spec["variant_id"])
        results[spec["variant_id"]] = _collect_variant(
            spec,
            window_to_path=window_to_path,
            base_params=base_params,
            supplements=supplements,
            cfg=cfg,
        )

    compound_rows: list[dict[str, object]] = []
    if include_compound:
        for spec in OPTIONAL_COMPOUND_VARIANTS:
            logger.info("adoption_review_compound", variant=spec["variant_id"])
            res = _collect_variant(
                spec,
                window_to_path=window_to_path,
                base_params=base_params,
                supplements=supplements,
                cfg=cfg,
            )
            compound_rows.append(_summary_row(res))

    primary = results[PRIMARY_VARIANT_ID]
    baseline = results["baseline"]
    primary_deep = build_primary_deep_dive(
        purchased=primary.purchased,
        skipped=primary.skipped,
        metrics=primary.metrics,
        guide_analysis=primary.guide_analysis,
        race_meta=race_meta,
        pop_lookup=pop_lookup,
    )

    vs_baseline_bs = block_bootstrap_roi_difference(primary.purchased, baseline.purchased)

    artifact.update(
        {
            "status": "COMPLETE",
            "sensitivity_comparison": [_summary_row(results[s["variant_id"]]) for s in COMPARE_VARIANTS],
            "primary_deep_dive": primary_deep,
            "optional_compound": compound_rows,
            "primary_vs_baseline": {
                "block_bootstrap_roi_diff": vs_baseline_bs,
                "roi_delta": (as_float(primary.metrics.get("roi")) or 0.0)
                - (as_float(baseline.metrics.get("roi")) or 0.0),
            },
            "priority_order": [
                "min_odds_wide_3_0_stability",
                "min_odds_wide_3_0_plus_favorite_ev_penalty",
                "min_odds_wide_3_5_comparison",
                "min_odds_wide_4_0_reference",
            ],
        }
    )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_adoption_review_markdown(artifact), encoding="utf-8")
    logger.info(
        "adoption_review_complete",
        primary_roi=primary.metrics.get("roi"),
        bootstrap_excludes_1=as_dict(primary_deep.get("bootstrap_roi")).get("ci_excludes_1_0"),
    )
    return artifact
