"""Phase H: t6-native full OOF における legacy v3.1 優位消失の分解分析."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.oof_baseline_t6_native import default_t6_native_oof_window_paths
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, SETTLEMENT_ODDS_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import CALIBRATION_BINS, _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    _build_runners_for_race,
    _load_oof_predictions,
    _ticket_rows_from_settled_race,
    resolve_settlement_supplements,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
from vanguard.analysis.standard_v3_ablation import (
    _finalize_selected_like_pipeline,
    _implied_odds,
    _select_filtered_tickets,
    build_v3_ablation_spec,
)
from vanguard.analysis.standard_v3_audit_collect import assign_ev_band
from vanguard.analysis.standard_v3_backtest_review import (
    _compute_ece_from_calibration_bins,
    compute_race_wise_auc_metrics,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_phase_d import get_phase_d_profile
from vanguard.analysis.standard_v3_unified_comparison import UNIFIED_PRESET_SLOTS, collect_unified_quad_run
from vanguard.models.prediction import PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri

logger = structlog.get_logger()

APPROACH = "standard_v31_t6_native_failure_analysis"
APPROACH_VERSION = "standard_v31_t6_native_failure_analysis_v1"

T6NativePhase = Literal["g1_short", "g2_full"]
FailureCause = Literal["model", "ev_calibration", "odds_drift", "bet_type", "gate", "selector"]
FailureBranch = Literal["A", "B", "C", "D", "E"]

DEFAULT_G1_UNIFIED_JSON = Path("artifacts/monitoring/standard_v3_unified_quad_t6_native_g1_20260603.json")
DEFAULT_G2_UNIFIED_JSON = Path("artifacts/monitoring/standard_v3_unified_quad_t6_native_g2_20260603.json")
DEFAULT_JSON_OUT = Path("artifacts/monitoring/standard_v31_t6_native_failure_analysis_20260603.json")
DEFAULT_MD_OUT = Path("docs/analysis/evidence/standard_v31_t6_native_failure_analysis_20260603.md")

PRESET_KEYS: tuple[str, ...] = ("standard", "candidate_standard_v3", "v31_d3", "v31_d6")
D6_PROFILE = get_phase_d_profile("D6")
_D3_LOW_ODDS = frozenset({"〜3.0", "3.0〜5.0"})
_D3_WEAK_EV = frozenset({"1.10-1.25"})

FUNNEL_STAGE_ORDER: tuple[str, ...] = (
    "all_candidates",
    "ev_threshold_pass",
    "after_low_odds_exclusion",
    "after_weak_ev_exclusion",
    "after_gate",
    "selector_adopted",
    "purchased",
)


class FailureAnalysisArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    purpose: str
    prohibition: list[str]
    g1_unified_json: str
    g2_unified_json: str
    g1_vs_g2_delta: dict[str, object]
    model_layer: dict[str, object]
    phases: dict[str, object]
    odds_drift: dict[str, object]
    funnel_d6: dict[str, object]
    classification: dict[str, object]
    next_step: dict[str, object]


@dataclass(frozen=True)
class PhaseContext:
    phase: T6NativePhase
    label: str
    window_to_path: dict[str, Path]
    unified_json: Path
    settlement_subdir: Path


def default_phase_contexts() -> tuple[PhaseContext, PhaseContext]:
    return (
        PhaseContext(
            phase="g1_short",
            label="G1-short (legacy pred_proba + t6 odds)",
            window_to_path=default_t6_native_oof_window_paths(mode="short"),
            unified_json=DEFAULT_G1_UNIFIED_JSON,
            settlement_subdir=DEFAULT_SETTLEMENT_DIR / "t6_native_g1",
        ),
        PhaseContext(
            phase="g2_full",
            label="G2-full (Layer1 t6-native pred_proba + t6 odds)",
            window_to_path=default_t6_native_oof_window_paths(mode="full"),
            unified_json=DEFAULT_G2_UNIFIED_JSON,
            settlement_subdir=DEFAULT_SETTLEMENT_DIR / "t6_native_g2",
        ),
    )


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _preset_row(doc: Mapping[str, object], key: str) -> dict[str, object] | None:
    for item in as_list(doc.get("presets")):
        row = as_dict(item)
        if str(row.get("key", "")) == key:
            return row
    return None


def _safe_roc_auc(y_true: pd.Series, y_score: pd.Series) -> float | None:
    if y_true.nunique() < 2:
        return None
    try:
        return float(roc_auc_score(y_true, y_score))
    except ValueError:
        return None


def _load_t6_oof_pool(window_to_path: dict[str, Path]) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for window_key, path in window_to_path.items():
        df = _load_oof_predictions(path)
        if df.empty:
            continue
        tagged = df.copy()
        tagged["window"] = window_key
        frames.append(tagged)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def compute_t6_model_metrics_bundle(*, window_to_path: dict[str, Path]) -> dict[str, object]:
    """t6 OOF から Layer1 モデル性能 (指南書 §5.5) を算出する."""
    oof = _load_t6_oof_pool(window_to_path)
    if oof.empty:
        return {"available": False, "reason": "oof_empty"}

    windows: list[dict[str, object]] = []
    calibration_rows: list[dict[str, object]] = []
    for window_label, group in oof.groupby("window", observed=True):
        y_win = pd.to_numeric(group["target_win"], errors="coerce").fillna(0).astype(int)
        y_show = pd.to_numeric(group["target_show"], errors="coerce").fillna(0).astype(int)
        proba = pd.to_numeric(group["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        win_auc = _safe_roc_auc(y_win, proba)
        show_auc = _safe_roc_auc(y_show, proba)
        ll = float(log_loss(y_win, proba))
        brier = float(brier_score_loss(y_win, proba))
        pr_auc = None
        if y_win.nunique() >= 2:
            pr_auc = float(average_precision_score(y_win, proba))
        windows.append(
            {
                "window": str(window_label),
                "n_rows": len(group),
                "win_auc": win_auc,
                "show_auc": show_auc,
                "pr_auc": pr_auc,
                "log_loss": ll,
                "brier_score": brier,
            }
        )
        if y_win.nunique() >= 2 and len(proba) >= CALIBRATION_BINS * 5:
            fraction_pos, mean_pred = calibration_curve(
                y_win,
                proba,
                n_bins=CALIBRATION_BINS,
                strategy="quantile",
            )
            for idx, (actual, predicted) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1):
                calibration_rows.append(
                    {
                        "window": str(window_label),
                        "bin": idx,
                        "mean_pred": float(predicted),
                        "actual_rate": float(actual),
                    }
                )

    combined_y = pd.to_numeric(oof["target_win"], errors="coerce").fillna(0).astype(int)
    combined_p = pd.to_numeric(oof["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    aggregate = {
        "n_rows": len(oof),
        "win_auc": _safe_roc_auc(combined_y, combined_p),
        "show_auc": _safe_roc_auc(
            pd.to_numeric(oof["target_show"], errors="coerce").fillna(0).astype(int),
            combined_p,
        ),
        "pr_auc": float(average_precision_score(combined_y, combined_p)) if combined_y.nunique() >= 2 else None,
        "log_loss": float(log_loss(combined_y, combined_p)),
        "brier_score": float(brier_score_loss(combined_y, combined_p)),
    }
    ece = _compute_ece_from_calibration_bins(calibration_rows)
    oof_paths = tuple(window_to_path.values())
    ranking = compute_oof_ranking_metrics(oof_paths=oof_paths)
    race_wise = compute_race_wise_auc_metrics(window_to_path=window_to_path)
    return {
        "available": True,
        "source_paths": [str(p) for p in oof_paths if p.is_file()],
        "aggregate": aggregate,
        "ece": ece,
        "windows": windows,
        "calibration_bins": calibration_rows,
        "oof_ranking": ranking,
        "race_wise_auc": race_wise,
    }


def build_g1_vs_g2_delta(
    *,
    g1_unified: Mapping[str, object],
    g2_unified: Mapping[str, object],
) -> dict[str, object]:
    """統合 BT JSON から G1→G2 の ROI 差分を抽出する."""
    rows: list[dict[str, object]] = []
    for key in PRESET_KEYS:
        g1 = _preset_row(g1_unified, key)
        g2 = _preset_row(g2_unified, key)
        g1_roi = as_float(g1.get("roi")) if g1 else None
        g2_roi = as_float(g2.get("roi")) if g2 else None
        delta = (g2_roi - g1_roi) if g1_roi is not None and g2_roi is not None else None
        rows.append(
            {
                "preset_key": key,
                "g1_roi_pct": g1_roi * 100.0 if g1_roi is not None else None,
                "g2_roi_pct": g2_roi * 100.0 if g2_roi is not None else None,
                "delta_roi_pct_points": delta * 100.0 if delta is not None else None,
                "g1_purchase_rate_pct": as_float(g1.get("purchase_rate")) * 100.0 if g1 else None,
                "g2_purchase_rate_pct": as_float(g2.get("purchase_rate")) * 100.0 if g2 else None,
            }
        )
    d6_g1_row = _preset_row(g1_unified, "v31_d6")
    d6_g2_row = _preset_row(g2_unified, "v31_d6")
    std_g2_row = _preset_row(g2_unified, "standard")
    d6_g1 = as_float(d6_g1_row.get("roi")) if d6_g1_row else None
    d6_g2 = as_float(d6_g2_row.get("roi")) if d6_g2_row else None
    std_g2 = as_float(std_g2_row.get("roi")) if std_g2_row else None
    return {
        "presets": rows,
        "d6_g1_roi_pct": d6_g1 * 100.0 if d6_g1 is not None else None,
        "d6_g2_roi_pct": d6_g2 * 100.0 if d6_g2 is not None else None,
        "d6_delta_pct_points": (d6_g2 - d6_g1) * 100.0 if d6_g1 is not None and d6_g2 is not None else None,
        "g2_winner_by_roi": as_dict(g2_unified.get("comparison")).get("winner_by_roi"),
        "g2_standard_roi_pct": std_g2 * 100.0 if std_g2 is not None else None,
        "interpretation": (
            "G2-full で D6 の legacy 時代の相対優位が消失し standard が相対1位になった。"
            if d6_g1 is not None and d6_g2 is not None and std_g2 is not None and d6_g1 > std_g2 and std_g2 > d6_g2
            else "G1→G2 で preset 間の順位が入れ替わっている。"
        ),
    }


def _settle_tickets_virtual(
    *,
    tickets: Sequence[PredictionTicket],
    race_id: str,
    race_date: str,
    race_df: pd.DataFrame,
    supplement_rows: list[PayoutRow] | None,
) -> pd.DataFrame:
    if not tickets:
        return pd.DataFrame()
    rows = _ticket_rows_from_settled_race(
        race_id=race_id,
        race_date=race_date,
        tickets=list(tickets),
        race_df=race_df,
        supplement_payout_rows=supplement_rows,
    )
    enriched: list[dict[str, object]] = []
    for row, ticket in zip(rows, tickets, strict=True):
        enriched.append(
            {
                **row,
                "expected_return_index": float(ticket.expected_return_index),
                "implied_odds": _implied_odds(ticket),
                "ev_band": assign_ev_band(float(ticket.expected_return_index)),
                "odds_band": _assign_odds_band(_implied_odds(ticket)),
                "ticket_key": format_ticket_key(ticket),
                "race_ticket_key": format_race_ticket_key(race_id, ticket),
            }
        )
    return pd.DataFrame(enriched) if enriched else pd.DataFrame()


def _roi_summary(df: pd.DataFrame) -> dict[str, object]:
    if df.empty:
        return {"available": False, "n_bets": 0, "recovery_rate_pct": None, "roi": None, "total_profit": 0}
    summary = _summarize_simulation_tickets(df)
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "total_bet": int(summary["total_bet"]),
        "total_return": int(summary["total_return"]),
        "total_profit": int(summary["total_profit"]),
        "recovery_rate_pct": float(summary["roi"] * 100.0),
        "roi": float(summary["roi"]),
        "hit_rate": float(summary["hit_rate"]),
    }


def _filter_low_odds(tickets: list[PredictionTicket]) -> tuple[list[PredictionTicket], list[PredictionTicket]]:
    kept: list[PredictionTicket] = []
    excluded: list[PredictionTicket] = []
    for ticket in tickets:
        band = _assign_odds_band(_implied_odds(ticket))
        if band in _D3_LOW_ODDS:
            excluded.append(ticket)
        else:
            kept.append(ticket)
    return kept, excluded


def _filter_weak_ev(tickets: list[PredictionTicket]) -> tuple[list[PredictionTicket], list[PredictionTicket]]:
    kept: list[PredictionTicket] = []
    excluded: list[PredictionTicket] = []
    for ticket in tickets:
        band = assign_ev_band(float(ticket.expected_return_index))
        if band in _D3_WEAK_EV:
            excluded.append(ticket)
        else:
            kept.append(ticket)
    return kept, excluded


def _ticket_key(ticket: PredictionTicket) -> tuple[str, int, int, int]:
    return (
        str(ticket.bet_type),
        int(ticket.horse_number),
        int(ticket.horse_number_2 or 0),
        int(ticket.horse_number_3 or 0),
    )


def format_ticket_key(ticket: PredictionTicket) -> str:
    """PredictionTicket の D6 funnel / J3 突合用キー文字列."""
    key = _ticket_key(ticket)
    return f"{key[0]}|{key[1]}|{key[2]}|{key[3]}"


def format_race_ticket_key(race_id: str, ticket: PredictionTicket) -> str:
    """race 単位の ticket 突合用キー (N2 overlay マッチング)."""
    return f"{race_id}|{format_ticket_key(ticket)}"


def _build_n1_funnel_diagnostics(
    *,
    remaining_frames: dict[str, list[pd.DataFrame]],
    excluded_frames: dict[str, list[pd.DataFrame]],
) -> dict[str, object]:
    """N1 向け funnel 拡張診断 (窓別 excluded · 券種別 purchased · レース購入率)."""
    stage_rows: list[dict[str, object]] = []
    window_stage_rows: list[dict[str, object]] = []

    def _stage_metrics(summary: dict[str, object]) -> dict[str, object]:
        return {
            "n": as_int(summary.get("n_bets"), default=0),
            "stake": as_int(summary.get("total_bet"), default=0),
            "payout": as_int(summary.get("total_return"), default=0),
            "roi_pct": as_float(summary.get("recovery_rate_pct")),
        }

    for stage in FUNNEL_STAGE_ORDER:
        rem_all = pd.concat(remaining_frames[stage], ignore_index=True) if remaining_frames[stage] else pd.DataFrame()
        exc_all = pd.concat(excluded_frames[stage], ignore_index=True) if excluded_frames[stage] else pd.DataFrame()
        rem_summary = _roi_summary(rem_all)
        exc_summary = _roi_summary(exc_all)
        passed = _stage_metrics(rem_summary)
        excluded = _stage_metrics(exc_summary)
        passed_roi = as_float(passed["roi_pct"])
        excluded_roi = as_float(excluded["roi_pct"])
        inversion_pt = (excluded_roi - passed_roi) if passed_roi is not None and excluded_roi is not None else None
        passed_n = as_int(passed["n"], default=0)
        excluded_n = as_int(excluded["n"], default=0)
        stage_rows.append(
            {
                "stage_name": stage,
                "passed_n": passed_n,
                "passed_stake": passed["stake"],
                "passed_payout": passed["payout"],
                "passed_roi_pct": passed_roi,
                "excluded_n": excluded_n,
                "excluded_stake": excluded["stake"],
                "excluded_payout": excluded["payout"],
                "excluded_roi_pct": excluded_roi,
                "inversion_pt": inversion_pt,
                "excluded_beats_passed": (
                    inversion_pt is not None and inversion_pt > 0.0 and passed_n > 0 and excluded_n > 0
                ),
            }
        )

        windows: set[str] = set()
        if not rem_all.empty and "window" in rem_all.columns:
            windows.update(str(v) for v in rem_all["window"].unique())
        if not exc_all.empty and "window" in exc_all.columns:
            windows.update(str(v) for v in exc_all["window"].unique())
        for wkey in sorted(windows):
            rem_w = rem_all[rem_all["window"] == wkey] if not rem_all.empty else pd.DataFrame()
            exc_w = exc_all[exc_all["window"] == wkey] if not exc_all.empty else pd.DataFrame()
            w_passed = _stage_metrics(_roi_summary(rem_w))
            w_excluded = _stage_metrics(_roi_summary(exc_w))
            w_passed_roi = as_float(w_passed["roi_pct"])
            w_excluded_roi = as_float(w_excluded["roi_pct"])
            w_inversion = (
                (w_excluded_roi - w_passed_roi) if w_passed_roi is not None and w_excluded_roi is not None else None
            )
            window_stage_rows.append(
                {
                    "window": wkey,
                    "stage_name": stage,
                    "passed_roi_pct": w_passed_roi,
                    "excluded_roi_pct": w_excluded_roi,
                    "inversion_pt": w_inversion,
                    "passed_n": w_passed["n"],
                    "excluded_n": w_excluded["n"],
                }
            )

    purchased_rem = (
        pd.concat(remaining_frames["purchased"], ignore_index=True) if remaining_frames["purchased"] else pd.DataFrame()
    )
    bet_type_rows: list[dict[str, object]] = []
    total_stake = int(purchased_rem["bet_amount"].sum()) if not purchased_rem.empty else 0
    if not purchased_rem.empty and "bet_type" in purchased_rem.columns:
        for bet_type, grp in purchased_rem.groupby("bet_type", observed=True):
            summary = _roi_summary(grp)
            stake = int(grp["bet_amount"].sum())
            bet_type_rows.append(
                {
                    "bet_type": str(bet_type),
                    "n": as_int(summary.get("n_bets"), default=0),
                    "stake_share": (stake / total_stake) if total_stake > 0 else 0.0,
                    "stake": stake,
                    "roi_pct": as_float(summary.get("recovery_rate_pct")),
                }
            )
        bet_type_rows.sort(key=lambda row: -float(row.get("stake_share") or 0.0))

    all_rem = (
        pd.concat(remaining_frames["all_candidates"], ignore_index=True)
        if remaining_frames["all_candidates"]
        else pd.DataFrame()
    )
    total_races = int(all_rem["race_id"].nunique()) if not all_rem.empty and "race_id" in all_rem.columns else 0
    purchased_races = (
        int(purchased_rem["race_id"].nunique()) if not purchased_rem.empty and "race_id" in purchased_rem.columns else 0
    )
    purchase_rate = (purchased_races / total_races) if total_races > 0 else None

    purchased_stage = next((row for row in stage_rows if row["stage_name"] == "purchased"), {})
    selector_inversion = {
        "bought_roi_pct": purchased_stage.get("passed_roi_pct"),
        "skipped_roi_pct": purchased_stage.get("excluded_roi_pct"),
        "inversion_pt": purchased_stage.get("inversion_pt"),
        "skipped_beats_bought": bool(purchased_stage.get("excluded_beats_passed")),
    }

    return {
        "stage_rows": stage_rows,
        "window_stage_rows": window_stage_rows,
        "bet_type_purchased": bet_type_rows,
        "purchase_rate": purchase_rate,
        "purchased_race_count": purchased_races,
        "total_race_count": total_races,
        "selector_inversion": selector_inversion,
    }


def collect_d6_funnel_analysis(
    *,
    window_to_path: dict[str, Path],
    settlement_supplements: dict[str, Path] | None,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = 3000,
    include_n1_diagnostics: bool = False,
) -> dict[str, object]:
    """D6 プリセットの段階別 funnel (EV→低オッズ→弱EV→gate→selector→決済)."""
    profile = D6_PROFILE
    spec = build_v3_ablation_spec(profile=profile)
    base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    params = spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    ev_thresholds = _ev_threshold_eri(params)

    stage_totals: dict[str, dict[str, int]] = {stage: {"remaining": 0, "excluded": 0} for stage in FUNNEL_STAGE_ORDER}
    remaining_frames: dict[str, list[pd.DataFrame]] = {stage: [] for stage in FUNNEL_STAGE_ORDER}
    excluded_frames: dict[str, list[pd.DataFrame]] = {stage: [] for stage in FUNNEL_STAGE_ORDER}
    supplements = settlement_supplements or {}

    for window_key, pred_path in window_to_path.items():
        df = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

            supplement_rows = load_payout_supplement_csv(supplement_path)
        grouped = df.groupby("race_id", sort=False)
        for idx, (race_id, race_df) in enumerate(grouped):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            runners = _build_runners_for_race(race_df)
            if not runners:
                continue
            race_date_raw = race_df["race_date"].iloc[0]
            race_date = str(race_date_raw)[:10] if race_date_raw is not None else ""
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix="failure_analysis/D6",
                params=params,
            )

            def _append_stage(
                stage: str,
                rem: list[PredictionTicket],
                exc: list[PredictionTicket],
                *,
                race_id_value: str,
                race_date_value: str,
                race_df_value: pd.DataFrame,
                supplement_value: list[PayoutRow] | None,
                window_value: str,
            ) -> None:
                stage_totals[stage]["remaining"] += len(rem)
                stage_totals[stage]["excluded"] += len(exc)
                rem_df = _settle_tickets_virtual(
                    tickets=rem,
                    race_id=race_id_value,
                    race_date=race_date_value,
                    race_df=race_df_value,
                    supplement_rows=supplement_value,
                )
                exc_df = _settle_tickets_virtual(
                    tickets=exc,
                    race_id=race_id_value,
                    race_date=race_date_value,
                    race_df=race_df_value,
                    supplement_rows=supplement_value,
                )
                if not rem_df.empty:
                    rem_df["window"] = window_value
                    remaining_frames[stage].append(rem_df)
                if not exc_df.empty:
                    exc_df["window"] = window_value
                    excluded_frames[stage].append(exc_df)

            append_kwargs = {
                "race_id_value": str(race_id),
                "race_date_value": race_date,
                "race_df_value": race_df,
                "supplement_value": supplement_rows,
                "window_value": window_key,
            }

            _append_stage("all_candidates", candidates, [], **append_kwargs)

            below_ev = [t for t in candidates if t.expected_return_index < ev_thresholds[t.bet_type]]
            ev_pass = [t for t in candidates if t.expected_return_index >= ev_thresholds[t.bet_type]]
            _append_stage("ev_threshold_pass", ev_pass, below_ev, **append_kwargs)

            after_odds, exc_odds = _filter_low_odds(ev_pass)
            _append_stage("after_low_odds_exclusion", after_odds, exc_odds, **append_kwargs)

            after_ev, exc_ev = _filter_weak_ev(after_odds)
            _append_stage("after_weak_ev_exclusion", after_ev, exc_ev, **append_kwargs)

            selected = _select_filtered_tickets(executable=after_ev, params=params, spec=spec)
            selected_keys = {_ticket_key(t) for t in (selected.tickets or [])}
            gate_failed = [t for t in after_ev if _ticket_key(t) not in selected_keys]
            if selected.tickets:
                _append_stage("after_gate", list(selected.tickets), gate_failed, **append_kwargs)
                _append_stage("selector_adopted", list(selected.tickets), gate_failed, **append_kwargs)
            else:
                _append_stage("after_gate", [], after_ev, **append_kwargs)
                _append_stage("selector_adopted", [], after_ev, **append_kwargs)

            final = _finalize_selected_like_pipeline(
                selected=selected,
                candidates=candidates,
                params=params,
                spec=spec,
                ev_thresholds=ev_thresholds,
            )
            if final.tickets:
                purchased_keys = {_ticket_key(t) for t in final.tickets}
                selector_only = [t for t in (selected.tickets or []) if _ticket_key(t) not in purchased_keys]
                _append_stage("purchased", list(final.tickets), selector_only, **append_kwargs)
            else:
                _append_stage("purchased", [], list(selected.tickets or []), **append_kwargs)

    stages: list[dict[str, object]] = []
    by_window: dict[str, list[dict[str, object]]] = {}
    for stage in FUNNEL_STAGE_ORDER:
        rem_all = pd.concat(remaining_frames[stage], ignore_index=True) if remaining_frames[stage] else pd.DataFrame()
        exc_all = pd.concat(excluded_frames[stage], ignore_index=True) if excluded_frames[stage] else pd.DataFrame()
        stages.append(
            {
                "stage": stage,
                "n_remaining": stage_totals[stage]["remaining"],
                "n_excluded": stage_totals[stage]["excluded"],
                "remaining_virtual": _roi_summary(rem_all),
                "excluded_virtual": _roi_summary(exc_all),
            }
        )
        if not rem_all.empty and "window" in rem_all.columns:
            for wkey, grp in rem_all.groupby("window", observed=True):
                by_window.setdefault(str(wkey), []).append(
                    {
                        "stage": stage,
                        "remaining_virtual": _roi_summary(grp),
                        "n_remaining": len(grp),
                    }
                )

    purchased_roi = stages[-1]["remaining_virtual"] if stages else {}
    result: dict[str, object] = {
        "profile_id": "D6",
        "stages": stages,
        "by_window": by_window,
        "final_purchased_roi": purchased_roi,
    }
    if include_n1_diagnostics:
        purchased_rem = (
            pd.concat(remaining_frames["purchased"], ignore_index=True)
            if remaining_frames["purchased"]
            else pd.DataFrame()
        )
        after_gate_rem = (
            pd.concat(remaining_frames["after_gate"], ignore_index=True)
            if remaining_frames["after_gate"]
            else pd.DataFrame()
        )
        result["n1_diagnostics"] = _build_n1_funnel_diagnostics(
            remaining_frames=remaining_frames,
            excluded_frames=excluded_frames,
        )
        result["n1_internal_frames"] = {
            "purchased": purchased_rem,
            "after_gate": after_gate_rem,
        }
    return result


def compute_odds_drift_analysis(*, window_to_path: dict[str, Path]) -> dict[str, object]:
    """pre_race_odds_t6 と settlement_odds の乖離・帯 migration を分析する."""
    frames: list[pd.DataFrame] = []
    for window_key, path in window_to_path.items():
        raw = pd.read_csv(path)
        if PRE_RACE_ODDS_T6_COLUMN not in raw.columns or SETTLEMENT_ODDS_COLUMN not in raw.columns:
            continue
        work = raw[[PRE_RACE_ODDS_T6_COLUMN, SETTLEMENT_ODDS_COLUMN, "target_win", "win_payout"]].copy()
        work["window"] = window_key
        frames.append(work)
    if not frames:
        return {"available": False, "reason": "missing_odds_columns"}

    pool = pd.concat(frames, ignore_index=True)
    t6 = pd.to_numeric(pool[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    settle = pd.to_numeric(pool[SETTLEMENT_ODDS_COLUMN], errors="coerce")
    valid = (t6 > 0) & (settle > 0)
    pool = pool.loc[valid].copy()
    pool["t6_odds"] = t6[valid].astype(float)
    pool["settlement_odds"] = settle[valid].astype(float)
    pool["odds_ratio_settle_over_t6"] = pool["settlement_odds"] / pool["t6_odds"]
    pool["t6_band"] = pool["t6_odds"].map(lambda v: _assign_odds_band(float(v)))
    pool["settle_band"] = pool["settlement_odds"].map(lambda v: _assign_odds_band(float(v)))
    pool["is_hit"] = pd.to_numeric(pool["target_win"], errors="coerce").fillna(0).astype(int)

    ratio_stats = {
        "mean": float(pool["odds_ratio_settle_over_t6"].mean()),
        "median": float(pool["odds_ratio_settle_over_t6"].median()),
        "p10": float(pool["odds_ratio_settle_over_t6"].quantile(0.10)),
        "p90": float(pool["odds_ratio_settle_over_t6"].quantile(0.90)),
        "n_rows": len(pool),
    }

    migration: list[dict[str, object]] = []
    for t6_band, grp in pool.groupby("t6_band", observed=True):
        for settle_band, sub in grp.groupby("settle_band", observed=True):
            if t6_band == settle_band:
                continue
            migration.append(
                {
                    "t6_band": str(t6_band),
                    "settle_band": str(settle_band),
                    "n_rows": len(sub),
                    "share_pct": float(len(sub) / len(pool) * 100.0),
                }
            )
    migration.sort(key=lambda row: as_int(row.get("n_rows")), reverse=True)

    hit_pool = pool[pool["is_hit"] == 1]
    miss_pool = pool[pool["is_hit"] == 0]
    return {
        "available": True,
        "ratio_stats": ratio_stats,
        "band_migration_top": migration[:15],
        "hit_vs_miss_ratio": {
            "hit_mean_ratio": float(hit_pool["odds_ratio_settle_over_t6"].mean()) if not hit_pool.empty else None,
            "miss_mean_ratio": float(miss_pool["odds_ratio_settle_over_t6"].mean()) if not miss_pool.empty else None,
            "n_hit_rows": len(hit_pool),
            "n_miss_rows": len(miss_pool),
        },
        "by_window": _odds_drift_by_window(pool),
    }


def _odds_drift_by_window(pool: pd.DataFrame) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for window_key, grp in pool.groupby("window", observed=True):
        rows.append(
            {
                "window": str(window_key),
                "mean_ratio": float(grp["odds_ratio_settle_over_t6"].mean()),
                "median_ratio": float(grp["odds_ratio_settle_over_t6"].median()),
                "n_rows": len(grp),
            }
        )
    return rows


def _analyze_phase_presets(
    *,
    ctx: PhaseContext,
    cfg: LongtermRunConfig,
) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=ctx.window_to_path,
        settlement_dir=ctx.settlement_subdir,
        export_missing=False,
    )
    collection = collect_unified_quad_run(
        window_to_path=ctx.window_to_path,
        params_toml=cfg.params_toml,
        settlement_supplements=supplements,
        config=cfg,
    )
    unified_doc = _load_json(ctx.unified_json) if ctx.unified_json.is_file() else {}

    presets_out: dict[str, object] = {}
    for slot in UNIFIED_PRESET_SLOTS:
        preset_json = _preset_row(unified_doc, slot.key) or {}
        guide = as_dict(collection.preset_guide_analysis.get(slot.key))
        skip_block = as_dict(collection.skip_metrics.get(slot.key))
        by_window: dict[str, object] = {}
        if isinstance(preset_json.get("by_window"), dict):
            by_window = as_dict(preset_json.get("by_window"))
        presets_out[slot.key] = {
            "label": slot.label,
            "summary": {
                "roi_pct": as_float(preset_json.get("roi")) * 100.0 if preset_json.get("roi") is not None else None,
                "purchase_rate_pct": as_float(preset_json.get("purchase_rate")) * 100.0
                if preset_json.get("purchase_rate") is not None
                else None,
                "total_profit": preset_json.get("total_profit"),
                "n_bets": preset_json.get("n_bets"),
            },
            "bet_type_from_unified": _bet_type_rows_from_unified(unified_doc, slot.key),
            "ev_band_purchased": guide.get("ev_band_purchased"),
            "odds_band_purchased": guide.get("odds_band_purchased"),
            "ev_band_skipped_executable": guide.get("ev_band_skipped_executable"),
            "skip_metrics": skip_block,
            "by_window": by_window,
        }

    return {
        "phase": ctx.phase,
        "label": ctx.label,
        "oof_paths": {k: str(v) for k, v in ctx.window_to_path.items()},
        "model_metrics": compute_t6_model_metrics_bundle(window_to_path=ctx.window_to_path),
        "odds_drift": compute_odds_drift_analysis(window_to_path=ctx.window_to_path),
        "presets": presets_out,
    }


def _bet_type_rows_from_unified(unified_doc: Mapping[str, object], preset_key: str) -> list[dict[str, object]]:
    comparison = as_dict(unified_doc.get("comparison"))
    rows: list[dict[str, object]] = []
    for item in as_list(comparison.get("by_bet_type")):
        row = as_dict(item)
        preset_row = as_dict(row.get(preset_key))
        if preset_row:
            rows.append(preset_row)
    return rows


def classify_d6_failure(
    *,
    g1_vs_g2: Mapping[str, object],
    model_layer: Mapping[str, object],
    g2_phase: Mapping[str, object],
    funnel_d6: Mapping[str, object],
    odds_drift_g2: Mapping[str, object],
) -> dict[str, object]:
    """D6 不合格の主因を model / EV / odds / bet_type / gate / selector に分類する."""
    scores: dict[FailureCause, float] = {
        "model": 0.0,
        "ev_calibration": 0.0,
        "odds_drift": 0.0,
        "bet_type": 0.0,
        "gate": 0.0,
        "selector": 0.0,
    }
    evidence: dict[str, list[str]] = {k: [] for k in scores}

    g1_metrics = as_dict(model_layer.get("g1_short"))
    g2_metrics = as_dict(model_layer.get("g2_full"))
    g1_agg = as_dict(g1_metrics.get("aggregate"))
    g2_agg = as_dict(g2_metrics.get("aggregate"))
    g1_auc = as_float(g1_agg.get("win_auc"), default=0.0)
    g2_auc = as_float(g2_agg.get("win_auc"), default=0.0)
    auc_delta = g2_auc - g1_auc
    if auc_delta <= -0.01 or g2_auc < 0.68:
        scores["model"] += 2.0 if auc_delta <= -0.02 else 1.0
        evidence["model"].append(f"G2 win_auc={g2_auc:.4f} (G1={g1_auc:.4f}, Δ={auc_delta:+.4f})")

    d6_delta = as_float(g1_vs_g2.get("d6_delta_pct_points"), default=0.0)
    if d6_delta <= -15.0:
        scores["model"] += 0.5
        evidence["model"].append(f"D6 ROI が G1→G2 で {d6_delta:.1f}pt 悪化")

    d6_preset = as_dict(as_dict(g2_phase.get("presets")).get("v31_d6"))
    skip = as_dict(d6_preset.get("skip_metrics"))
    virtual = as_dict(skip.get("virtual_skipped_executable"))
    purchased_roi = as_float(as_dict(d6_preset.get("summary")).get("roi_pct"), default=0.0)
    skipped_roi = as_float(virtual.get("recovery_rate_pct"), default=0.0)
    if virtual.get("available") and skipped_roi > purchased_roi + 5.0:
        scores["selector"] += 2.0
        evidence["selector"].append(f"見送り仮想回収 {skipped_roi:.1f}% > 購入群 {purchased_roi:.1f}%")

    ev_bands = as_list(d6_preset.get("ev_band_purchased"))
    high_ev_bad = any(
        str(as_dict(b).get("band", "")) in {"1.25+", "1.10-1.25"}
        and as_float(as_dict(b).get("recovery_rate_pct"), default=100.0) < 85.0
        for b in ev_bands
        if isinstance(b, dict)
    )
    if high_ev_bad:
        scores["ev_calibration"] += 1.5
        evidence["ev_calibration"].append("高 ERI 帯の購入群 ROI が期待に対し低い")

    ratio_stats = as_dict(odds_drift_g2.get("ratio_stats"))
    median_ratio = as_float(ratio_stats.get("median"), default=1.0)
    if abs(median_ratio - 1.0) >= 0.05:
        scores["odds_drift"] += 1.5
        evidence["odds_drift"].append(f"settlement/t6 中央値={median_ratio:.3f} (5%超の系統 bias)")
    migration = as_list(odds_drift_g2.get("band_migration_top"))
    if migration and as_float(as_dict(migration[0]).get("share_pct"), default=0.0) >= 3.0:
        scores["odds_drift"] += 0.5
        top = as_dict(migration[0])
        evidence["odds_drift"].append(
            f"帯 migration 最大: t6={top.get('t6_band')} → settle={top.get('settle_band')} "
            f"({as_float(top.get('share_pct')):.1f}%)"
        )

    bet_types = as_list(d6_preset.get("bet_type_from_unified"))
    exacta = next((as_dict(b) for b in bet_types if as_dict(b).get("bet_type") == "exacta"), {})
    wide = next((as_dict(b) for b in bet_types if as_dict(b).get("bet_type") == "wide"), {})
    exacta_roi = as_float(exacta.get("recovery_rate_pct"), default=100.0)
    if exacta_roi < 70.0:
        scores["bet_type"] += 1.0
        evidence["bet_type"].append(f"馬単 ROI {exacta_roi:.1f}% (legacy ドライバー仮説が t6-native で不成立)")
    wide_roi = as_float(wide.get("recovery_rate_pct"), default=100.0)
    wide_share = as_float(wide.get("share_of_bets"), default=0.0)
    if wide_share >= 0.5 and wide_roi < 75.0:
        scores["bet_type"] += 1.0
        evidence["bet_type"].append(f"ワイドが購入の {wide_share * 100:.0f}% を占め ROI {wide_roi:.1f}%")

    stages = as_list(funnel_d6.get("stages"))
    for stage_obj in stages:
        if not isinstance(stage_obj, dict):
            continue
        stage_row = as_dict(stage_obj)
        stage = str(stage_row.get("stage", ""))
        exc = as_dict(stage_row.get("excluded_virtual"))
        rem = as_dict(stage_row.get("remaining_virtual"))
        exc_roi = as_float(exc.get("recovery_rate_pct"), default=0.0)
        rem_roi = as_float(rem.get("recovery_rate_pct"), default=0.0)
        if exc.get("available") and rem.get("available") and exc_roi > rem_roi + 8.0:
            if stage in {"after_low_odds_exclusion", "after_weak_ev_exclusion"}:
                scores["ev_calibration"] += 1.0
                evidence["ev_calibration"].append(f"{stage}: 除外群 {exc_roi:.1f}% > 残存群 {rem_roi:.1f}%")
            if stage == "after_gate":
                scores["gate"] += 1.5
                evidence["gate"].append(f"gate 除外群 {exc_roi:.1f}% > 通過群 {rem_roi:.1f}%")

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    primary_cause = ranked[0][0] if ranked and ranked[0][1] > 0 else "ev_calibration"
    branch_map: dict[FailureCause, FailureBranch] = {
        "model": "A",
        "ev_calibration": "B",
        "bet_type": "C",
        "gate": "D",
        "selector": "E",
        "odds_drift": "B",
    }
    return {
        "scores": scores,
        "evidence": evidence,
        "primary_cause": primary_cause,
        "secondary_causes": [cause for cause, score in ranked[1:3] if score > 0],
        "recommended_branch": branch_map.get(primary_cause, "B"),
        "verdict": (f"D6 不合格の主因は **{primary_cause}** と判定する。 D6_t6 再設計前に当該層の修正が必要である。"),
        "prohibition": [
            "D6_t6 再設計",
            "即チューニング",
            "adoption 更新",
            "freeze / shadow run / 本番投入",
        ],
    }


def build_failure_analysis_artifact(
    *,
    g1_unified_json: Path = DEFAULT_G1_UNIFIED_JSON,
    g2_unified_json: Path = DEFAULT_G2_UNIFIED_JSON,
    cfg: LongtermRunConfig | None = None,
    skip_collection: bool = False,
) -> FailureAnalysisArtifact:
    """Phase H 分解分析 artifact を構築する."""
    run_cfg = cfg or LongtermRunConfig(
        params_toml=DEFAULT_PARAMS_TOML,
        normalize_budget_jpy=3000,
        max_races_per_window=0,
    )
    g1_doc = _load_json(g1_unified_json)
    g2_doc = _load_json(g2_unified_json)
    g1_ctx, g2_ctx = default_phase_contexts()

    g1_vs_g2 = build_g1_vs_g2_delta(g1_unified=g1_doc, g2_unified=g2_doc)
    model_layer = {
        "g1_short": compute_t6_model_metrics_bundle(window_to_path=g1_ctx.window_to_path),
        "g2_full": compute_t6_model_metrics_bundle(window_to_path=g2_ctx.window_to_path),
        "delta": _model_delta(
            compute_t6_model_metrics_bundle(window_to_path=g1_ctx.window_to_path),
            compute_t6_model_metrics_bundle(window_to_path=g2_ctx.window_to_path),
        ),
    }

    phases: dict[str, object] = {}
    funnel: dict[str, object] = {}
    if not skip_collection:
        logger.info("Phase H: G1-short preset 分析開始")
        phases["g1_short"] = _analyze_phase_presets(ctx=g1_ctx, cfg=run_cfg)
        logger.info("Phase H: G2-full preset 分析開始")
        phases["g2_full"] = _analyze_phase_presets(ctx=g2_ctx, cfg=run_cfg)
        logger.info("Phase H: D6 funnel 分析開始 (G2-full)")
        g2_supplements = resolve_settlement_supplements(
            window_to_path=g2_ctx.window_to_path,
            settlement_dir=g2_ctx.settlement_subdir,
            export_missing=False,
        )
        funnel["g2_full_d6"] = collect_d6_funnel_analysis(
            window_to_path=g2_ctx.window_to_path,
            settlement_supplements=g2_supplements,
            max_races_per_window=run_cfg.max_races_per_window,
            normalize_budget_jpy=run_cfg.normalize_budget_jpy,
        )
    else:
        phases["g1_short"] = {"skipped": True}
        phases["g2_full"] = {"skipped": True}
        funnel["g2_full_d6"] = {"skipped": True}

    odds_drift = {
        "g1_short": compute_odds_drift_analysis(window_to_path=g1_ctx.window_to_path),
        "g2_full": compute_odds_drift_analysis(window_to_path=g2_ctx.window_to_path),
    }
    classification = classify_d6_failure(
        g1_vs_g2=g1_vs_g2,
        model_layer=model_layer,
        g2_phase=as_dict(phases.get("g2_full")),
        funnel_d6=as_dict(funnel.get("g2_full_d6")),
        odds_drift_g2=as_dict(odds_drift.get("g2_full")),
    )
    branch = str(classification.get("recommended_branch", "B"))
    next_step = {
        "branch": branch,
        "action": _branch_action(branch),
        "blocked_until": "failure_analysis 分類完了後も D6_t6 / チューニングは禁止",
    }
    prohibition_raw = classification.get("prohibition", [])
    prohibition = [str(item) for item in as_list(prohibition_raw)]
    return cast(
        FailureAnalysisArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "purpose": (
                "t6-native full OOF において legacy v3.1 D6/D3 の優位が消失した理由を"
                " モデル・EV・オッズドリフト・券種・funnel・窓別に分解する"
            ),
            "prohibition": prohibition,
            "g1_unified_json": str(g1_unified_json),
            "g2_unified_json": str(g2_unified_json),
            "g1_vs_g2_delta": g1_vs_g2,
            "model_layer": model_layer,
            "phases": phases,
            "odds_drift": odds_drift,
            "funnel_d6": funnel,
            "classification": classification,
            "next_step": next_step,
        },
    )


def _model_delta(g1: Mapping[str, object], g2: Mapping[str, object]) -> dict[str, object]:
    g1_agg = as_dict(g1.get("aggregate"))
    g2_agg = as_dict(g2.get("aggregate"))
    keys = ("win_auc", "pr_auc", "log_loss", "brier_score")
    delta: dict[str, float | None] = {}
    for key in keys:
        v1 = g1_agg.get(key)
        v2 = g2_agg.get(key)
        if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
            delta[key] = float(v2) - float(v1)
        else:
            delta[key] = None
    g1_ece = as_dict(g1.get("ece"))
    g2_ece = as_dict(g2.get("ece"))
    e1 = g1_ece.get("ece")
    e2 = g2_ece.get("ece")
    delta["ece"] = float(e2) - float(e1) if isinstance(e1, (int, float)) and isinstance(e2, (int, float)) else None
    g1_rw = as_dict(g1.get("race_wise_auc"))
    g2_rw = as_dict(g2.get("race_wise_auc"))
    rw1 = g1_rw.get("race_wise_auc_mean")
    rw2 = g2_rw.get("race_wise_auc_mean")
    delta["race_wise_auc_mean"] = (
        float(rw2) - float(rw1) if isinstance(rw1, (int, float)) and isinstance(rw2, (int, float)) else None
    )
    return cast(dict[str, object], delta)


def _branch_action(branch: str) -> str:
    actions = {
        "A": "Layer1 t6 モデル再設計 (戦略チューニングは後回し)",
        "B": "EV calibration / t6→settlement odds 補正 / EV 帯再スケーリング",
        "C": "券種ポートフォリオ再設計 (馬単ドライバー仮説の再評価)",
        "D": "gate 再設計 (EV・モデル層通過後)",
        "E": "selector / gate 選抜方向の見直し (見送り群の方が高回収)",
    }
    return actions.get(branch, actions["B"])


def save_failure_analysis_artifact(artifact: FailureAnalysisArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_failure_analysis_markdown(artifact: FailureAnalysisArtifact) -> str:
    """分解分析 MD 正本を生成する."""
    lines: list[str] = [
        "# standard v3.1 t6-native failure analysis (Phase H)",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- approach: `{artifact.get('approach', '')}` / `{artifact.get('approach_version', '')}`",
        "",
        "## 目的",
        "",
        str(artifact.get("purpose", "")),
        "",
        "## 現時点の判定 (入力)",
        "",
        "| 対象 | 判定 |",
        "| --- | --- |",
        "| legacy v3.1 D6 | 採用根拠として失効 |",
        "| G1-short D6 | conditional 評価でも不合格 |",
        "| G2-full D6 | 本判定不合格 |",
        "| G2-full standard | 4 preset 中トップだが ROI ~75% で実用不可 |",
        "",
        "## 1. G1 vs G2 差分",
        "",
    ]
    g1g2 = as_dict(artifact.get("g1_vs_g2_delta"))
    lines.append("| preset | G1 ROI | G2 ROI | Δ (pt) |")
    lines.append("| --- | ---: | ---: | ---: |")
    for row in as_list(g1g2.get("presets")):
        r = as_dict(row)
        lines.append(
            f"| {r.get('preset_key')} | "
            f"{_fmt_pct(r.get('g1_roi_pct'))} | {_fmt_pct(r.get('g2_roi_pct'))} | "
            f"{_fmt_delta(r.get('delta_roi_pct_points'))} |"
        )
    lines.extend(
        [
            "",
            f"- D6: G1 {_fmt_pct(g1g2.get('d6_g1_roi_pct'))} → G2 {_fmt_pct(g1g2.get('d6_g2_roi_pct'))} "
            f"({_fmt_delta(g1g2.get('d6_delta_pct_points'))} pt)",
            f"- G2 winner: `{g1g2.get('g2_winner_by_roi')}`",
            "",
            "## 2. モデル性能差分 (Layer1 t6 再生成の影響)",
            "",
        ]
    )
    model = as_dict(artifact.get("model_layer"))
    delta = as_dict(model.get("delta"))
    lines.append("| 指標 | G1→G2 Δ |")
    lines.append("| --- | ---: |")
    for key, label in (
        ("win_auc", "AUC-ROC"),
        ("pr_auc", "PR-AUC"),
        ("log_loss", "Log Loss"),
        ("brier_score", "Brier"),
        ("ece", "ECE"),
        ("race_wise_auc_mean", "Race-wise AUC"),
    ):
        val = delta.get(key)
        lines.append(f"| {label} | {_fmt_float(val)} |")
    for phase_key, title in (("g1_short", "G1-short"), ("g2_full", "G2-full")):
        pm = as_dict(model.get(phase_key))
        ranking = as_dict(pm.get("oof_ranking"))
        lines.extend(
            [
                "",
                f"### {title} ランキング指標",
                "",
                f"- Top1 勝率: {_fmt_pct(ranking.get('top1_win_rate'))}",
                f"- Top2 内勝率: {_fmt_pct(ranking.get('top2_in_win_rate'))}",
                f"- Top3 内勝率: {_fmt_pct(ranking.get('top3_in_win_rate'))}",
                f"- NDCG@3: {_fmt_float(ranking.get('ndcg_at_3_mean'))}",
                f"- NDCG@5: {_fmt_float(ranking.get('ndcg_at_5_mean'))}",
            ]
        )

    lines.extend(["", "## 3-5. EV / ERI / オッズ帯別 ROI (G2-full)", ""])
    g2_phase = as_dict(as_dict(artifact.get("phases")).get("g2_full"))
    g2_presets = as_dict(g2_phase.get("presets"))
    for preset_key in PRESET_KEYS:
        block = as_dict(g2_presets.get(preset_key))
        if not block:
            continue
        lines.append(f"### {block.get('label', preset_key)}")
        lines.append("")
        lines.append("**ERI 帯 (購入群)**")
        lines.append("")
        lines.append("| 帯 | n | ROI | 純利益 |")
        lines.append("| --- | ---: | ---: | ---: |")
        for band_row in as_list(block.get("ev_band_purchased")):
            b = as_dict(band_row)
            lines.append(
                f"| {b.get('band')} | {b.get('n_bets')} | {_fmt_pct(b.get('recovery_rate_pct'))} | "
                f"{b.get('total_profit')} |"
            )
        lines.append("")
        lines.append("**オッズ帯 (購入群)**")
        lines.append("")
        lines.append("| 帯 | n | ROI |")
        lines.append("| --- | ---: | ---: |")
        for band_row in as_list(block.get("odds_band_purchased")):
            b = as_dict(band_row)
            lines.append(f"| {b.get('band')} | {b.get('n_bets')} | {_fmt_pct(b.get('recovery_rate_pct'))} |")
        lines.append("")

    lines.extend(["", "## 6. t6 odds vs settlement odds drift", ""])
    drift = as_dict(as_dict(artifact.get("odds_drift")).get("g2_full"))
    ratio = as_dict(drift.get("ratio_stats"))
    lines.extend(
        [
            f"- 中央値 ratio (settle/t6): {_fmt_float(ratio.get('median'))}",
            f"- 平均: {_fmt_float(ratio.get('mean'))} / p10-p90: "
            f"{_fmt_float(ratio.get('p10'))} - {_fmt_float(ratio.get('p90'))}",
            "",
            "**主要 band migration (G2-full)**",
            "",
            "| t6 帯 | settle 帯 | n | share |",
            "| --- | --- | ---: | ---: |",
        ]
    )
    for row in as_list(drift.get("band_migration_top"))[:8]:
        r = as_dict(row)
        lines.append(
            f"| {r.get('t6_band')} | {r.get('settle_band')} | {r.get('n_rows')} | {_fmt_pct(r.get('share_pct'))} |"
        )

    lines.extend(["", "## 7. 券種別 ROI / 純利益 / DD (G2-full)", ""])
    lines.append("| preset | 券種 | n | ROI | 純利益 | maxDD |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: |")
    for preset_key in PRESET_KEYS:
        block = as_dict(g2_presets.get(preset_key))
        for bt in as_list(block.get("bet_type_from_unified")):
            b = as_dict(bt)
            lines.append(
                f"| {preset_key} | {b.get('bet_type_ja', b.get('bet_type'))} | {b.get('n_bets')} | "
                f"{_fmt_pct(b.get('recovery_rate_pct'))} | {b.get('total_profit')} | "
                f"{_fmt_float(b.get('max_drawdown'))} |"
            )

    lines.extend(["", "## 8. D6 funnel 分析 (G2-full)", ""])
    funnel = as_dict(as_dict(artifact.get("funnel_d6")).get("g2_full_d6"))
    lines.append("| 段階 | 残候補 | 除外 | 残 ROI | 除外 ROI |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for stage_row in as_list(funnel.get("stages")):
        s = as_dict(stage_row)
        rem = as_dict(s.get("remaining_virtual"))
        exc = as_dict(s.get("excluded_virtual"))
        lines.append(
            f"| {s.get('stage')} | {s.get('n_remaining')} | {s.get('n_excluded')} | "
            f"{_fmt_pct(rem.get('recovery_rate_pct'))} | {_fmt_pct(exc.get('recovery_rate_pct'))} |"
        )

    lines.extend(["", "## 9. 見送り仮想回収 (G2-full)", ""])
    for preset_key in PRESET_KEYS:
        block = as_dict(g2_presets.get(preset_key))
        skip = as_dict(block.get("skip_metrics"))
        virtual = as_dict(skip.get("virtual_skipped_executable"))
        summary = as_dict(block.get("summary"))
        lines.append(
            f"- **{preset_key}**: 購入 ROI {_fmt_pct(summary.get('roi_pct'))} / "
            f"見送り仮想 {_fmt_pct(virtual.get('recovery_rate_pct'))} (n={virtual.get('n_bets')})"
        )

    lines.extend(["", "## 10. 窓別分解 (eval_2025H2 / eval_2026H1)", ""])
    g2_json_path = Path(str(artifact.get("g2_unified_json", DEFAULT_G2_UNIFIED_JSON)))
    if g2_json_path.is_file():
        g2_doc = _load_json(g2_json_path)
        by_window = as_dict(g2_doc.get("by_window"))
        for wkey in ("eval_2025H2", "eval_2026H1"):
            lines.append(f"### {wkey}")
            lines.append("")
            lines.append("| preset | ROI | 購入率 | 純利益 |")
            lines.append("| --- | ---: | ---: | ---: |")
            for row in as_list(by_window.get(wkey)):
                r = as_dict(row)
                lines.append(
                    f"| {r.get('key')} | {_fmt_pct(as_float(r.get('roi')) * 100.0)} | "
                    f"{_fmt_pct(as_float(r.get('purchase_rate')) * 100.0)} | {r.get('total_profit')} |"
                )
            lines.append("")
    else:
        lines.append(f"*(統合 JSON 未参照: `{g2_json_path}`)*")
        lines.append("")

    classification = as_dict(artifact.get("classification"))
    lines.extend(
        [
            "## 失敗要因分類",
            "",
            f"**主因**: `{classification.get('primary_cause')}`",
            "",
            f"**推奨分岐**: `{classification.get('recommended_branch')}` — "
            f"{as_dict(artifact.get('next_step')).get('action')}",
            "",
            str(classification.get("verdict", "")),
            "",
            "### スコア",
            "",
            "| 要因 | score |",
            "| --- | ---: |",
        ]
    )
    scores = as_dict(classification.get("scores"))
    for cause, score in scores.items():
        lines.append(f"| {cause} | {score} |")
    lines.extend(["", "### 根拠", ""])
    evidence = as_dict(classification.get("evidence"))
    for cause, items in evidence.items():
        if items:
            lines.append(f"- **{cause}**: " + "; ".join(str(i) for i in as_list(items)))
    lines.extend(
        [
            "",
            "## 禁止事項 (継続)",
            "",
        ]
    )
    for item in as_list(artifact.get("prohibition")):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def _fmt_pct(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.1f}%"
    return "—"


def _fmt_delta(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):+.1f}"
    return "—"


def _fmt_float(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.4f}"
    return "—"
