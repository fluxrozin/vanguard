"""P3-5 Step2: 蒸留(単一モデル化)ベースライン実験を実行する."""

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
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

logger = structlog.get_logger()


@dataclass(frozen=True)
class DistillMetrics:
    n_rows_train: int
    n_rows_test: int
    n_features: int
    mae: float
    rmse: float
    r2: float
    mean_pred: float
    mean_target: float
    top1_match_rate: float


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P3-5 蒸留ベースライン実験を実行する")
    parser.add_argument(
        "--dataset-path",
        default="artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv",
        help="学習データセット CSV パス",
    )
    parser.add_argument(
        "--test-ratio",
        type=float,
        default=0.2,
        help="末尾期間をテストに割り当てる比率(0.0-0.5)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="乱数 seed",
    )
    parser.add_argument(
        "--objective",
        choices=("regression", "quantile"),
        default="regression",
        help="回帰目的関数",
    )
    parser.add_argument(
        "--quantile-alpha",
        type=float,
        default=0.9,
        help="objective=quantile 時の alpha",
    )
    parser.add_argument(
        "--weight-mode",
        choices=("none", "ev_tail"),
        default="none",
        help="学習重み付け方式",
    )
    parser.add_argument(
        "--target-mode",
        choices=("pred_proba", "ev_proxy", "hybrid_teacher_label"),
        default="pred_proba",
        help="蒸留ターゲット定義",
    )
    parser.add_argument(
        "--hybrid-label-weight",
        type=float,
        default=0.25,
        help="target-mode=hybrid_teacher_label 時のラベル混合比率",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="成果物出力先。未指定時は artifacts/models 配下に自動生成する",
    )
    return parser.parse_args()


def _default_output_dir() -> Path:
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return Path(f"artifacts/models/p3_5_distill_baseline/{ts}")


def _forbidden_feature_columns() -> set[str]:
    # P3-5 Step1 のデータ契約に基づき、リーク列と教師列を除外する。
    return {
        "race_id",
        "horse_number",
        "race_date",
        "pred_proba",
        "pred_proba_raw",
        "pred_proba_model_raw",
        "pred_proba_rank_aux",
        "target_win",
        "target_show",
        "target_return",
        "is_profitable_bet",
        "post_final_position",
        "win_payout",
        "place_payout",
        "raw_return",
        "base_ev",
        "pred_rank",
        "base_pred_proba_rank",
        "rank_gap",
        "confidence_gap",
        "confidence_gap_rank_pct",
    }


def _load_dataset(path: Path) -> pd.DataFrame:
    if not path.exists():
        msg = f"dataset が存在しない: {path}"
        raise FileNotFoundError(msg)
    df = pd.read_csv(path)
    required = {"race_id", "horse_number", "race_date", "pred_proba"}
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"必須列不足: {missing}"
        raise ValueError(msg)
    out = df.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["race_date"] = pd.to_datetime(out["race_date"], errors="coerce")
    out["pred_proba"] = pd.to_numeric(out["pred_proba"], errors="coerce")
    out = out.dropna(subset=["race_id", "race_date", "pred_proba"])
    out = out[(out["pred_proba"] >= 0.0) & (out["pred_proba"] <= 1.0)].copy()
    return out


def _build_feature_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    forbidden = _forbidden_feature_columns()
    numeric_cols = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]
    feature_cols = [col for col in numeric_cols if col not in forbidden]
    if not feature_cols:
        msg = "利用可能な特徴量がない"
        raise ValueError(msg)
    x = df[feature_cols].copy()
    for col in feature_cols:
        x[col] = pd.to_numeric(x[col], errors="coerce")
    return x, feature_cols


