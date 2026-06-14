"""2025 Q3 集中スロットの条件別深掘り (FPA009 赤字窓)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.stage1_deploy_remediation import (
    EVAL_WINDOW_KEY,
    load_deploy_remediation_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    _collect_u4_slot_frames,
)

logger = structlog.get_logger()

DEFAULT_OOF_PATH = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv")
DEFAULT_REMEDIATION_CONFIG = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_q3_condition_analysis")

SliceKind = Literal["quarter", "month"]

QUARTER_SLICES_2025: tuple[tuple[str, str, str, str], ...] = (
    ("q_2025_q1", "2025年Q1", "2025-01-01", "2025-03-31"),
    ("q_2025_q2", "2025年Q2", "2025-04-01", "2025-06-30"),
    ("q_2025_q3", "2025年Q3", "2025-07-01", "2025-09-30"),
    ("q_2025_q4", "2025年Q4", "2025-10-01", "2025-12-31"),
)

Q3_MONTH_SLICES: tuple[tuple[str, str, str, str], ...] = (
    ("2025-07", "2025年7月", "2025-07-01", "2025-07-31"),
    ("2025-08", "2025年8月", "2025-08-01", "2025-08-31"),
    ("2025-09", "2025年9月", "2025-09-01", "2025-09-30"),
)


@dataclass(frozen=True, slots=True)
class SliceDefinition:
    """期間スライス定義."""

    slice_id: str
    label: str
    start: str
    end: str
    kind: SliceKind


def _slice_defs(
    slices: tuple[tuple[str, str, str, str], ...],
    *,
    kind: SliceKind,
) -> tuple[SliceDefinition, ...]:
    return tuple(
        SliceDefinition(slice_id=sid, label=label, start=start, end=end, kind=kind) for sid, label, start, end in slices
    )


def _filter_purchased_by_dates(
    purchased: pd.DataFrame,
    *,
    start: str,
    end: str,
) -> pd.DataFrame:
    if purchased.empty or "race_date" not in purchased.columns:
        return purchased.iloc[0:0].copy()
    dates = pd.to_datetime(purchased["race_date"], errors="coerce")
    mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return purchased.loc[mask].copy()


def _aggregate_purchased_slice(purchased: pd.DataFrame) -> dict[str, Any]:
    if purchased.empty:
        return {"n_bets": 0, "n_races": 0, "recovery_rate_pct": None, "total_profit_jpy": 0}
    stake = pd.to_numeric(purchased["bet_amount"], errors="coerce").fillna(0).astype(int).sum()
    profit = pd.to_numeric(purchased["profit"], errors="coerce").fillna(0).astype(int).sum()
    n_races = int(purchased["race_id"].nunique()) if "race_id" in purchased.columns else 0
    recovery = (stake + profit) / stake * 100.0 if stake > 0 else None
    hit_rate = float(pd.to_numeric(purchased["is_hit"], errors="coerce").fillna(0).mean()) if len(purchased) else None
    return {
        "n_bets": len(purchased),
        "n_races": n_races,
        "recovery_rate_pct": recovery,
        "total_profit_jpy": int(profit),
        "hit_rate": hit_rate,
    }


def _aggregate_by_dimension(
    purchased: pd.DataFrame,
    *,
    dimension: str,
) -> list[dict[str, Any]]:
    if purchased.empty or dimension not in purchased.columns:
        return []
    rows: list[dict[str, Any]] = []
    for bucket, grp in purchased.groupby(dimension, observed=True):
        summary = _aggregate_purchased_slice(grp)
        rows.append(
            {
                "dimension": dimension,
                "bucket": str(bucket),
                **summary,
            }
        )
    rows.sort(key=lambda row: float(row["recovery_rate_pct"] or 0.0))
    return rows


def collect_focus_purchased_v3(
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path = DEFAULT_OUTPUT_ROOT / "_work",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """v3 OOF + v4 是正設定で集中購入済み行を再収集する."""
    remediation = load_deploy_remediation_config(remediation_config_path)
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    eval_paths = write_eval_set_oof_window(oof_df, output_root=work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=work_root / "settlement_supplements",
        export_missing=True,
    )
    focus_slot = next(slot for slot in U4_PRODUCTION_LINEUP_SLOTS if slot.key == "focus")
    run_cfg = LongtermRunConfig(params_toml=params_toml)
    purchased, skipped, _, _ = _collect_u4_slot_frames(
        focus_slot,
        window_to_path=eval_paths,
        base_params=load_params_from_toml(params_toml),
        settlement_supplements=supplements,
        cfg=run_cfg,
        remediation=remediation,
    )
    return purchased, skipped


def analyze_quarter_condition_tables(
    purchased: pd.DataFrame,
    *,
    slices: tuple[SliceDefinition, ...] | None = None,
) -> list[dict[str, Any]]:
    """四半期ごとのサマリー + 条件別内訳を返す."""
    slice_defs = slices or _slice_defs(QUARTER_SLICES_2025, kind="quarter")
    out: list[dict[str, Any]] = []
    for sl in slice_defs:
        subset = _filter_purchased_by_dates(purchased, start=sl.start, end=sl.end)
        entry: dict[str, Any] = {
            "slice_id": sl.slice_id,
            "slice_label": sl.label,
            "slice_kind": sl.kind,
            "period": {"start": sl.start, "end": sl.end},
            "summary": _aggregate_purchased_slice(subset),
            "by_ev_band": _aggregate_by_dimension(subset, dimension="ev_band"),
            "by_odds_band": _aggregate_by_dimension(subset, dimension="odds_band"),
            "by_bet_type": _aggregate_by_dimension(subset, dimension="bet_type"),
        }
        out.append(entry)
    return out


def analyze_q3_month_breakdown(purchased: pd.DataFrame) -> list[dict[str, Any]]:
    """Q3 内の月別 breakdown."""
    q3 = _filter_purchased_by_dates(purchased, start="2025-07-01", end="2025-09-30")
    return analyze_quarter_condition_tables(
        q3,
        slices=_slice_defs(Q3_MONTH_SLICES, kind="month"),
    )


def analyze_q3_deploy_score_context(
    purchased: pd.DataFrame,
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
) -> dict[str, Any]:
    """Q3 購入馬の deploy 生確率 vs 校正スコア差分."""
    q3_purchased = _filter_purchased_by_dates(purchased, start="2025-07-01", end="2025-09-30")
    if q3_purchased.empty:
        return {"n_rows": 0}

    oof = pd.read_csv(oof_path)
    required = {"race_id", "horse_number", "pred_proba_deploy", "calibrated_score", "target_win"}
    missing = required - set(oof.columns)
    if missing:
        msg = f"OOF 列不足: {sorted(missing)}"
        raise ValueError(msg)

    keys = q3_purchased[["race_id", "horse_number", "profit", "is_hit", "bet_type"]].copy()
    keys["race_id"] = keys["race_id"].astype(str)
    keys["horse_number"] = pd.to_numeric(keys["horse_number"], errors="coerce").astype(int)
    oof["race_id"] = oof["race_id"].astype(str)
    oof["horse_number"] = pd.to_numeric(oof["horse_number"], errors="coerce").astype(int)
    merged = keys.merge(
        oof[["race_id", "horse_number", DEPLOY_PROBA_COLUMN, "calibrated_score", "target_win"]],
        on=["race_id", "horse_number"],
        how="left",
    )
    deploy = pd.to_numeric(merged[DEPLOY_PROBA_COLUMN], errors="coerce")
    calibrated = pd.to_numeric(merged["calibrated_score"], errors="coerce")
    merged["_deploy_minus_cal"] = (deploy - calibrated) * 100.0

    win_mask = pd.to_numeric(merged["is_hit"], errors="coerce").fillna(0).astype(int) == 1
    win_only = q3_purchased.loc[pd.to_numeric(q3_purchased["is_hit"], errors="coerce").fillna(0).astype(int) == 1]
    lose_only = q3_purchased.loc[pd.to_numeric(q3_purchased["is_hit"], errors="coerce").fillna(0).astype(int) == 0]

    def _score_group(label: str, frame: pd.DataFrame) -> dict[str, Any]:
        if frame.empty:
            return {"label": label, "n_bets": 0}
        return {
            "label": label,
            "n_bets": len(frame),
            "mean_deploy_minus_cal_pt": float(frame["_deploy_minus_cal"].mean()),
        }

    return {
        "n_rows": len(merged),
        "mean_deploy_minus_cal_pt": float(merged["_deploy_minus_cal"].mean()),
        "winners": _score_group("winners", merged.loc[win_mask]),
        "losers": _score_group("losers", merged.loc[~win_mask]),
        "purchased_win": _aggregate_purchased_slice(win_only),
        "purchased_lose": _aggregate_purchased_slice(lose_only),
        "by_bet_type_losers": _aggregate_by_dimension(lose_only, dimension="bet_type"),
    }


def _build_q3_conclusions(
    quarter_tables: list[dict[str, Any]],
    q3_months: list[dict[str, Any]],
    deploy_context: dict[str, Any],
) -> dict[str, Any]:
    by_id = {row["slice_id"]: row for row in quarter_tables}
    q3 = by_id.get("q_2025_q3", {})
    q2 = by_id.get("q_2025_q2", {})
    q3_roi = (q3.get("summary") or {}).get("recovery_rate_pct")
    q2_roi = (q2.get("summary") or {}).get("recovery_rate_pct")

    q3_odds = {row["bucket"]: row for row in q3.get("by_odds_band", []) if isinstance(row, dict)}
    worst_odds = min(
        (row for row in q3_odds.values() if isinstance(row.get("recovery_rate_pct"), (int, float))),
        key=lambda row: float(row["recovery_rate_pct"]),
        default=None,
    )
    worst_month = min(
        q3_months,
        key=lambda row: float((row.get("summary") or {}).get("recovery_rate_pct") or 999.0),
        default=None,
    )

    drivers: list[str] = []
    if isinstance(worst_odds, dict):
        drivers.append(f"オッズ帯 {worst_odds['bucket']} が Q3 最低 ROI {worst_odds['recovery_rate_pct']:.1f}%")
    if isinstance(worst_month, dict):
        m_roi = (worst_month.get("summary") or {}).get("recovery_rate_pct")
        if isinstance(m_roi, (int, float)):
            drivers.append(f"{worst_month['slice_label']} が Q3 内最悪 {m_roi:.1f}%")
    lose_types = deploy_context.get("by_bet_type_losers") or []
    if lose_types:
        top = min(
            (row for row in lose_types if isinstance(row.get("recovery_rate_pct"), (int, float))),
            key=lambda row: float(row["recovery_rate_pct"]),
            default=None,
        )
        if isinstance(top, dict):
            drivers.append(f"外れ券種 {top['bucket']} ROI {top['recovery_rate_pct']:.1f}%")

    return {
        "q3_focus_recovery_rate_pct": q3_roi,
        "q2_focus_recovery_rate_pct": q2_roi,
        "q3_vs_q2_delta_pt": (
            float(q3_roi) - float(q2_roi)
            if isinstance(q3_roi, (int, float)) and isinstance(q2_roi, (int, float))
            else None
        ),
        "primary_drivers": drivers,
        "recommended_next_step": (
            "2025 Q3 の中オッズ帯 (5-10) と 7-8 月の買い方見直し。L3 再学習前に券種/オッズ帯ゲート試算"
            if drivers
            else "Q3 深掘り要再実行"
        ),
    }


def run_q3_condition_deep_dive(
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    skip_ticket_replay: bool = False,
    purchased_cache: Path | None = None,
) -> dict[str, Any]:
    """Q3 条件別深掘りを実行し JSON を保存する."""
    output_root.mkdir(parents=True, exist_ok=True)
    if purchased_cache is not None and purchased_cache.is_file() and skip_ticket_replay:
        purchased = pd.read_csv(purchased_cache)
    else:
        purchased, skipped = collect_focus_purchased_v3(
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            work_root=output_root / "_work",
        )
        cache_path = output_root / "focus_purchased_v3_cache.csv"
        purchased.to_csv(cache_path, index=False)
        skipped.to_csv(output_root / "focus_skipped_v3_cache.csv", index=False)

    quarter_tables = analyze_quarter_condition_tables(purchased)
    q3_months = analyze_q3_month_breakdown(purchased)
    deploy_context = analyze_q3_deploy_score_context(purchased, oof_path=oof_path)
    conclusions = _build_q3_conclusions(quarter_tables, q3_months, deploy_context)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "quarter_condition_tables": quarter_tables,
        "q3_month_breakdown": q3_months,
        "q3_deploy_score_context": deploy_context,
        "conclusions": conclusions,
    }
    json_path = output_root / "stage1_deploy_q3_condition_analysis.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("q3_condition_analysis_complete", json_path=str(json_path))
    artifact["json_path"] = str(json_path)
    return artifact
