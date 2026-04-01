"""P3-5 Step3: 蒸留モデルの受入判定を実施する."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import joblib
import numpy as np
import pandas as pd
import structlog

logger = structlog.get_logger()


class DistillPredictor(Protocol):
    def predict(self, x: pd.DataFrame) -> np.ndarray: ...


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
class AcceptanceResult:
    roi_delta: float
    n_bets_ratio: float
    p10_race_roi_delta: float
    max_drawdown_delta: float
    pass_roi: bool
    pass_n_bets: bool
    pass_p10: bool
    pass_overall: bool


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P3-5 蒸留受入判定を実行する")
    parser.add_argument(
        "--dataset-path",
        default="artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv",
        help="評価対象データセット",
    )
    parser.add_argument(
        "--distill-run-dir",
        default="artifacts/models/p3_5_distill_baseline/20260331-101110",
        help="蒸留モデル成果物ディレクトリ",
    )
    parser.add_argument(
        "--test-ratio",
        type=float,
        default=0.2,
        help="末尾期間をテストに割り当てる比率",
    )
    parser.add_argument(
        "--max-bets-per-race",
        type=int,
        default=1,
        help="1レースあたり最大採択件数",
    )
    parser.add_argument(
        "--ev-thresholds",
        default="0.0,0.03,0.05,0.08,0.10",
        help="EV 閾値グリッド",
    )
    parser.add_argument(
        "--slippage-rates",
        default="0.0,0.01,0.02,0.03",
        help="スリッページ率グリッド",
    )
    parser.add_argument(
        "--min-odds",
        type=float,
        default=1.0,
        help="採択最小オッズ",
    )
    parser.add_argument(
        "--max-odds",
        type=float,
        default=100.0,
        help="採択最大オッズ",
    )
    parser.add_argument(
        "--roi-delta-min",
        type=float,
        default=-0.02,
        help="ROI 差分下限 (distill - teacher)",
    )
    parser.add_argument(
        "--n-bets-ratio-min",
        type=float,
        default=0.9,
        help="件数比下限 (distill / teacher)",
    )
    parser.add_argument(
        "--p10-delta-min",
        type=float,
        default=-0.02,
        help="下位分位 ROI 差分下限 (distill - teacher)",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="判定結果 JSON 出力先",
    )
    return parser.parse_args()


def _default_output_json() -> Path:
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return Path(f"artifacts/backtest/p3_5_distillation_acceptance_{ts}.json")


def _parse_float_list(raw: str) -> list[float]:
    values = [float(token.strip()) for token in raw.split(",") if token.strip()]
    if not values:
        msg = "グリッド指定が空である"
        raise ValueError(msg)
    return values


def _load_dataset(path: Path) -> pd.DataFrame:
    if not path.exists():
        msg = f"dataset が存在しない: {path}"
        raise FileNotFoundError(msg)
    df = pd.read_csv(path)
    required = {"race_id", "horse_number", "race_date", "pred_proba", "target_win", "odds_t30"}
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"必須列不足: {missing}"
        raise ValueError(msg)
    out = df.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce")
    out["race_date"] = pd.to_datetime(out["race_date"], errors="coerce")
    out["pred_proba"] = pd.to_numeric(out["pred_proba"], errors="coerce")
    out["target_win"] = pd.to_numeric(out["target_win"], errors="coerce")
    out["odds_t30"] = pd.to_numeric(out["odds_t30"], errors="coerce")
    out = out.dropna(subset=["race_id", "horse_number", "race_date", "pred_proba", "target_win", "odds_t30"])
    out["horse_number"] = out["horse_number"].astype(int)
    out["target_win"] = out["target_win"].astype(int)
    return out


def _split_test(df: pd.DataFrame, *, test_ratio: float) -> pd.DataFrame:
    if not 0.0 < test_ratio < 0.5:
        msg = f"test-ratio は 0.0 より大きく 0.5 未満が必要: {test_ratio}"
        raise ValueError(msg)
    unique_dates = np.array(sorted(df["race_date"].dt.date.unique()))
    n_test_dates = max(1, int(len(unique_dates) * test_ratio))
    split_date = unique_dates[-n_test_dates]
    out = df.loc[df["race_date"].dt.date >= split_date].copy()
    if out.empty:
        msg = "テスト分割後のデータが空である"
        raise ValueError(msg)
    return out


def _load_distill_artifacts(run_dir: Path) -> tuple[DistillPredictor, list[str], str]:
    model_path = run_dir / "distill_lgbm.joblib"
    feature_cols_path = run_dir / "feature_columns.json"
    metrics_path = run_dir / "metrics.json"
    if not model_path.exists() or not feature_cols_path.exists() or not metrics_path.exists():
        msg = f"蒸留成果物が不足している: {run_dir}"
        raise FileNotFoundError(msg)
    model = joblib.load(model_path)
    feature_cols = json.loads(feature_cols_path.read_text(encoding="utf-8"))
    if not isinstance(feature_cols, list) or not feature_cols:
        msg = "feature_columns.json が不正である"
        raise ValueError(msg)
    metrics_payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    target_mode = str(metrics_payload.get("target_mode", "pred_proba"))
    if target_mode not in {"pred_proba", "ev_proxy", "hybrid_teacher_label"}:
        msg = f"未知の target_mode: {target_mode}"
        raise ValueError(msg)
    return model, [str(col) for col in feature_cols], target_mode


def _predict_distill(
    df: pd.DataFrame, *, model: DistillPredictor, feature_cols: list[str], target_mode: str
) -> np.ndarray:
    x = df.copy()
    for col in feature_cols:
        if col not in x.columns:
            x[col] = np.nan
    x_model = x[feature_cols].apply(pd.to_numeric, errors="coerce")
    pred_target = np.asarray(model.predict(x_model), dtype=float)
    if target_mode in {"pred_proba", "hybrid_teacher_label"}:
        return np.clip(pred_target, 0.0, 1.0)
    odds = pd.to_numeric(df.get("odds_t30"), errors="coerce").fillna(0.0).clip(lower=0.0).to_numpy(dtype=float)
    proba = np.divide(pred_target + 1.0, np.maximum(odds, 1e-6))
    return np.clip(proba, 0.0, 1.0)


def _compute_drawdown_ratio(
    profit_by_day: pd.Series,
    *,
    initial_capital: float = 1_000_000.0,
) -> float:
    if profit_by_day.empty:
        return 0.0
    equity = initial_capital + profit_by_day.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown.min())


def _evaluate_grid(
    df: pd.DataFrame,
    *,
    proba_col: str,
    ev_thresholds: list[float],
    slippage_rates: list[float],
    min_odds: float,
    max_odds: float,
    max_bets_per_race: int,
) -> tuple[ScenarioMetrics, list[ScenarioMetrics]]:
    all_rows: list[ScenarioMetrics] = []
    for slippage in slippage_rates:
        odds_adj = df["odds_t30"].clip(lower=min_odds, upper=max_odds) * (1.0 - slippage)
        base = df.copy()
        base["odds_adj"] = odds_adj
        base["ev_adj"] = base[proba_col] * base["odds_adj"] - 1.0
        for threshold in ev_thresholds:
            cand = base[base["ev_adj"] > threshold].copy()
            if cand.empty:
                row = ScenarioMetrics(
                    ev_threshold=float(threshold),
                    slippage_rate=float(slippage),
                    n_bets=0,
                    roi_proxy_corrected=0.0,
                    max_drawdown=0.0,
                    p10_race_roi=0.0,
                    total_profit=0.0,
                )
                all_rows.append(row)
                continue
            bets = (
                cand.sort_values(["race_id", "ev_adj", "horse_number"], ascending=[True, False, True])
                .groupby("race_id", as_index=False, group_keys=False)
                .head(max_bets_per_race)
                .copy()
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
            row = ScenarioMetrics(
                ev_threshold=float(threshold),
                slippage_rate=float(slippage),
                n_bets=len(bets),
                roi_proxy_corrected=float(roi),
                max_drawdown=_compute_drawdown_ratio(daily_profit),
                p10_race_roi=p10_race_roi,
                total_profit=float(bets["profit"].sum()),
            )
            all_rows.append(row)
    best = max(all_rows, key=lambda r: (r.roi_proxy_corrected, r.n_bets, r.p10_race_roi))
    return best, all_rows


def _judge_acceptance(
    teacher: ScenarioMetrics,
    distill: ScenarioMetrics,
    *,
    roi_delta_min: float,
    n_bets_ratio_min: float,
    p10_delta_min: float,
) -> AcceptanceResult:
    roi_delta = float(distill.roi_proxy_corrected - teacher.roi_proxy_corrected)
    n_bets_ratio = float(distill.n_bets / teacher.n_bets) if teacher.n_bets > 0 else 1.0
    p10_delta = float(distill.p10_race_roi - teacher.p10_race_roi)
    max_drawdown_delta = float(distill.max_drawdown - teacher.max_drawdown)
    pass_roi = roi_delta >= roi_delta_min
    pass_n_bets = n_bets_ratio >= n_bets_ratio_min
    pass_p10 = p10_delta >= p10_delta_min
    return AcceptanceResult(
        roi_delta=roi_delta,
        n_bets_ratio=n_bets_ratio,
        p10_race_roi_delta=p10_delta,
        max_drawdown_delta=max_drawdown_delta,
        pass_roi=pass_roi,
        pass_n_bets=pass_n_bets,
        pass_p10=pass_p10,
        pass_overall=bool(pass_roi and pass_n_bets and pass_p10),
    )


def main() -> None:
    args = _parse_args()
    dataset_path = Path(args.dataset_path)
    run_dir = Path(args.distill_run_dir)
    output_json = Path(args.output_json) if args.output_json else _default_output_json()
    output_json.parent.mkdir(parents=True, exist_ok=True)

    df = _load_dataset(dataset_path)
    test_df = _split_test(df, test_ratio=float(args.test_ratio))
    model, feature_cols, target_mode = _load_distill_artifacts(run_dir)
    test_df = test_df.copy()
    test_df["pred_distill"] = _predict_distill(test_df, model=model, feature_cols=feature_cols, target_mode=target_mode)

    ev_thresholds = _parse_float_list(args.ev_thresholds)
    slippage_rates = _parse_float_list(args.slippage_rates)
    teacher_best, teacher_grid = _evaluate_grid(
        test_df,
        proba_col="pred_proba",
        ev_thresholds=ev_thresholds,
        slippage_rates=slippage_rates,
        min_odds=float(args.min_odds),
        max_odds=float(args.max_odds),
        max_bets_per_race=int(args.max_bets_per_race),
    )
    distill_best, distill_grid = _evaluate_grid(
        test_df,
        proba_col="pred_distill",
        ev_thresholds=ev_thresholds,
        slippage_rates=slippage_rates,
        min_odds=float(args.min_odds),
        max_odds=float(args.max_odds),
        max_bets_per_race=int(args.max_bets_per_race),
    )
    acceptance = _judge_acceptance(
        teacher_best,
        distill_best,
        roi_delta_min=float(args.roi_delta_min),
        n_bets_ratio_min=float(args.n_bets_ratio_min),
        p10_delta_min=float(args.p10_delta_min),
    )

    payload = {
        "dataset_path": str(dataset_path),
        "distill_run_dir": str(run_dir),
        "distill_target_mode": target_mode,
        "test_ratio": float(args.test_ratio),
        "max_bets_per_race": int(args.max_bets_per_race),
        "ev_thresholds": ev_thresholds,
        "slippage_rates": slippage_rates,
        "teacher_best": asdict(teacher_best),
        "distill_best": asdict(distill_best),
        "acceptance": asdict(acceptance),
        "teacher_grid": [asdict(row) for row in teacher_grid],
        "distill_grid": [asdict(row) for row in distill_grid],
    }
    output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "P3-5 受入判定を完了",
        output_json=str(output_json),
        pass_overall=acceptance.pass_overall,
        acceptance=asdict(acceptance),
    )


if __name__ == "__main__":
    main()