def _split_by_date(
    df: pd.DataFrame, x: pd.DataFrame, *, test_ratio: float
) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray, np.ndarray, pd.DataFrame]:
    if not 0.0 < test_ratio < 0.5:
        msg = f"test-ratio は 0.0 より大きく 0.5 未満が必要: {test_ratio}"
        raise ValueError(msg)
    unique_dates = np.array(sorted(df["race_date"].dt.date.unique()))
    if len(unique_dates) < 10:
        msg = f"日付バリエーションが不足している: {len(unique_dates)}"
        raise ValueError(msg)
    n_test_dates = max(1, int(len(unique_dates) * test_ratio))
    split_date = unique_dates[-n_test_dates]
    is_test = df["race_date"].dt.date >= split_date
    train_df = df.loc[~is_test].copy()
    test_df = df.loc[is_test].copy()
    x_train = x.loc[~is_test].copy()
    x_test = x.loc[is_test].copy()
    y_train = train_df["pred_proba"].to_numpy(dtype=float)
    y_test = test_df["pred_proba"].to_numpy(dtype=float)
    if len(train_df) == 0 or len(test_df) == 0:
        msg = "train/test の分割に失敗した"
        raise ValueError(msg)
    return x_train, x_test, y_train, y_test, test_df


def _build_sample_weight(
    df: pd.DataFrame,
    *,
    mode: str,
) -> np.ndarray | None:
    if mode == "none":
        return None
    if mode != "ev_tail":
        msg = f"未知の weight_mode: {mode}"
        raise ValueError(msg)
    odds = pd.to_numeric(df.get("odds_confirmed"), errors="coerce")
    if odds.isna().all():
        odds = pd.to_numeric(df.get("odds_t30"), errors="coerce")
    odds = odds.fillna(0.0).clip(lower=0.0)
    teacher = pd.to_numeric(df["pred_proba"], errors="coerce").fillna(0.0).clip(lower=0.0, upper=1.0)
    ev_proxy = (teacher * odds).clip(lower=0.0)
    weight = 1.0 + ev_proxy.to_numpy(dtype=float)
    return np.clip(weight, 1.0, 20.0)


def _resolve_odds_series(df: pd.DataFrame) -> pd.Series:
    odds = pd.to_numeric(df.get("odds_confirmed"), errors="coerce")
    if odds.isna().all():
        odds = pd.to_numeric(df.get("odds_t30"), errors="coerce")
    return odds.fillna(0.0).clip(lower=0.0)


def _build_target(
    df: pd.DataFrame,
    *,
    mode: str,
    hybrid_label_weight: float = 0.25,
) -> np.ndarray:
    teacher = pd.to_numeric(df["pred_proba"], errors="coerce").fillna(0.0).clip(lower=0.0, upper=1.0)
    if mode == "pred_proba":
        return teacher.to_numpy(dtype=float)
    if mode == "ev_proxy":
        odds = _resolve_odds_series(df)
        # EV 指向ターゲット。下限を -1.0 (必敗) でクリップする。
        target = teacher * odds - 1.0
        return target.clip(lower=-1.0, upper=20.0).to_numpy(dtype=float)
    if mode == "hybrid_teacher_label":
        if not 0.0 <= hybrid_label_weight <= 1.0:
            msg = f"hybrid_label_weight は 0.0 以上 1.0 以下が必要: {hybrid_label_weight}"
            raise ValueError(msg)
        label = pd.to_numeric(df.get("target_win"), errors="coerce").fillna(0.0).clip(lower=0.0, upper=1.0)
        target = (1.0 - hybrid_label_weight) * teacher + hybrid_label_weight * label
        return target.clip(lower=0.0, upper=1.0).to_numpy(dtype=float)
    msg = f"未知の target_mode: {mode}"
    raise ValueError(msg)


def _to_proba_from_target(
    pred_target: np.ndarray,
    df: pd.DataFrame,
    *,
    mode: str,
) -> np.ndarray:
    if mode in {"pred_proba", "hybrid_teacher_label"}:
        return np.clip(pred_target, 0.0, 1.0)
    if mode == "ev_proxy":
        odds = _resolve_odds_series(df).to_numpy(dtype=float)
        proba = np.divide(pred_target + 1.0, np.maximum(odds, 1e-6))
        return np.clip(proba, 0.0, 1.0)
    msg = f"未知の target_mode: {mode}"
    raise ValueError(msg)


