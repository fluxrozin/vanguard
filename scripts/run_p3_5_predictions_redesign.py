"""P3-5 再設計: predictions.csv 起点で蒸留候補を作成・評価する."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from sklearn.metrics import log_loss, roc_auc_score

logger = structlog.get_logger()


@dataclass(frozen=True)
class ScenarioMetrics:
    ev_threshold: float
    slippage_rate: float
    n_bets: int
    roi_proxy_corrected: float
    max_drawdown: float
    p10_race_roi: float
    total_profit: float


@dataclass(frozen=True)
class BlendCandidate:
    blend_weight_teacher: float
    teacher_best: ScenarioMetrics
    candidate_best: ScenarioMetrics
    roi_delta: float
    n_bets_ratio: float
    p10_delta: float
    max_drawdown_delta: float


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P3-5 predictions.csv 再設計実験")
    parser.add_argument(
        "--predictions-path",
        default="artifacts/backtest/unified_opt_best_t67_fsd21_w13/20260330-222617/predictions.csv",
        help="predictions.csv パス",
    )
    parser.add_argument("--test-ratio", type=float, default=0.2, help="末尾期間テスト比率")
    parser.add_argument("--seed", type=int, default=42, help="乱数 seed")
    parser.add_argument(
        "--blend-weights",
        default="0.00,0.10,0.20,0.30,0.40,0.50,0.60,0.70,0.80,0.90,1.00",
        help="teacher 比率の候補",
    )
    parser.add_argument(
        "--ev-thresholds",
        default="0.00,0.03,0.05,0.08,0.10",
        help="EV 閾値グリッド",
    )
    parser.add_argument(
        "--slippage-rates",
        default="0.00,0.01,0.02,0.03",
        help="スリッページ率グリッド",
    )
    parser.add_argument("--max-bets-per-race", type=int, default=1, help="1レースあたり最大採択件数")
    parser.add_argument(
        "--max-total-bets",
        type=int,
        default=0,
        help="全体の最大採択件数(0 以下は無制限)",
    )
    parser.add_argument(
        "--max-bets-ratio-vs-teacher",
        type=float,
        default=0.0,
        help="teacher n_bets に対する上限倍率(0 以下は無効)",
    )
    parser.add_argument("--min-odds", type=float, default=1.0, help="最小オッズ")
    parser.add_argument("--max-odds", type=float, default=100.0, help="最大オッズ")
    parser.add_argument(
        "--model-mode",
        choices=["teacher_aux_blend", "pure_student", "pure_student_plus"],
        default="teacher_aux_blend",
        help="teacher+aux blend か pure-student かを指定する",
    )
    parser.add_argument(
        "--ev-clip-max",
        type=float,
        default=0.0,
        help="EV 上限クリップ値(0 以下は無効)",
    )
    parser.add_argument(
        "--objective-mode",
        choices=["roi", "risk_adjusted"],
        default="roi",
        help="シナリオ選定の目的関数",
    )
    parser.add_argument(
        "--objective-overbet-lambda",
        type=float,
        default=0.0,
        help="過剰件数ペナルティ係数(risk_adjusted 専用)",
    )
    parser.add_argument(
        "--objective-overbet-target-ratio",
        type=float,
        default=1.2,
        help="件数比の許容上限(risk_adjusted 専用)",
    )
    parser.add_argument(
        "--objective-dd-lambda",
        type=float,
        default=0.0,
        help="DD 悪化ペナルティ係数(risk_adjusted 専用)",
    )
    parser.add_argument(
        "--student-target-mode",
        choices=["win_label", "ev_proxy"],
        default="win_label",
        help="student の学習 target 種別",
    )
    parser.add_argument(
        "--student-regression-objective",
        choices=["regression", "quantile"],
        default="quantile",
        help="ev_proxy 学習時の回帰 objective",
    )
    parser.add_argument(
        "--student-quantile-alpha",
        type=float,
        default=0.7,
        help="quantile objective の alpha",
    )
    parser.add_argument(
        "--train-ev-clip-max",
        type=float,
        default=0.0,
        help="学習 target(ev_proxy) の上限クリップ値(0 以下は無効)",
    )
    parser.add_argument(
        "--aux-feature-profile",
        choices=["full", "light"],
        default="full",
        help="teacher_aux_blend 時の補助分類器特徴量プロファイル",
    )
    parser.add_argument(
        "--teacher-weight-floor",
        type=float,
        default=0.0,
        help="teacher 比率の下限(0-1, teacher_aux_blend のみ)",
    )
    parser.add_argument("--output-dir", default=None, help="出力先ディレクトリ")
    return parser.parse_args()


def _default_output_dir() -> Path:
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return Path(f"artifacts/models/p3_5_predictions_redesign/{ts}")


def _parse_float_list(raw: str) -> list[float]:
    values = [float(token.strip()) for token in raw.split(",") if token.strip()]
    if not values:
        msg = "float list が空である"
        raise ValueError(msg)
    return values


def _load_predictions(path: Path) -> pd.DataFrame:
    if not path.exists():
        msg = f"predictions.csv が存在しない: {path}"
        raise FileNotFoundError(msg)
    df = pd.read_csv(path)
    required = {"race_id", "horse_number", "race_date", "pred_proba", "odds", "target_win"}
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"必須列不足: {missing}"
        raise ValueError(msg)
    out = df.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce")
    out["race_date"] = pd.to_datetime(out["race_date"], errors="coerce")
    out["pred_proba"] = pd.to_numeric(out["pred_proba"], errors="coerce")
    out["odds"] = pd.to_numeric(out["odds"], errors="coerce")
    out["target_win"] = pd.to_numeric(out["target_win"], errors="coerce")
    optional_numeric = [
        "pred_proba_raw",
        "pred_proba_model_raw",
        "pred_proba_rank_aux",
        "popularity",
    ]
    for col in optional_numeric:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["race_id", "horse_number", "race_date", "pred_proba", "odds", "target_win"])
    out["horse_number"] = out["horse_number"].astype(int)
    out["target_win"] = out["target_win"].astype(int)
    out["pred_proba"] = out["pred_proba"].clip(lower=0.0, upper=1.0)
    return out


def _split_train_test(df: pd.DataFrame, *, test_ratio: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not 0.0 < test_ratio < 0.5:
        msg = f"test-ratio は 0.0 より大きく 0.5 未満が必要: {test_ratio}"
        raise ValueError(msg)
    unique_dates = np.array(sorted(df["race_date"].dt.date.unique()))
    n_test_dates = max(1, int(len(unique_dates) * test_ratio))
    split_date = unique_dates[-n_test_dates]
    train_df = df.loc[df["race_date"].dt.date < split_date].copy()
    test_df = df.loc[df["race_date"].dt.date >= split_date].copy()
    if train_df.empty or test_df.empty:
        msg = "train/test split が空になった"
        raise ValueError(msg)
    return train_df, test_df


def _feature_columns_for_mode(
    df: pd.DataFrame,
    *,
    model_mode: str,
    aux_feature_profile: str = "full",
) -> list[str]:
    if model_mode == "teacher_aux_blend":
        if aux_feature_profile == "full":
            candidates = [
                "pred_proba",
                "pred_proba_raw",
                "pred_proba_model_raw",
                "pred_proba_rank_aux",
                "odds",
                "popularity",
            ]
        elif aux_feature_profile == "light":
            candidates = [
                "pred_proba",
                "odds",
                "popularity",
            ]
        else:
            msg = f"未知の aux_feature_profile: {aux_feature_profile}"
            raise ValueError(msg)
    elif model_mode == "pure_student":
        candidates = [
            "odds",
            "popularity",
        ]
    elif model_mode == "pure_student_plus":
        candidates = [
            "odds",
            "popularity",
            "log_odds",
            "odds_rank_in_race",
            "odds_pct_in_race",
            "odds_z_in_race",
            "popularity_z_in_race",
            "inv_popularity",
        ]
    else:
        msg = f"未知の model_mode: {model_mode}"
        raise ValueError(msg)

    available = [col for col in candidates if col in df.columns]
    if not available:
        msg = f"利用可能な特徴量がない: model_mode={model_mode}"
        raise ValueError(msg)
    return available


def _build_feature_frame(
    df: pd.DataFrame,
    *,
    model_mode: str,
    aux_feature_profile: str = "full",
) -> tuple[pd.DataFrame, list[str]]:
    out = df.copy()
    out["odds"] = pd.to_numeric(out["odds"], errors="coerce")
    out["popularity"] = pd.to_numeric(out.get("popularity"), errors="coerce")
    if out["popularity"].isna().all():
        out["popularity"] = (
            out.groupby("race_id", as_index=False, group_keys=False)["odds"]
            .rank(method="first", ascending=True)
            .astype(float)
        )
    else:
        odds_rank = out.groupby("race_id", as_index=False, group_keys=False)["odds"].rank(
            method="first", ascending=True
        )
        out["popularity"] = out["popularity"].fillna(odds_rank).astype(float)

    out["log_odds"] = np.log(out["odds"].clip(lower=1e-6))
    out["odds_rank_in_race"] = out.groupby("race_id", as_index=False, group_keys=False)["odds"].rank(
        method="first", ascending=True
    )
    out["odds_pct_in_race"] = out.groupby("race_id", as_index=False, group_keys=False)["odds"].rank(
        method="average", pct=True
    )
    race_odds_mean = out.groupby("race_id")["odds"].transform("mean")
    race_odds_std = out.groupby("race_id")["odds"].transform("std").replace(0.0, np.nan)
    out["odds_z_in_race"] = ((out["odds"] - race_odds_mean) / race_odds_std).fillna(0.0)
    race_pop_mean = out.groupby("race_id")["popularity"].transform("mean")
    race_pop_std = out.groupby("race_id")["popularity"].transform("std").replace(0.0, np.nan)
    out["popularity_z_in_race"] = ((out["popularity"] - race_pop_mean) / race_pop_std).fillna(0.0)
    out["inv_popularity"] = 1.0 / (out["popularity"].clip(lower=0.0) + 1.0)

    features = _feature_columns_for_mode(
        out,
        model_mode=model_mode,
        aux_feature_profile=aux_feature_profile,
    )
    frame = out[features].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    return frame, features


def _build_student_target(
    df: pd.DataFrame,
    *,
    target_mode: str,
    train_ev_clip_max: float,
) -> tuple[np.ndarray, str]:
    if target_mode == "win_label":
        return df["target_win"].to_numpy(dtype=int), "classification"
    if target_mode == "ev_proxy":
        odds = pd.to_numeric(df["odds"], errors="coerce").to_numpy(dtype=float)
        target_win = pd.to_numeric(df["target_win"], errors="coerce").to_numpy(dtype=float)
        ev_proxy = target_win * odds - 1.0
        if train_ev_clip_max > 0.0:
            ev_proxy = np.minimum(ev_proxy, train_ev_clip_max)
        return ev_proxy, "regression"
    msg = f"未知の student_target_mode: {target_mode}"
    raise ValueError(msg)


def _ev_to_proba(ev: np.ndarray, odds: pd.Series) -> np.ndarray:
    odds_np = pd.to_numeric(odds, errors="coerce").to_numpy(dtype=float)
    safe_odds = np.where(odds_np > 1e-6, odds_np, np.nan)
    proba = (ev + 1.0) / safe_odds
    proba = np.where(np.isfinite(proba), proba, 0.0)
    return np.clip(proba, 0.0, 1.0)


def _compute_drawdown_ratio(profit_by_day: pd.Series, *, initial_capital: float = 1_000_000.0) -> float:
    if profit_by_day.empty:
        return 0.0
    equity = initial_capital + profit_by_day.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown.min())


def _scenario_objective_score(
    *,
    scenario: ScenarioMetrics,
    teacher_best: ScenarioMetrics,
    objective_mode: str,
    overbet_lambda: float,
    overbet_target_ratio: float,
    dd_lambda: float,
) -> float:
    if objective_mode == "roi":
        return float(scenario.roi_proxy_corrected)

    if objective_mode != "risk_adjusted":
        msg = f"未知の objective_mode: {objective_mode}"
        raise ValueError(msg)

    n_ratio = (scenario.n_bets / teacher_best.n_bets) if teacher_best.n_bets > 0 else 1.0
    overbet_penalty = max(0.0, n_ratio - overbet_target_ratio)
    dd_worse_penalty = max(0.0, abs(scenario.max_drawdown) - abs(teacher_best.max_drawdown))
    return float(scenario.roi_proxy_corrected - overbet_lambda * overbet_penalty - dd_lambda * dd_worse_penalty)


def _select_best_scenario(
    *,
    scenarios: list[ScenarioMetrics],
    teacher_best: ScenarioMetrics,
    objective_mode: str,
    overbet_lambda: float,
    overbet_target_ratio: float,
    dd_lambda: float,
) -> tuple[ScenarioMetrics, float]:
    if not scenarios:
        msg = "比較対象シナリオが空である"
        raise ValueError(msg)
    best = max(
        scenarios,
        key=lambda s: (
            _scenario_objective_score(
                scenario=s,
                teacher_best=teacher_best,
                objective_mode=objective_mode,
                overbet_lambda=overbet_lambda,
                overbet_target_ratio=overbet_target_ratio,
                dd_lambda=dd_lambda,
            ),
            s.roi_proxy_corrected,
            s.p10_race_roi,
            -abs(s.max_drawdown),
            -s.n_bets,
        ),
    )
    score = _scenario_objective_score(
        scenario=best,
        teacher_best=teacher_best,
        objective_mode=objective_mode,
        overbet_lambda=overbet_lambda,
        overbet_target_ratio=overbet_target_ratio,
        dd_lambda=dd_lambda,
    )
    return best, score


def _evaluate_grid(
    df: pd.DataFrame,
    *,
    proba_col: str,
    ev_thresholds: list[float],
    slippage_rates: list[float],
    min_odds: float,
    max_odds: float,
    max_bets_per_race: int,
    max_total_bets: int = 0,
    ev_clip_max: float = 0.0,
) -> tuple[ScenarioMetrics, list[ScenarioMetrics]]:
    rows: list[ScenarioMetrics] = []
    for slippage in slippage_rates:
        base = df.copy()
        base["odds_adj"] = base["odds"].clip(lower=min_odds, upper=max_odds) * (1.0 - slippage)
        base["ev_adj"] = base[proba_col] * base["odds_adj"] - 1.0
        if ev_clip_max > 0.0:
            base["ev_adj"] = np.minimum(base["ev_adj"], ev_clip_max)
        for threshold in ev_thresholds:
            cand = base.loc[base["ev_adj"] > threshold].copy()
            if cand.empty:
                rows.append(
                    ScenarioMetrics(
                        ev_threshold=float(threshold),
                        slippage_rate=float(slippage),
                        n_bets=0,
                        roi_proxy_corrected=0.0,
                        max_drawdown=0.0,
                        p10_race_roi=0.0,
                        total_profit=0.0,
                    )
                )
                continue
            bets = (
                cand.sort_values(["race_id", "ev_adj", "horse_number"], ascending=[True, False, True])
                .groupby("race_id", as_index=False, group_keys=False)
                .head(max_bets_per_race)
                .copy()
            )
            if max_total_bets > 0 and len(bets) > max_total_bets:
                bets = bets.sort_values(["ev_adj", "race_id", "horse_number"], ascending=[False, True, True]).head(
                    max_total_bets
                )
            bets["bet_amount"] = 100.0
            bets["is_hit"] = (bets["target_win"] == 1).astype(int)
            bets["payout"] = np.where(bets["is_hit"] == 1, bets["odds_adj"] * bets["bet_amount"], 0.0)
            bets["profit"] = bets["payout"] - bets["bet_amount"]
            total_bet = float(bets["bet_amount"].sum())
            total_return = float(bets["payout"].sum())
            roi = total_return / total_bet if total_bet > 0 else 0.0
            race_roi = (
                bets.groupby("race_id", as_index=False)
                .agg(total_bet=("bet_amount", "sum"), total_return=("payout", "sum"))
                .assign(roi=lambda d: d["total_return"] / d["total_bet"])
            )
            p10_race_roi = float(race_roi["roi"].quantile(0.1)) if not race_roi.empty else 0.0
            daily_profit = bets.groupby("race_date", as_index=False)["profit"].sum().sort_values("race_date")["profit"]
            rows.append(
                ScenarioMetrics(
                    ev_threshold=float(threshold),
                    slippage_rate=float(slippage),
                    n_bets=len(bets),
                    roi_proxy_corrected=float(roi),
                    max_drawdown=_compute_drawdown_ratio(daily_profit),
                    p10_race_roi=p10_race_roi,
                    total_profit=float(bets["profit"].sum()),
                )
            )
    best = max(rows, key=lambda r: (r.roi_proxy_corrected, r.n_bets, r.p10_race_roi))
    return best, rows


def main() -> None:
    args = _parse_args()
    predictions_path = Path(args.predictions_path)
    output_dir = Path(args.output_dir) if args.output_dir else _default_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    df = _load_predictions(predictions_path)
    train_df, test_df = _split_train_test(df, test_ratio=float(args.test_ratio))
    model_mode = str(args.model_mode)
    student_target_mode = str(args.student_target_mode)
    aux_feature_profile = str(args.aux_feature_profile)
    teacher_weight_floor = float(args.teacher_weight_floor)
    if teacher_weight_floor < 0.0 or teacher_weight_floor > 1.0:
        msg = f"teacher-weight-floor は 0-1 の範囲が必要: {teacher_weight_floor}"
        raise ValueError(msg)

    x_train, features = _build_feature_frame(
        train_df,
        model_mode=model_mode,
        aux_feature_profile=aux_feature_profile,
    )
    y_train, learner_task = _build_student_target(
        train_df,
        target_mode=student_target_mode,
        train_ev_clip_max=float(args.train_ev_clip_max),
    )
    x_test, _ = _build_feature_frame(
        test_df,
        model_mode=model_mode,
        aux_feature_profile=aux_feature_profile,
    )

    if learner_task == "classification":
        model: lgb.LGBMClassifier | lgb.LGBMRegressor = lgb.LGBMClassifier(
            n_estimators=800,
            learning_rate=0.03,
            num_leaves=63,
            min_child_samples=40,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=int(args.seed),
            objective="binary",
        )
    else:
        regression_objective = str(args.student_regression_objective)
        model = lgb.LGBMRegressor(
            n_estimators=800,
            learning_rate=0.03,
            num_leaves=63,
            min_child_samples=40,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=int(args.seed),
            objective=regression_objective,
            alpha=float(args.student_quantile_alpha) if regression_objective == "quantile" else 0.5,
        )
    model.fit(x_train, y_train)
    if learner_task == "classification":
        test_pred_model = np.clip(model.predict_proba(x_test)[:, 1], 0.0, 1.0)
    else:
        test_pred_raw = model.predict(x_test)
        test_pred_model = _ev_to_proba(np.asarray(test_pred_raw, dtype=float), test_df["odds"])

    ev_thresholds = _parse_float_list(args.ev_thresholds)
    slippage_rates = _parse_float_list(args.slippage_rates)
    blend_weights = _parse_float_list(args.blend_weights)

    test_eval = test_df.copy()
    test_eval["pred_model"] = test_pred_model
    teacher_best, _teacher_grid = _evaluate_grid(
        test_eval,
        proba_col="pred_proba",
        ev_thresholds=ev_thresholds,
        slippage_rates=slippage_rates,
        min_odds=float(args.min_odds),
        max_odds=float(args.max_odds),
        max_bets_per_race=int(args.max_bets_per_race),
        ev_clip_max=float(args.ev_clip_max),
    )

    cap_by_ratio = 0
    if float(args.max_bets_ratio_vs_teacher) > 0.0:
        cap_by_ratio = int(np.floor(teacher_best.n_bets * float(args.max_bets_ratio_vs_teacher)))
    cap_by_abs = int(args.max_total_bets) if int(args.max_total_bets) > 0 else 0
    effective_cap = 0
    if cap_by_abs > 0 and cap_by_ratio > 0:
        effective_cap = min(cap_by_abs, cap_by_ratio)
    elif cap_by_abs > 0:
        effective_cap = cap_by_abs
    elif cap_by_ratio > 0:
        effective_cap = cap_by_ratio

    candidates: list[BlendCandidate] = []
    objective_scores: list[float] = []
    if model_mode == "teacher_aux_blend":
        blend_weights_filtered = [w for w in blend_weights if w >= teacher_weight_floor]
        if not blend_weights_filtered:
            msg = f"teacher-weight-floor={teacher_weight_floor} を満たす blend-weights がない"
            raise ValueError(msg)
        for w in blend_weights_filtered:
            local = test_eval.copy()
            local["pred_blend"] = np.clip(w * local["pred_proba"] + (1.0 - w) * local["pred_model"], 0.0, 1.0)
            _candidate_best_default, rows = _evaluate_grid(
                local,
                proba_col="pred_blend",
                ev_thresholds=ev_thresholds,
                slippage_rates=slippage_rates,
                min_odds=float(args.min_odds),
                max_odds=float(args.max_odds),
                max_bets_per_race=int(args.max_bets_per_race),
                max_total_bets=effective_cap,
                ev_clip_max=float(args.ev_clip_max),
            )
            candidate_best, objective_score = _select_best_scenario(
                scenarios=rows,
                teacher_best=teacher_best,
                objective_mode=str(args.objective_mode),
                overbet_lambda=float(args.objective_overbet_lambda),
                overbet_target_ratio=float(args.objective_overbet_target_ratio),
                dd_lambda=float(args.objective_dd_lambda),
            )
            candidates.append(
                BlendCandidate(
                    blend_weight_teacher=float(w),
                    teacher_best=teacher_best,
                    candidate_best=candidate_best,
                    roi_delta=float(candidate_best.roi_proxy_corrected - teacher_best.roi_proxy_corrected),
                    n_bets_ratio=float(candidate_best.n_bets / teacher_best.n_bets) if teacher_best.n_bets > 0 else 1.0,
                    p10_delta=float(candidate_best.p10_race_roi - teacher_best.p10_race_roi),
                    max_drawdown_delta=float(candidate_best.max_drawdown - teacher_best.max_drawdown),
                )
            )
            objective_scores.append(objective_score)
    else:
        _candidate_best_default, rows = _evaluate_grid(
            test_eval,
            proba_col="pred_model",
            ev_thresholds=ev_thresholds,
            slippage_rates=slippage_rates,
            min_odds=float(args.min_odds),
            max_odds=float(args.max_odds),
            max_bets_per_race=int(args.max_bets_per_race),
            max_total_bets=effective_cap,
            ev_clip_max=float(args.ev_clip_max),
        )
        candidate_best, objective_score = _select_best_scenario(
            scenarios=rows,
            teacher_best=teacher_best,
            objective_mode=str(args.objective_mode),
            overbet_lambda=float(args.objective_overbet_lambda),
            overbet_target_ratio=float(args.objective_overbet_target_ratio),
            dd_lambda=float(args.objective_dd_lambda),
        )
        candidates.append(
            BlendCandidate(
                blend_weight_teacher=0.0,
                teacher_best=teacher_best,
                candidate_best=candidate_best,
                roi_delta=float(candidate_best.roi_proxy_corrected - teacher_best.roi_proxy_corrected),
                n_bets_ratio=float(candidate_best.n_bets / teacher_best.n_bets) if teacher_best.n_bets > 0 else 1.0,
                p10_delta=float(candidate_best.p10_race_roi - teacher_best.p10_race_roi),
                max_drawdown_delta=float(candidate_best.max_drawdown - teacher_best.max_drawdown),
            )
        )
        objective_scores.append(objective_score)

    best_idx = max(
        range(len(candidates)),
        key=lambda i: (
            objective_scores[i],
            candidates[i].roi_delta,
            candidates[i].n_bets_ratio,
            candidates[i].p10_delta,
        ),
    )
    best_candidate = candidates[best_idx]
    best_objective_score = objective_scores[best_idx]
    auc = float(roc_auc_score(test_df["target_win"], test_pred_model))
    ll = float(log_loss(test_df["target_win"], np.clip(test_pred_model, 1e-6, 1.0 - 1e-6)))

    model_path = output_dir / "distill_aux_model.joblib"
    report_path = output_dir / "redesign_report.json"
    test_pred_path = output_dir / "test_predictions.csv"

    joblib.dump(model, model_path)
    report_payload = {
        "predictions_path": str(predictions_path),
        "model_mode": model_mode,
        "aux_feature_profile": aux_feature_profile,
        "teacher_weight_floor": teacher_weight_floor,
        "student_target_mode": student_target_mode,
        "student_learner_task": learner_task,
        "student_regression_objective": str(args.student_regression_objective),
        "student_quantile_alpha": float(args.student_quantile_alpha),
        "train_ev_clip_max": float(args.train_ev_clip_max),
        "features": features,
        "max_total_bets": effective_cap,
        "max_total_bets_by_abs": cap_by_abs,
        "max_total_bets_by_ratio": cap_by_ratio,
        "ev_clip_max": float(args.ev_clip_max),
        "objective_mode": str(args.objective_mode),
        "objective_overbet_lambda": float(args.objective_overbet_lambda),
        "objective_overbet_target_ratio": float(args.objective_overbet_target_ratio),
        "objective_dd_lambda": float(args.objective_dd_lambda),
        "best_objective_score": best_objective_score,
        "auc": auc,
        "logloss": ll,
        "teacher_best": asdict(teacher_best),
        "best_candidate": asdict(best_candidate),
        "all_candidates": [asdict(c) for c in candidates],
    }
    report_path.write_text(json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    test_out = test_df[["race_id", "horse_number", "race_date", "pred_proba", "odds", "target_win"]].copy()
    test_out["pred_model"] = test_pred_model
    if model_mode == "teacher_aux_blend":
        test_out["pred_blend_best"] = np.clip(
            best_candidate.blend_weight_teacher * test_out["pred_proba"]
            + (1.0 - best_candidate.blend_weight_teacher) * test_out["pred_model"],
            0.0,
            1.0,
        )
    else:
        test_out["pred_blend_best"] = np.clip(test_out["pred_model"], 0.0, 1.0)
    test_out.to_csv(test_pred_path, index=False)

    logger.info(
        "P3-5 predictions 再設計完了",
        output_dir=str(output_dir),
        model_mode=model_mode,
        student_target_mode=student_target_mode,
        auc=auc,
        logloss=ll,
        best_blend_weight=best_candidate.blend_weight_teacher,
        roi_delta=best_candidate.roi_delta,
        n_bets_ratio=best_candidate.n_bets_ratio,
    )


if __name__ == "__main__":
    main()
