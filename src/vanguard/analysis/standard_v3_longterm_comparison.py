"""現行標準 vs 候補 v3 の長期 OOF 決済 BT 比較(拡張指標)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd
import structlog

from vanguard.analysis.bet_type_labels import bet_type_label_ja
from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_STANDARD_V1,
    CANDIDATE_STANDARD_V3,
)
from vanguard.analysis.metrics_utils import compute_drawdown, compute_sharpe_ratio
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _preset_metrics_from_summary,
    _summarize_simulation_tickets,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _load_oof_predictions,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    _apply_normalize_budget,
    _summarize_structure_metrics,
    build_experiment_preset_specs,
    simulate_experiment_preset_on_dataframe,
)
from vanguard.repositories.payout_repository import PayoutRow

logger = structlog.get_logger()

INITIAL_CAPITAL_JPY = 100_000.0
APPROACH_VERSION = "standard_v3_longterm_v1"


class LongtermComparisonArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    note: str
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    oof_race_counts: dict[str, int]
    oof_race_count_total: int
    target_tickets_min: int
    target_tickets_max: int
    presets: list[dict[str, object]]
    by_window: dict[str, list[dict[str, object]]]
    comparison: dict[str, object]


@dataclass(frozen=True)
class LongtermRunConfig:
    params_toml: Path = DEFAULT_PARAMS_TOML
    normalize_budget_jpy: int | None = 3000
    max_races_per_window: int = 0
    target_tickets_min: int = CANDIDATE_STANDARD_V1.target_tickets_min
    target_tickets_max: int = CANDIDATE_STANDARD_V1.target_tickets_max


def count_oof_races_in_path(path: Path) -> int:
    df = _load_oof_predictions(path)
    if df.empty or "race_id" not in df.columns:
        return 0
    return int(df["race_id"].nunique())


def _resolve_standard_and_v3_specs() -> tuple[ExperimentPresetRunSpec, ExperimentPresetRunSpec]:
    specs = build_experiment_preset_specs(
        include_candidate=True,
        candidate_versions=("candidate_standard_v3",),
    )
    by_key = {s.key: s for s in specs}
    if "standard" not in by_key or CANDIDATE_STANDARD_V3.key not in by_key:
        msg = "standard または candidate_standard_v3 の spec が見つからない"
        raise KeyError(msg)
    return by_key["standard"], by_key[CANDIDATE_STANDARD_V3.key]


def collect_preset_tickets(
    *,
    spec: ExperimentPresetRunSpec,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
) -> pd.DataFrame:
    """1 プリセットを窓別に実行し、決済済みチケット DataFrame を返す."""
    params = spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

        params = sync_candidate_from_budget(params, spec.candidate_tuning)

    supplements = settlement_supplements or {}
    frames: list[pd.DataFrame] = []

    for window_key, pred_path in window_to_path.items():
        df_pred = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

            supplement_rows = load_payout_supplement_csv(supplement_path)
        window_tickets = simulate_experiment_preset_on_dataframe(
            df=df_pred,
            params=params,
            spec=spec,
            supplement_payout_rows=supplement_rows,
            max_races=max_races_per_window,
        )
        if window_tickets.empty:
            continue
        tagged = window_tickets.copy()
        tagged["window"] = window_key
        frames.append(tagged)

    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _monthly_metrics(tickets: pd.DataFrame) -> list[dict[str, object]]:
    if tickets.empty or "race_date" not in tickets.columns:
        return []
    work = tickets.dropna(subset=["race_date"]).copy()
    work["month"] = pd.to_datetime(work["race_date"], errors="coerce").dt.to_period("M").astype(str)
    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        summary = _summarize_simulation_tickets(grp)
        rows.append({"month": month, **{k: summary[k] for k in summary}})
    return sorted(rows, key=lambda r: str(r["month"]))


def _bet_type_max_drawdown(grp: pd.DataFrame) -> float:
    if grp.empty or "race_date" not in grp.columns or "profit" not in grp.columns:
        return 0.0
    daily = grp.groupby("race_date", observed=True)["profit"].sum().sort_index()
    return compute_drawdown(daily, initial_capital=INITIAL_CAPITAL_JPY)


def _bet_type_metrics(tickets: pd.DataFrame) -> list[dict[str, object]]:
    if tickets.empty or "bet_type" not in tickets.columns:
        return []
    total_preset_profit = float(tickets["profit"].sum()) if "profit" in tickets.columns else 0.0
    rows: list[dict[str, object]] = []
    for bet_type, grp in tickets.groupby("bet_type", observed=True):
        summary = _summarize_simulation_tickets(grp)
        n = len(grp)
        if "is_hit" in grp.columns:
            n_hits = int(grp["is_hit"].sum())
        else:
            n_hits = int(summary.get("n_bets", 0) * summary["hit_rate"])
        total_return = int(summary["total_return"])
        total_bet = int(summary["total_bet"])
        total_profit = int(summary["total_profit"])
        recovery_rate_pct = float(summary["roi"] * 100.0)
        profit_contribution_pct = (
            float(100.0 * total_profit / total_preset_profit) if abs(total_preset_profit) > 1e-9 else 0.0
        )
        bt = str(bet_type)
        rows.append(
            {
                "bet_type": bt,
                "bet_type_ja": bet_type_label_ja(bt),
                "n_bets": n,
                "n_hits": n_hits,
                "share_of_bets": float(n / len(tickets)) if len(tickets) > 0 else 0.0,
                "roi": summary["roi"],
                "recovery_rate_pct": recovery_rate_pct,
                "hit_rate": summary["hit_rate"],
                "total_profit": total_profit,
                "total_bet": total_bet,
                "total_return": total_return,
                "avg_payout_per_hit_jpy": float(total_return / n_hits) if n_hits > 0 else 0.0,
                "profit_contribution_pct": profit_contribution_pct,
                "max_drawdown": _bet_type_max_drawdown(grp),
            }
        )
    return sorted(rows, key=lambda r: -int(r["n_bets"]))


def comparison_by_bet_type(
    standard: Mapping[str, object],
    v3: Mapping[str, object],
) -> list[dict[str, object]]:
    """券種別 KPI の v3 - standard 差分表 (指南書 §5.1.6)."""
    std_rows = as_list(standard.get("by_bet_type", []))
    v3_rows = as_list(v3.get("by_bet_type", []))
    std_map: dict[str, dict[str, object]] = {}
    v3_map: dict[str, dict[str, object]] = {}
    for r_obj in std_rows:
        if not isinstance(r_obj, dict):
            continue
        row = as_dict(r_obj)
        bet_type = row.get("bet_type")
        if bet_type is not None:
            std_map[str(bet_type)] = row
    for r_obj in v3_rows:
        if not isinstance(r_obj, dict):
            continue
        row = as_dict(r_obj)
        bet_type = row.get("bet_type")
        if bet_type is not None:
            v3_map[str(bet_type)] = row
    all_types = sorted(set(std_map) | set(v3_map))
    out: list[dict[str, object]] = []
    for bet_type in all_types:
        s_row = std_map.get(bet_type, {})
        v_row = v3_map.get(bet_type, {})
        delta: dict[str, float | None] = {}
        for key in ("roi", "hit_rate", "n_bets", "total_profit", "recovery_rate_pct", "profit_contribution_pct"):
            s_val = s_row.get(key)
            v_val = v_row.get(key)
            if isinstance(s_val, (int, float)) and isinstance(v_val, (int, float)):
                delta[key] = float(v_val) - float(s_val)
            elif isinstance(v_val, (int, float)):
                delta[key] = float(v_val)
            elif isinstance(s_val, (int, float)):
                delta[key] = -float(s_val)
            else:
                delta[key] = None
        out.append(
            {
                "bet_type": bet_type,
                "bet_type_ja": bet_type_label_ja(bet_type),
                "standard": s_row,
                "v3": v_row,
                "delta_v3_minus_standard": delta,
            }
        )
    return out


def _daily_series_metrics(tickets: pd.DataFrame) -> dict[str, float]:
    if tickets.empty or "race_date" not in tickets.columns or "profit" not in tickets.columns:
        return {"sharpe_ratio": 0.0, "profit_volatility_daily": 0.0, "best_day_profit": 0.0, "worst_day_profit": 0.0}
    daily = tickets.groupby("race_date", observed=True)["profit"].sum().sort_index()
    vol = float(daily.astype(float).std(ddof=0)) if len(daily) > 1 else 0.0
    return {
        "sharpe_ratio": compute_sharpe_ratio(daily, initial_capital=INITIAL_CAPITAL_JPY),
        "profit_volatility_daily": vol,
        "best_day_profit": float(daily.max()) if not daily.empty else 0.0,
        "worst_day_profit": float(daily.min()) if not daily.empty else 0.0,
    }


def build_extended_preset_metrics(
    *,
    spec: ExperimentPresetRunSpec,
    tickets: pd.DataFrame,
    race_budget_jpy: int,
    target_tickets_min: int,
    target_tickets_max: int,
    oof_race_count_total: int,
    oof_race_counts: dict[str, int],
    selector_mode: str,
    include_window_breakdown: bool = True,
) -> dict[str, object]:
    """集計・構造・月次・券種・日次系列指標をまとめる."""
    summary = _summarize_simulation_tickets(tickets)
    structure = _summarize_structure_metrics(
        tickets,
        race_budget_jpy=race_budget_jpy,
        target_tickets_min=target_tickets_min,
        target_tickets_max=target_tickets_max,
    )
    base = _preset_metrics_from_summary(
        key=spec.key,
        label=spec.label,
        summary=summary,
    )
    if not base.get("available"):
        return {**base, "race_budget_jpy": race_budget_jpy}

    n_bet_races = int(tickets["race_id"].nunique()) if not tickets.empty and "race_id" in tickets.columns else 0
    purchase_rate = float(n_bet_races / oof_race_count_total) if oof_race_count_total > 0 else 0.0

    daily = _daily_series_metrics(tickets)
    out: dict[str, object] = {
        **dict(base),
        "race_budget_jpy": race_budget_jpy,
        **structure,
        "purchase_rate": purchase_rate,
        "n_bet_races": n_bet_races,
        "oof_race_count": oof_race_count_total,
        "profit_per_bet_race_jpy": float(summary["total_profit"] / n_bet_races) if n_bet_races > 0 else 0.0,
        "profit_per_bet_jpy": float(summary["total_profit"] / summary["n_bets"]) if summary["n_bets"] > 0 else 0.0,
        "selector_mode": selector_mode,
        "experiment_flags": {
            "enforce_tactic_gates": spec.enforce_tactic_gates,
            "scale_stakes_to_budget": spec.scale_stakes_to_budget,
        },
        "monthly": _monthly_metrics(tickets),
        "by_bet_type": _bet_type_metrics(tickets),
        **daily,
        "by_window": {},
    }
    if spec.candidate_tuning is not None:
        out["tuning"] = {
            "min_tickets_gate": spec.candidate_tuning.min_tickets_gate,
            "min_total_expected_profit_jpy": spec.candidate_tuning.min_total_expected_profit_jpy,
            "objective_or_hit_weight": spec.candidate_tuning.objective_or_hit_weight,
            "ev_threshold_shift": spec.candidate_tuning.ev_threshold_shift,
            "budget_util_target": spec.candidate_tuning.budget_util_target,
        }
    if include_window_breakdown and not tickets.empty and "window" in tickets.columns:
        by_window: dict[str, dict[str, object]] = {}
        for window_key, grp in tickets.groupby("window", observed=True):
            oof_n = oof_race_counts.get(str(window_key), 0)
            sub = grp.drop(columns=["window"], errors="ignore")
            by_window[str(window_key)] = build_extended_preset_metrics(
                spec=spec,
                tickets=sub,
                race_budget_jpy=race_budget_jpy,
                target_tickets_min=target_tickets_min,
                target_tickets_max=target_tickets_max,
                oof_race_count_total=oof_n,
                oof_race_counts={},
                selector_mode=selector_mode,
                include_window_breakdown=False,
            )
        out["by_window"] = by_window
    return out


def _comparison_block(
    standard: Mapping[str, object],
    v3: Mapping[str, object],
) -> dict[str, object]:
    """v3 - standard の差分(主要 KPI)."""
    keys = (
        "roi",
        "hit_rate",
        "max_drawdown",
        "n_bets",
        "n_bet_races",
        "purchase_rate",
        "total_profit",
        "mean_tickets_per_bet_race",
        "mean_budget_utilization",
        "pct_races_in_target_tickets",
        "monthly_positive_rate",
        "max_losing_streak_bets",
        "max_losing_streak_races",
        "longest_slump_days",
        "sharpe_ratio",
    )
    delta: dict[str, object] = {}
    for key in keys:
        s_val = standard.get(key)
        v_val = v3.get(key)
        if isinstance(s_val, (int, float)) and isinstance(v_val, (int, float)):
            delta[key] = float(v_val) - float(s_val)
    std_roi = as_float(standard.get("roi"))
    v3_roi = as_float(v3.get("roi"))
    delta["roi_ratio"] = v3_roi / std_roi if std_roi > 0 else None
    return {
        "standard_key": standard.get("key"),
        "v3_key": v3.get("key"),
        "delta_v3_minus_standard": delta,
        "winner_by_roi": "v3" if v3_roi > std_roi else "standard",
        "winner_by_drawdown": "v3"
        if as_float(v3.get("max_drawdown"), -1e9) > as_float(standard.get("max_drawdown"), -1e9)
        else "standard",
    }


def build_standard_v3_longterm_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
) -> LongtermComparisonArtifact:
    """現行標準と候補 v3 を同一 OOF 上で比較する."""
    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    standard_spec, v3_spec = _resolve_standard_and_v3_specs()
    oof_counts = {k: count_oof_races_in_path(p) for k, p in resolved.items()}
    oof_total = sum(oof_counts.values())

    presets_out: list[dict[str, object]] = []
    by_window_out: dict[str, list[dict[str, object]]] = {k: [] for k in oof_counts}

    for spec in (standard_spec, v3_spec):
        logger.info("長期比較 BT 開始", preset=spec.key)
        tickets = collect_preset_tickets(
            spec=spec,
            window_to_path=resolved,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=cfg.max_races_per_window,
            normalize_budget_jpy=cfg.normalize_budget_jpy,
        )
        params = spec.resolve_params(base_params)
        if cfg.normalize_budget_jpy is not None:
            params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
        if spec.candidate_tuning is not None:
            from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

            params = sync_candidate_from_budget(params, spec.candidate_tuning)
        race_budget = max(int(params.single_race_max_bet_per_race), 100)

        metrics = build_extended_preset_metrics(
            spec=spec,
            tickets=tickets,
            race_budget_jpy=race_budget,
            target_tickets_min=cfg.target_tickets_min,
            target_tickets_max=cfg.target_tickets_max,
            oof_race_count_total=oof_total,
            oof_race_counts=oof_counts,
            selector_mode=str(params.single_race_selector_mode),
        )
        presets_out.append(metrics)
        logger.info(
            "長期比較 BT 完了",
            preset=spec.key,
            roi=metrics.get("roi"),
            n_bet_races=metrics.get("n_bet_races"),
            max_drawdown=metrics.get("max_drawdown"),
        )
        if isinstance(metrics.get("by_window"), dict):
            by_window_metrics = as_dict(metrics.get("by_window"))
            for wk, wm in by_window_metrics.items():
                if isinstance(wm, dict):
                    by_window_out.setdefault(str(wk), []).append(as_dict(wm))

    std_m = presets_out[0]
    v3_m = presets_out[1]

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "standard_v3_longterm",
        "approach_version": APPROACH_VERSION,
        "note": (
            "現行標準 (実験パイプライン・戦術 standard) と候補 v3 (gate/利益/EV チューニング) の "
            "OOF 全期間決済 BT。Max DD は初期資本 10 万円比の比率。"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": oof_counts,
        "oof_race_count_total": oof_total,
        "target_tickets_min": cfg.target_tickets_min,
        "target_tickets_max": cfg.target_tickets_max,
        "presets": presets_out,
        "by_window": by_window_out,
        "comparison": {
            **_comparison_block(std_m, v3_m),
            "by_bet_type": comparison_by_bet_type(std_m, v3_m),
        },
    }


def save_standard_v3_longterm_artifact(
    artifact: LongtermComparisonArtifact,
    output_path: Path,
) -> Path:
    import json

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path