def _top1_match_rate(test_df: pd.DataFrame, pred: np.ndarray) -> float:
    out = test_df[["race_id", "horse_number", "pred_proba"]].copy()
    out["pred_distill"] = pred
    teacher_top = (
        out.sort_values(["race_id", "pred_proba", "horse_number"], ascending=[True, False, True])
        .groupby("race_id", as_index=False)
        .first()[["race_id", "horse_number"]]
        .rename(columns={"horse_number": "teacher_top_horse"})
    )
    distill_top = (
        out.sort_values(["race_id", "pred_distill", "horse_number"], ascending=[True, False, True])
        .groupby("race_id", as_index=False)
        .first()[["race_id", "horse_number"]]
        .rename(columns={"horse_number": "distill_top_horse"})
    )
    merged = teacher_top.merge(distill_top, on="race_id", how="inner")
    if merged.empty:
        return 0.0
    return float((merged["teacher_top_horse"] == merged["distill_top_horse"]).mean())


def main() -> None:
    args = _parse_args()
    dataset_path = Path(args.dataset_path)
    output_dir = Path(args.output_dir) if args.output_dir else _default_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    df = _load_dataset(dataset_path)
    x, feature_cols = _build_feature_frame(df)
    x_train, x_test, _unused_y_train, _unused_y_test, test_df = _split_by_date(df, x, test_ratio=float(args.test_ratio))
    train_df = df.loc[x_train.index].copy()
    y_train = _build_target(
        train_df,
        mode=str(args.target_mode),
        hybrid_label_weight=float(args.hybrid_label_weight),
    )
    y_test_target = _build_target(
        test_df,
        mode=str(args.target_mode),
        hybrid_label_weight=float(args.hybrid_label_weight),
    )
    y_test_teacher = pd.to_numeric(test_df["pred_proba"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
    sample_weight = _build_sample_weight(df.loc[x_train.index], mode=str(args.weight_mode))

    if str(args.objective) == "quantile":
        model = lgb.LGBMRegressor(
            n_estimators=900,
            learning_rate=0.03,
            max_depth=-1,
            num_leaves=63,
            min_child_samples=40,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=int(args.seed),
            objective="quantile",
            alpha=float(args.quantile_alpha),
        )
    else:
        model = lgb.LGBMRegressor(
            n_estimators=900,
            learning_rate=0.03,
            max_depth=-1,
            num_leaves=63,
            min_child_samples=40,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=int(args.seed),
            objective="regression",
        )
    model.fit(x_train, y_train, sample_weight=sample_weight)
    pred_test_target = model.predict(x_test)
    pred_test_proba = _to_proba_from_target(pred_test_target, test_df, mode=str(args.target_mode))

    metrics = DistillMetrics(
        n_rows_train=len(x_train),
        n_rows_test=len(x_test),
        n_features=len(feature_cols),
        mae=float(mean_absolute_error(y_test_target, pred_test_target)),
        rmse=float(np.sqrt(mean_squared_error(y_test_target, pred_test_target))),
        r2=float(r2_score(y_test_target, pred_test_target)),
        mean_pred=float(np.mean(pred_test_target)),
        mean_target=float(np.mean(y_test_target)),
        top1_match_rate=_top1_match_rate(test_df, pred_test_proba),
    )

    model_path = output_dir / "distill_lgbm.joblib"
    feature_cols_path = output_dir / "feature_columns.json"
    metrics_path = output_dir / "metrics.json"
    test_pred_path = output_dir / "test_predictions.csv"

    joblib.dump(model, model_path)
    feature_cols_path.write_text(json.dumps(feature_cols, ensure_ascii=False, indent=2), encoding="utf-8")
    metrics_payload = {
        "dataset_path": str(dataset_path),
        "test_ratio": float(args.test_ratio),
        "seed": int(args.seed),
        "objective": str(args.objective),
        "quantile_alpha": float(args.quantile_alpha),
        "weight_mode": str(args.weight_mode),
        "target_mode": str(args.target_mode),
        "hybrid_label_weight": float(args.hybrid_label_weight),
        "metrics": asdict(metrics),
    }
    metrics_path.write_text(json.dumps(metrics_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    pred_df = test_df[["race_id", "horse_number", "race_date", "pred_proba"]].copy()
    pred_df["pred_distill_target"] = pred_test_target
    pred_df["pred_distill"] = pred_test_proba
    pred_df["teacher_pred_proba"] = y_test_teacher
    pred_df.to_csv(test_pred_path, index=False)

    logger.info(
        "P3-5 蒸留ベースライン完了",
        output_dir=str(output_dir),
        model_path=str(model_path),
        metrics=asdict(metrics),
    )


if __name__ == "__main__":
    main()
