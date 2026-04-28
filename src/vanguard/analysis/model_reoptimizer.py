"""統合再最適化ランナー (Phase 5 / Phase B).

特徴量フラグ・モデルハイパーパラメータ・戦略パラメータ・構造パラメータを
単一の Optuna study で同時最適化する。

Phase B: `--anchor-config` を指定すると、既存の profitability TOML (例: Trial 67) を中心に
`--relative-span` (既定 0.2 = ±20%) で狭窄探索する。`--objective-mode e2e` と
`--single-window` の併用が必須である。

M1 / P2-1: `--rolling-gate-weeks N` (e2e + single-window 時のみ) で、グリッド最良シナリオを固定したまま
連続 N 週のカレンダスライド窓ごとに採用ゲートを検査し、違反にペナルティを課す。

探索空間(約 22 次元、フル探索時):
- 特徴量フラグ: include_expanded, include_cross, include_sire_stats, include_mining, include_burden
- モデル: calibration_method, lgbm_params(10個), roi_proxy_weight_mode, ranking_aux_weight
- 戦略: min_odds, max_odds, max_bets_per_race
- 構造: fold_size_days

目的関数:
- e2e モード: Walk-Forward → 戦略評価を trial 内で実行し selection_score を最大化
- logloss モード: 2 窓平均 logloss(calibrated) を最小化
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

import optuna
import pandas as pd
import structlog

from vanguard.analysis.features import build_features
from vanguard.analysis.model import (
    CalibrationMethod,
    RankingAuxMode,
    RoiProxyWeightMode,
    WalkForwardResult,
    run_walk_forward,
)
from vanguard.analysis.profitability_runner import (
    AcceptanceConfig,
    BetType,
    ProfitabilityConfig,
    StakingConfig,
    StrategyConfig,
    _apply_structured_comment_ablation,
    _build_base_dataframe_with_retry,
    _compute_selection_score,
    _ensure_minimal_feature_columns,
    _filter_period,
    compute_rolling_acceptance_penalty,
    evaluate_scenario,
    load_config,
)

logger = structlog.get_logger()


# ---------------------------------------------------------------------------
# データクラス
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class WindowPrepared:
    """事前ロード済みの窓データ + trial 間で固定の設定."""

    name: str
    scoped_df: pd.DataFrame
    include_odds: bool
    tier2: bool
    include_structured_comment: bool
    include_structured_comment_split: bool
    roi_proxy_max_odds_clip: float
    roi_proxy_normalize_weights: bool
    staking: StakingConfig
    acceptance: AcceptanceConfig
    ev_thresholds: list[float]
    odds_slippage_rates: list[float]
    bet_types: list[BetType]


@dataclass(frozen=True)
class TrialParams:
    """1 trial 内で Optuna が決定するパラメータ群."""

    calibration_method: CalibrationMethod
    lgbm_params: dict[str, float | int]
    roi_proxy_weight_mode: RoiProxyWeightMode
    ranking_aux_mode: RankingAuxMode
    ranking_aux_weight: float
    include_expanded: bool
    include_cross: bool
    include_sire_stats: bool
    include_mining: bool
    include_burden: bool
    min_odds: float
    max_odds: float
    max_bets_per_race: int
    fold_size_days: int


# ---------------------------------------------------------------------------
# 窓データ準備
# ---------------------------------------------------------------------------


def _prepare_window(config_path: Path, label: str) -> WindowPrepared:
    """設定ファイルからデータをロードし、trial 間共有の WindowPrepared を構築する.

    データロード時は全特徴量フラグを ON にし、trial 側で使用/不使用を制御する。
    """
    cfg = load_config(config_path)
    base_df = _build_base_dataframe_with_retry(cfg)
    base_df = _ensure_minimal_feature_columns(base_df)
    feat_df = build_features(base_df)
    feat_df = _apply_structured_comment_ablation(
        feat_df,
        enabled=cfg.model.include_structured_comment,
        mode=cfg.model.structured_comment_ablation,
        keep_features=cfg.model.structured_comment_keep_features,
    )
    scoped_df = _filter_period(feat_df, cfg.period)
    logger.info("統合最適化用窓データを準備", label=label, rows=len(scoped_df), n_features=len(scoped_df.columns))
    return WindowPrepared(
        name=label,
        scoped_df=scoped_df,
        include_odds=cfg.model.include_odds,
        tier2=cfg.model.tier2,
        include_structured_comment=cfg.model.include_structured_comment,
        include_structured_comment_split=cfg.model.include_structured_comment_split,
        roi_proxy_max_odds_clip=cfg.model.roi_proxy_max_odds_clip,
        roi_proxy_normalize_weights=cfg.model.roi_proxy_normalize_weights,
        staking=cfg.staking,
        acceptance=cfg.acceptance,
        ev_thresholds=cfg.strategy.ev_thresholds,
        odds_slippage_rates=cfg.strategy.odds_slippage_rates,
        bet_types=cfg.strategy.bet_types,
    )


# ---------------------------------------------------------------------------
# Trial パラメータ生成
# ---------------------------------------------------------------------------


def _params_from_trial(trial: optuna.Trial) -> TrialParams:
    """Optuna trial から全最適化パラメータを生成する."""
    calibration_method = cast(
        CalibrationMethod,
        trial.suggest_categorical("calibration_method", ["isotonic", "platt", "none"]),
    )
    lgbm_params: dict[str, float | int] = {
        "num_leaves": trial.suggest_int("num_leaves", 15, 63),
        "max_depth": trial.suggest_int("max_depth", 4, 8),
        "min_child_samples": trial.suggest_int("min_child_samples", 30, 150),
        "min_child_weight": trial.suggest_float("min_child_weight", 1e-3, 10.0, log=True),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.1, log=True),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
        "reg_alpha": trial.suggest_float("reg_alpha", 0.01, 10.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 50.0, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 300, 900),
    }

    include_expanded = bool(trial.suggest_categorical("include_expanded", [True, False]))
    include_cross = bool(trial.suggest_categorical("include_cross", [True, False]))
    include_sire_stats = bool(trial.suggest_categorical("include_sire_stats", [True, False]))
    include_mining = bool(trial.suggest_categorical("include_mining", [True, False]))
    include_burden = bool(trial.suggest_categorical("include_burden", [True, False]))

    roi_proxy_weight_mode = cast(
        RoiProxyWeightMode,
        trial.suggest_categorical("roi_proxy_weight_mode", ["none", "linear", "sqrt"]),
    )

    ranking_aux_weight = trial.suggest_float("ranking_aux_weight", 0.0, 0.3)
    ranking_aux_mode: RankingAuxMode = "blend" if ranking_aux_weight > 0.01 else "none"

    min_odds = trial.suggest_float("min_odds", 1.5, 5.0)
    max_odds = trial.suggest_float("max_odds", 8.0, 30.0)
    max_bets_per_race = trial.suggest_int("max_bets_per_race", 1, 3)

    fold_size_days = trial.suggest_categorical("fold_size_days", [7, 14, 21, 30])

    return TrialParams(
        calibration_method=calibration_method,
        lgbm_params=lgbm_params,
        roi_proxy_weight_mode=roi_proxy_weight_mode,
        ranking_aux_mode=ranking_aux_mode,
        ranking_aux_weight=ranking_aux_weight,
        include_expanded=include_expanded,
        include_cross=include_cross,
        include_sire_stats=include_sire_stats,
        include_mining=include_mining,
        include_burden=include_burden,
        min_odds=min_odds,
        max_odds=max_odds,
        max_bets_per_race=max_bets_per_race,
        fold_size_days=fold_size_days,
    )


def _narrow_linear(center: float, global_lo: float, global_hi: float, span: float) -> tuple[float, float]:
    """中心値の ±span 範囲をグローバル上下限と交差させる."""
    lo = max(global_lo, center * (1.0 - span))
    hi = min(global_hi, center * (1.0 + span))
    if lo > hi:
        return center, center
    return lo, hi


def _narrow_int(center: int, global_lo: int, global_hi: int, span: float) -> tuple[int, int]:
    lo = max(global_lo, round(center * (1.0 - span)))
    hi = min(global_hi, round(center * (1.0 + span)))
    if lo > hi:
        v = int(center)
        return max(global_lo, min(v, global_hi)), max(global_lo, min(v, global_hi))
    return lo, hi


def _params_from_trial_around_anchor(
    trial: optuna.Trial,
    anchor: ProfitabilityConfig,
    *,
    relative_span: float,
) -> TrialParams:
    """Trial 67 等のアンカー設定の周辺のみを探索する(Phase B 局所最適化).

    特徴量フラグ・fold_size_days・calibration はアンカー固定(Optuna には単一候補で記録)。
    LGBM 連続・整数・戦略の min/max_odds・ranking_aux_weight のみ狭窄探索する。
    """
    span = relative_span
    m = anchor.model
    s = anchor.strategy
    p = anchor.period
    lp = dict(m.lgbm_params)
    # 軽量 TOML では `lgbm_params` の一部キーが未指定の場合があるため、
    # フル探索の既定範囲内で欠損キーを補完して局所探索を継続可能にする。
    default_lgbm_params: dict[str, float | int] = {
        "num_leaves": 31,
        "max_depth": 6,
        "min_child_samples": 40,
        "min_child_weight": 1e-3,
        "learning_rate": 0.05,
        "subsample": 1.0,
        "colsample_bytree": 1.0,
        "reg_alpha": 0.01,
        "reg_lambda": 0.1,
        "n_estimators": 400,
    }
    for k, v in default_lgbm_params.items():
        lp.setdefault(k, v)

    calibration_method = cast(
        CalibrationMethod,
        trial.suggest_categorical("calibration_method", [str(m.calibration_method)]),
    )
    roi_proxy_weight_mode = cast(
        RoiProxyWeightMode,
        trial.suggest_categorical("roi_proxy_weight_mode", [str(m.roi_proxy_weight_mode)]),
    )

    include_expanded = bool(trial.suggest_categorical("include_expanded", [m.include_expanded]))
    include_cross = bool(trial.suggest_categorical("include_cross", [m.include_cross]))
    include_sire_stats = bool(trial.suggest_categorical("include_sire_stats", [m.include_sire_stats]))
    include_mining = bool(trial.suggest_categorical("include_mining", [m.include_mining]))
    include_burden = bool(trial.suggest_categorical("include_burden", [m.include_burden]))

    fold_size_days = int(
        trial.suggest_categorical("fold_size_days", [int(p.fold_size_days)]),
    )

    nl_lo, nl_hi = _narrow_int(int(lp["num_leaves"]), 15, 63, span)
    md_lo, md_hi = _narrow_int(int(lp["max_depth"]), 4, 8, span)
    mcs_lo, mcs_hi = _narrow_int(int(lp["min_child_samples"]), 30, 150, span)
    ne_lo, ne_hi = _narrow_int(int(lp["n_estimators"]), 300, 900, span)

    mcw_lo, mcw_hi = _narrow_linear(float(lp["min_child_weight"]), 1e-3, 10.0, span)
    lr_lo, lr_hi = _narrow_linear(float(lp["learning_rate"]), 0.01, 0.1, span)
    ss_lo, ss_hi = _narrow_linear(float(lp["subsample"]), 0.6, 1.0, span)
    cs_lo, cs_hi = _narrow_linear(float(lp["colsample_bytree"]), 0.3, 1.0, span)
    ra_lo, ra_hi = _narrow_linear(float(lp["reg_alpha"]), 0.01, 10.0, span)
    rl_lo, rl_hi = _narrow_linear(float(lp["reg_lambda"]), 0.1, 50.0, span)

    lgbm_params: dict[str, float | int] = {
        "num_leaves": trial.suggest_int("num_leaves", nl_lo, nl_hi),
        "max_depth": trial.suggest_int("max_depth", md_lo, md_hi),
        "min_child_samples": trial.suggest_int("min_child_samples", mcs_lo, mcs_hi),
        "min_child_weight": trial.suggest_float("min_child_weight", mcw_lo, mcw_hi, log=True),
        "learning_rate": trial.suggest_float("learning_rate", lr_lo, lr_hi, log=True),
        "subsample": trial.suggest_float("subsample", ss_lo, ss_hi),
        "colsample_bytree": trial.suggest_float("colsample_bytree", cs_lo, cs_hi),
        "reg_alpha": trial.suggest_float("reg_alpha", ra_lo, ra_hi, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", rl_lo, rl_hi),
        "n_estimators": trial.suggest_int("n_estimators", ne_lo, ne_hi),
    }

    raw_w = float(m.ranking_aux_weight)
    rw_lo, rw_hi = _narrow_linear(raw_w, 0.0, 0.3, span)
    ranking_aux_weight = trial.suggest_float("ranking_aux_weight", rw_lo, rw_hi)
    ranking_aux_mode: RankingAuxMode = "blend" if ranking_aux_weight > 0.01 else "none"

    mo_lo, mo_hi = _narrow_linear(float(s.min_odds), 1.5, 5.0, span)
    xo_lo, xo_hi = _narrow_linear(float(s.max_odds), 8.0, 30.0, span)
    min_odds = trial.suggest_float("min_odds", mo_lo, mo_hi)
    max_odds = trial.suggest_float("max_odds", xo_lo, xo_hi)

    mb_lo, mb_hi = _narrow_int(int(s.max_bets_per_race), 1, 3, span)
    max_bets_per_race = trial.suggest_int("max_bets_per_race", mb_lo, mb_hi)

    return TrialParams(
        calibration_method=calibration_method,
        lgbm_params=lgbm_params,
        roi_proxy_weight_mode=roi_proxy_weight_mode,
        ranking_aux_mode=ranking_aux_mode,
        ranking_aux_weight=ranking_aux_weight,
        include_expanded=include_expanded,
        include_cross=include_cross,
        include_sire_stats=include_sire_stats,
        include_mining=include_mining,
        include_burden=include_burden,
        min_odds=min_odds,
        max_odds=max_odds,
        max_bets_per_race=max_bets_per_race,
        fold_size_days=fold_size_days,
    )


# ---------------------------------------------------------------------------
# Walk-Forward 実行ヘルパー
# ---------------------------------------------------------------------------


def _run_wf(window: WindowPrepared, params: TrialParams, *, random_state: int = 42) -> WalkForwardResult:
    """WindowPrepared + TrialParams から Walk-Forward を実行する."""
    return run_walk_forward(
        window.scoped_df,
        target_col="target_win",
        fold_size_days=params.fold_size_days,
        calibration_method=params.calibration_method,
        include_odds=window.include_odds,
        tier2=window.tier2,
        include_structured_comment=window.include_structured_comment,
        include_structured_comment_split=window.include_structured_comment_split,
        include_expanded=params.include_expanded,
        include_cross=params.include_cross,
        include_sire_stats=params.include_sire_stats,
        include_mining=params.include_mining,
        include_burden=params.include_burden,
        lgbm_params=params.lgbm_params,
        roi_proxy_weight_mode=params.roi_proxy_weight_mode,
        roi_proxy_max_odds_clip=window.roi_proxy_max_odds_clip,
        roi_proxy_normalize_weights=window.roi_proxy_normalize_weights,
        ranking_aux_mode=params.ranking_aux_mode,
        ranking_aux_weight=params.ranking_aux_weight,
        random_state=random_state,
    )


# ---------------------------------------------------------------------------
# 戦略評価
# ---------------------------------------------------------------------------


class _EvalResult(TypedDict):
    objective: float
    selection_score: float
    roi3_best: float
    best_roi: float
    best_max_drawdown: float
    best_n_bets: float
    best_slippage: float
    best_threshold: float
    penalty: float
    rolling_penalty: float
    rolling_n_windows: int
    rolling_n_fail: int
    rolling_min_bets_per_window: int
    best_bet_type: str


def _evaluate_selection_score(
    predictions: pd.DataFrame,
    *,
    params: TrialParams,
    window: WindowPrepared,
    rolling_gate_weeks: int | None = None,
) -> _EvalResult:
    """予測結果を戦略へ差し戻し、最良 selection_score を算出する.

    min_odds / max_odds / max_bets_per_race は trial パラメータから動的に注入し、
    ev_thresholds / odds_slippage_rates / bet_types は窓設定の固定値を使う。
    """
    strategy = StrategyConfig(
        bet_types=window.bet_types,
        ev_thresholds=window.ev_thresholds,
        odds_slippage_rates=window.odds_slippage_rates,
        max_bets_per_race=params.max_bets_per_race,
        min_odds=params.min_odds,
        max_odds=params.max_odds,
    )
    acceptance = window.acceptance
    staking = window.staking

    rows: list[dict[str, float]] = []
    best_score = -1e18
    best_roi = 0.0
    best_dd = 0.0
    best_bets = 0
    best_slippage = 0.0
    best_threshold = 0.0
    best_bet_type = "win"

    for slippage in strategy.odds_slippage_rates:
        for threshold in strategy.ev_thresholds:
            for bet_type in strategy.bet_types:
                bt: BetType = bet_type
                result, _, _ = evaluate_scenario(
                    predictions,
                    bet_type=bt,
                    ev_threshold=float(threshold),
                    slippage_rate=float(slippage),
                    strategy=strategy,
                    staking=staking,
                )
                score = _compute_selection_score(result, acceptance)
                result.selection_score = score
                rows.append(
                    {
                        "slippage": float(slippage),
                        "threshold": float(threshold),
                        "score": float(score),
                        "roi": float(result.roi),
                        "max_drawdown": float(result.max_drawdown),
                        "n_bets": float(result.n_bets),
                    }
                )
                if score > best_score:
                    best_score = float(score)
                    best_roi = float(result.roi)
                    best_dd = float(result.max_drawdown)
                    best_bets = int(result.n_bets)
                    best_slippage = float(slippage)
                    best_threshold = float(threshold)
                    best_bet_type = str(bet_type)

    roi3 = 0.0
    roi3_rows = [r for r in rows if abs(r["slippage"] - 0.03) <= 1e-9]
    if roi3_rows:
        roi3 = float(max(r["roi"] for r in roi3_rows))

    penalty = 0.0
    if best_bets < acceptance.min_bets:
        penalty += 1000.0 + float(acceptance.min_bets - best_bets)
    if best_dd < acceptance.max_drawdown:
        penalty += 1000.0 + float(abs(acceptance.max_drawdown - best_dd) * 1000.0)
    if roi3 < acceptance.min_roi_under_slippage_3pct:
        penalty += 500.0 + float((acceptance.min_roi_under_slippage_3pct - roi3) * 500.0)

    rolling_penalty = 0.0
    rolling_n_windows = 0
    rolling_n_fail = 0
    rolling_min_bets_per_window = 0
    if rolling_gate_weeks is not None and rolling_gate_weeks > 0:
        bt_final = cast(BetType, best_bet_type)
        rolling_penalty, roll_report = compute_rolling_acceptance_penalty(
            predictions,
            bet_type=bt_final,
            ev_threshold=float(best_threshold),
            primary_slippage=float(best_slippage),
            strategy=strategy,
            staking=staking,
            acceptance=acceptance,
            window_weeks=int(rolling_gate_weeks),
        )
        rolling_n_windows = int(roll_report.n_windows)
        rolling_n_fail = int(roll_report.n_fail)
        rolling_min_bets_per_window = int(roll_report.min_bets_per_window)

    objective = best_score - penalty - rolling_penalty
    return {
        "objective": float(objective),
        "selection_score": float(best_score),
        "roi3_best": float(roi3),
        "best_roi": float(best_roi),
        "best_max_drawdown": float(best_dd),
        "best_n_bets": float(best_bets),
        "best_slippage": float(best_slippage),
        "best_threshold": float(best_threshold),
        "penalty": float(penalty),
        "rolling_penalty": float(rolling_penalty),
        "rolling_n_windows": rolling_n_windows,
        "rolling_n_fail": rolling_n_fail,
        "rolling_min_bets_per_window": rolling_min_bets_per_window,
        "best_bet_type": best_bet_type,
    }


# ---------------------------------------------------------------------------
# 成果物出力
# ---------------------------------------------------------------------------


def _write_best_toml(path: Path, *, best_params: dict[str, Any]) -> None:
    """最良パラメータを TOML として書き出す."""
    lgbm_items = ", ".join(
        f"{k} = {v:.8f}" if isinstance(v, float) else f"{k} = {v}" for k, v in best_params["lgbm_params"].items()
    )
    lines = [
        "[model]",
        f'calibration_method = "{best_params["calibration_method"]}"',
        f"lgbm_params = {{ {lgbm_items} }}",
        f'roi_proxy_weight_mode = "{best_params["roi_proxy_weight_mode"]}"',
        f'ranking_aux_mode = "{best_params["ranking_aux_mode"]}"',
        f"ranking_aux_weight = {best_params['ranking_aux_weight']:.6f}",
        f"include_expanded = {str(best_params['include_expanded']).lower()}",
        f"include_cross = {str(best_params['include_cross']).lower()}",
        f"include_sire_stats = {str(best_params['include_sire_stats']).lower()}",
        f"include_mining = {str(best_params['include_mining']).lower()}",
        f"include_burden = {str(best_params['include_burden']).lower()}",
        "",
        "[strategy]",
        f"min_odds = {best_params['min_odds']:.4f}",
        f"max_odds = {best_params['max_odds']:.4f}",
        f"max_bets_per_race = {best_params['max_bets_per_race']}",
        "",
        "[period]",
        f"fold_size_days = {best_params['fold_size_days']}",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _build_best_params(study: optuna.Study) -> dict[str, Any]:
    """best_trial から構造化された best_params を構築する."""
    bp = dict(study.best_params)
    int_lgbm_keys = {"num_leaves", "max_depth", "min_child_samples", "n_estimators"}
    lgbm_keys = int_lgbm_keys | {
        "min_child_weight",
        "learning_rate",
        "subsample",
        "colsample_bytree",
        "reg_alpha",
        "reg_lambda",
    }

    lgbm_params: dict[str, float | int] = {}
    for k in lgbm_keys:
        if k in bp:
            lgbm_params[k] = int(bp.pop(k)) if k in int_lgbm_keys else float(bp.pop(k))

    calibration_method = str(bp.pop("calibration_method", "isotonic"))
    roi_proxy_weight_mode = str(bp.pop("roi_proxy_weight_mode", "none"))
    ranking_aux_weight = float(bp.pop("ranking_aux_weight", 0.0))
    ranking_aux_mode = "blend" if ranking_aux_weight > 0.01 else "none"

    return {
        "calibration_method": calibration_method,
        "lgbm_params": lgbm_params,
        "roi_proxy_weight_mode": roi_proxy_weight_mode,
        "ranking_aux_mode": ranking_aux_mode,
        "ranking_aux_weight": ranking_aux_weight,
        "include_expanded": bool(bp.pop("include_expanded", False)),
        "include_cross": bool(bp.pop("include_cross", False)),
        "include_sire_stats": bool(bp.pop("include_sire_stats", False)),
        "include_mining": bool(bp.pop("include_mining", False)),
        "include_burden": bool(bp.pop("include_burden", True)),
        "min_odds": float(bp.pop("min_odds", 1.5)),
        "max_odds": float(bp.pop("max_odds", 30.0)),
        "max_bets_per_race": int(bp.pop("max_bets_per_race", 2)),
        "fold_size_days": int(bp.pop("fold_size_days", 30)),
    }


# ---------------------------------------------------------------------------
# Optuna Study 実行
# ---------------------------------------------------------------------------


def run_study(
    *,
    config_2024_2025: Path,
    config_2023_2024: Path,
    output_root: Path,
    n_trials: int,
    timeout_minutes: int | None,
    study_name: str,
    storage: str | None,
    seed: int,
    objective_mode: Literal["logloss", "e2e"],
    single_window: bool,
    anchor_config_path: Path | None = None,
    relative_span: float = 0.2,
    rolling_gate_weeks: int = 0,
) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    if rolling_gate_weeks > 0 and (objective_mode != "e2e" or not single_window):
        msg = "ローリング採用ゲートは --objective-mode e2e と --single-window のときのみ指定できる"
        raise ValueError(msg)

    anchor_cfg: ProfitabilityConfig | None = None
    if anchor_config_path is not None:
        if objective_mode != "e2e" or not single_window:
            msg = "アンカー局所探索は --objective-mode e2e と --single-window の組み合わせのみ対応する"
            raise ValueError(msg)
        anchor_cfg = load_config(anchor_config_path)
        logger.info(
            "アンカー局所探索を有効化",
            anchor=str(anchor_config_path),
            relative_span=relative_span,
        )

    w1 = _prepare_window(config_2024_2025, "2024-2025")
    w2 = None
    if not (objective_mode == "e2e" and single_window):
        w2 = _prepare_window(config_2023_2024, "2023-2024")

    sampler = optuna.samplers.TPESampler(seed=seed)
    direction: Literal["minimize", "maximize"] = "maximize" if objective_mode == "e2e" else "minimize"
    if storage:
        study = optuna.create_study(
            study_name=study_name,
            direction=direction,
            sampler=sampler,
            storage=storage,
            load_if_exists=True,
        )
    else:
        study = optuna.create_study(study_name=study_name, direction=direction, sampler=sampler)

    def objective(trial: optuna.Trial) -> float:
        if anchor_cfg is not None:
            params = _params_from_trial_around_anchor(trial, anchor_cfg, relative_span=relative_span)
        else:
            params = _params_from_trial(trial)

        wf1 = _run_wf(w1, params)

        if objective_mode == "e2e":
            rolling_kw: int | None = int(rolling_gate_weeks) if rolling_gate_weeks > 0 else None
            eval1 = _evaluate_selection_score(
                wf1.predictions,
                params=params,
                window=w1,
                rolling_gate_weeks=rolling_kw,
            )
            if single_window:
                score = float(eval1["objective"])
                trial.set_user_attr("selection_score_w1", float(eval1["selection_score"]))
                trial.set_user_attr("roi3_w1", float(eval1["roi3_best"]))
                trial.set_user_attr("max_drawdown_w1", float(eval1["best_max_drawdown"]))
                trial.set_user_attr("n_bets_w1", float(eval1["best_n_bets"]))
                trial.set_user_attr("penalty_w1", float(eval1["penalty"]))
                trial.set_user_attr("rolling_penalty_w1", float(eval1["rolling_penalty"]))
                trial.set_user_attr("rolling_n_windows_w1", int(eval1["rolling_n_windows"]))
                trial.set_user_attr("rolling_n_fail_w1", int(eval1["rolling_n_fail"]))
                trial.set_user_attr(
                    "rolling_min_bets_per_window_w1",
                    int(eval1["rolling_min_bets_per_window"]),
                )
                trial.set_user_attr("logloss_w1", float(wf1.mean_logloss_calibrated))
            else:
                if w2 is None:
                    msg = "single_window=False では第2窓設定が必要である"
                    raise ValueError(msg)
                wf2 = _run_wf(w2, params)
                eval2 = _evaluate_selection_score(
                    wf2.predictions,
                    params=params,
                    window=w2,
                    rolling_gate_weeks=None,
                )
                score = float(0.6 * eval1["objective"] + 0.4 * eval2["objective"])
                trial.set_user_attr("selection_score_w1", float(eval1["selection_score"]))
                trial.set_user_attr("selection_score_w2", float(eval2["selection_score"]))
                trial.set_user_attr("roi3_w1", float(eval1["roi3_best"]))
                trial.set_user_attr("roi3_w2", float(eval2["roi3_best"]))
                trial.set_user_attr("logloss_w1", float(wf1.mean_logloss_calibrated))
                trial.set_user_attr("logloss_w2", float(wf2.mean_logloss_calibrated))
        else:
            if w2 is None:
                msg = "logloss モードでは第2窓設定が必要である"
                raise ValueError(msg)
            wf2 = _run_wf(w2, params)
            ll1 = float(wf1.mean_logloss_calibrated)
            ll2 = float(wf2.mean_logloss_calibrated)
            score = 0.6 * ll1 + 0.4 * ll2 + 0.2 * abs(ll1 - ll2)
            trial.set_user_attr("logloss_w1", ll1)
            trial.set_user_attr("logloss_w2", ll2)

        trial.set_user_attr("ranking_aux_mode", params.ranking_aux_mode)
        trial.set_user_attr("objective_score", float(score))

        logger.info(
            "統合最適化 trial 完了",
            trial=trial.number,
            objective_mode=objective_mode,
            score=round(score, 6),
            fold_size_days=params.fold_size_days,
            ranking_aux_weight=round(params.ranking_aux_weight, 4),
            min_odds=round(params.min_odds, 2),
            max_odds=round(params.max_odds, 2),
        )
        return float(score)

    timeout_seconds = timeout_minutes * 60 if timeout_minutes is not None else None
    study.optimize(objective, n_trials=n_trials, timeout=timeout_seconds, n_jobs=1)

    # --- 結果出力 ---
    rows: list[dict[str, Any]] = []
    for t in study.trials:
        row: dict[str, Any] = {"trial": t.number, "value": t.value, "state": str(t.state), **t.params}
        row.update({f"attr_{k}": v for k, v in t.user_attrs.items()})
        rows.append(row)
    pd.DataFrame(rows).to_csv(output_root / "unified_trials.csv", index=False)

    best_params = _build_best_params(study)
    _write_best_toml(output_root / "best_unified_config.toml", best_params=best_params)

    summary: dict[str, Any] = {
        "best_trial": int(study.best_trial.number),
        "best_value": float(study.best_value),
        "objective_mode": objective_mode,
        "single_window": single_window,
        "rolling_gate_weeks": int(rolling_gate_weeks),
        "n_trials": len(study.trials),
        "best_params": best_params,
        "best_user_attrs": dict(study.best_trial.user_attrs),
    }
    (output_root / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("統合最適化が完了", output_root=str(output_root), best_trial=study.best_trial.number)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="統合再最適化(特徴量 + モデル + 戦略)")
    parser.add_argument(
        "--config-2024-2025",
        type=Path,
        default=Path(
            "configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_2024_2025.toml"
        ),
        help="第1窓(2024-2025)の設定ファイル",
    )
    parser.add_argument(
        "--config-2023-2024",
        type=Path,
        default=Path(
            "configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_2023_2024.toml"
        ),
        help="第2窓(2023-2024)の設定ファイル",
    )
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/unified_opt"), help="成果物出力先")
    parser.add_argument("--trials", type=int, default=200, help="試行回数")
    parser.add_argument("--timeout-minutes", type=int, default=None, help="最適化タイムアウト(分)")
    parser.add_argument("--study-name", type=str, default="unified_optimization_phase5", help="Optuna study 名")
    parser.add_argument("--storage", type=str, default=None, help="Optuna storage URL (例: sqlite:///...)")
    parser.add_argument("--seed", type=int, default=42, help="乱数シード")
    parser.add_argument(
        "--objective-mode",
        type=str,
        choices=["logloss", "e2e"],
        default="e2e",
        help="目的関数モード(logloss or e2e)",
    )
    parser.add_argument(
        "--single-window",
        action="store_true",
        help="true の場合は第1窓のみで最適化する",
    )
    parser.add_argument(
        "--anchor-config",
        type=Path,
        default=None,
        help="Phase B 局所探索: この profitability TOML を中心に ±relative-span で狭窄探索する",
    )
    parser.add_argument(
        "--relative-span",
        type=float,
        default=0.2,
        help="アンカーからの相対狭窄幅(例: 0.2 で中心の ±20%%)",
    )
    parser.add_argument(
        "--rolling-gate-weeks",
        type=int,
        default=0,
        help=(
            "e2e+single-window 時のみ有効。連続 N 週のカレンダスライド窓ごとに採用ゲートを検査し、"
            "違反窓数に比例したペナルティを目的関数から減算する (0 で無効、M1 では 8 を推奨)"
        ),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_study(
        config_2024_2025=args.config_2024_2025,
        config_2023_2024=args.config_2023_2024,
        output_root=args.output_root,
        n_trials=args.trials,
        timeout_minutes=args.timeout_minutes,
        study_name=args.study_name,
        storage=args.storage,
        seed=args.seed,
        objective_mode=args.objective_mode,
        single_window=args.single_window,
        anchor_config_path=args.anchor_config,
        relative_span=float(args.relative_span),
        rolling_gate_weeks=int(args.rolling_gate_weeks),
    )


if __name__ == "__main__":
    main()
