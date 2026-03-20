"""3-B: ニッチ市場の探索.

Phase A-3a の Walk-Forward 予測結果を条件別にスライスし、
市場が非効率になりやすい条件を特定する。
多重検定補正 (Benjamini-Hochberg FDR) を適用して偽陽性を制御する。
"""

import sys
from dataclasses import dataclass, field
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from scipy import stats
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import log_loss

from vanguard.analysis.data_loader import build_backtest_dataframe
from vanguard.analysis.features import (
    build_features,
    compute_target_encoding,
    get_target_encoding_columns,
)
from vanguard.config import settings_analysis

logger = structlog.get_logger()

PREDICTIONS_DIR = Path(__file__).parent / "output"

TIER0_FEATURES_35 = [
    "horse_win_rate",
    "horse_show_rate",
    "horse_total_starts",
    "horse_front_runner_prob",
    "horse_course_show_rate",
    "horse_course_starts",
    "horse_race_count",
    "jockey_career_win_rate",
    "jockey_career_starts",
    "jockey_year_win_rate",
    "jockey_year_starts",
    "jockey_course_win_rate",
    "jockey_course_starts",
    "trainer_career_win_rate",
    "trainer_career_starts",
    "prev_position",
    "prev_last_3f",
    "prev_speed_figure",
    "interval_days",
    "distance",
    "starter_count",
    "bracket_number",
    "horse_number",
    "impost_weight",
    "body_weight",
    "signed_weight_diff",
    "horse_age",
    "post_dm_rank",
    "track_type",
    "track_condition_ord",
    "sex_encoded",
    "jockey_course_edge",
    "ability_vs_market",
    "front_runner_short_straight",
]

QUARTERLY_FOLDS = [
    ("2024-01-01", "2024-03-31"),
    ("2024-04-01", "2024-06-30"),
    ("2024-07-01", "2024-09-30"),
    ("2024-10-01", "2024-12-31"),
    ("2025-01-01", "2025-03-31"),
    ("2025-04-01", "2025-06-30"),
    ("2025-07-01", "2025-09-30"),
    ("2025-10-01", "2025-12-31"),
    ("2026-01-01", "2026-02-28"),
]

TRAIN_START = pd.Timestamp("2020-01-01")

METADATA_COLS = [
    "race_id",
    "horse_number",
    "race_date",
    "odds",
    "popularity",
    "post_final_position",
    "win_payout",
    "place_payout",
    "track_type",
    "track_condition_ord",
    "distance",
    "starter_count",
    "horse_age",
    "sex_encoded",
]


@dataclass
class FoldMetrics:
    """1 フォールドの評価指標."""

    fold_id: int
    test_start: str
    test_end: str
    n_train: int
    n_test: int
    logloss_cal: float
    importances: dict[str, float] = field(default_factory=dict)


def prepare_data() -> pd.DataFrame:
    """バックテスト用 DataFrame を構築する."""
    logger.info("データロード開始")
    df = build_backtest_dataframe()
    df = build_features(df)

    if "prev_speed_figure" not in df.columns:
        df["prev_speed_figure"] = np.nan

    df["target_win"] = (df["post_final_position"] == 1).astype(int)
    df["target_top3"] = (df["post_final_position"] <= 3).astype(int)
    df["race_date"] = pd.to_datetime(df["race_date"])

    # メタデータ: grade_cd (元の DataFrame に存在する場合)
    if "grade_cd" in df.columns:
        grade_map = {
            "A": "G1",
            "B": "G2",
            "C": "G3",
            "D": "OP",
            "E": "3勝",
            "F": "2勝",
            "G": "1勝",
            "H": "未勝利",
            "L": "新馬",
        }
        df["grade_label"] = df["grade_cd"].map(grade_map).fillna("other")
    else:
        df["grade_label"] = "unknown"

    # race_number を race_id から抽出 (末尾2桁)
    df["race_number"] = df["race_id"].astype(str).str[-2:].astype(int)

    # 季節
    df["month"] = df["race_date"].dt.month
    df["season"] = pd.cut(
        df["month"],
        bins=[0, 3, 6, 9, 12],
        labels=["冬(1-3)", "春(4-6)", "夏(7-9)", "秋(10-12)"],
    )

    # カテゴリ化
    df["distance_cat"] = pd.cut(
        df["distance"],
        bins=[0, 1200, 1600, 2000, 2400, 9999],
        labels=["~1200", "1201-1600", "1601-2000", "2001-2400", "2401+"],
    )
    df["field_size_cat"] = pd.cut(
        df["starter_count"],
        bins=[0, 10, 14, 99],
        labels=["少頭数(~10)", "中頭数(11-14)", "多頭数(15+)"],
    )
    df["track_cond_label"] = df["track_condition_ord"].map({0: "良", 1: "稍重", 2: "重", 3: "不良"}).fillna("不明")
    df["track_type_label"] = df["track_type"].map({0: "芝", 1: "ダート"}).fillna("不明")

    logger.info("データ準備完了", rows=len(df), columns=len(df.columns))
    return df


def run_walk_forward(
    df: pd.DataFrame,
    target_col: str,
) -> pd.DataFrame:
    """拡張ウィンドウ Walk-Forward を実行し、メタデータ付き予測を返す."""
    te_cols = get_target_encoding_columns()
    available = [c for c in TIER0_FEATURES_35 if c in df.columns]
    all_cols = available + te_cols

    logger.info("Walk-Forward 開始", target=target_col, n_features=len(available))

    all_preds: list[pd.DataFrame] = []

    for fold_id, (ts, te) in enumerate(QUARTERLY_FOLDS):
        test_start = pd.Timestamp(ts)
        test_end = pd.Timestamp(te)

        train_mask = (df["race_date"] >= TRAIN_START) & (df["race_date"] < test_start)
        test_mask = (df["race_date"] >= test_start) & (df["race_date"] <= test_end)

        train_df = df[train_mask].copy()
        test_df = df[test_mask].copy()

        if len(train_df) < 1000 or len(test_df) == 0:
            continue

        train_df = compute_target_encoding(train_df, train_df, target_col)
        test_df = compute_target_encoding(train_df, test_df, target_col)

        train_dates = sorted(train_df["race_date"].unique())
        n_calib = max(1, int(len(train_dates) * 0.2))
        calib_dates = set(train_dates[-n_calib:])
        fit_mask = ~train_df["race_date"].isin(calib_dates)
        calib_mask = train_df["race_date"].isin(calib_dates)

        fit_df = train_df[fit_mask]
        calib_df = train_df[calib_mask]
        if len(fit_df) < 500:
            fit_df = train_df
            calib_df = train_df

        model = lgb.LGBMClassifier(  # ty: ignore[possibly-missing-attribute]
            objective="binary",
            metric="binary_logloss",
            verbosity=-1,
            n_estimators=500,
            learning_rate=0.05,
            max_depth=6,
            num_leaves=31,
            min_child_samples=50,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(
            fit_df[all_cols],
            fit_df[target_col],
            eval_set=[(test_df[all_cols], test_df[target_col])],
            callbacks=[lgb.log_evaluation(period=0)],
        )

        pred_raw = model.predict_proba(test_df[all_cols])[:, 1]

        calib_pred = model.predict_proba(calib_df[all_cols])[:, 1]
        iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
        iso.fit(calib_pred, calib_df[target_col].values)
        pred_cal = iso.predict(pred_raw)

        ll_cal = log_loss(test_df[target_col], pred_cal)

        extra = [
            target_col,
            "grade_label",
            "race_number",
            "season",
            "distance_cat",
            "field_size_cat",
            "track_cond_label",
            "track_type_label",
            "weather_cd",
        ]
        keep_cols = [c for c in [*METADATA_COLS, *extra] if c in test_df.columns]

        pred_df = test_df[keep_cols].copy()
        pred_df["pred_proba"] = pred_cal

        all_preds.append(pred_df)
        logger.info(
            f"Fold {fold_id}: {ts} ~ {te}",
            n_train=len(train_df),
            n_test=len(test_df),
            ll_cal=f"{ll_cal:.4f}",
        )

    if not all_preds:
        logger.error("全フォールドが空")
        sys.exit(1)

    predictions = pd.concat(all_preds, ignore_index=True)
    logger.info("Walk-Forward 完了", total=len(predictions))
    return predictions


def evaluate_slice(
    bet: pd.DataFrame,
    bet_type: str = "win",
    base_p: float = 0.10,
) -> dict | None:
    """1 スライスの ROI を算出する."""
    cfg = settings_analysis
    n_bets = len(bet)
    if n_bets < 30:
        return None

    if bet_type == "win":
        is_hit = bet["post_final_position"] == 1
        capped = bet["odds"].clip(upper=cfg.odds_cap)
        roi_raw = float(bet["win_payout"].sum() / (n_bets * 100))
        roi_085 = float(np.sum(is_hit.values * capped.values * cfg.alpha_strict)) / n_bets
        roi_090 = float(np.sum(is_hit.values * capped.values * cfg.alpha_standard)) / n_bets
    else:
        is_hit = bet["post_final_position"] <= 3
        roi_raw = float(bet["place_payout"].sum() / (n_bets * 100))
        capped = bet["odds"].clip(upper=cfg.odds_cap)
        odds_ratio = (capped.values / bet["odds"].values.clip(min=0.01)).astype(float)
        roi_085 = float(np.sum(bet["place_payout"].values * odds_ratio * cfg.alpha_strict) / 100) / n_bets
        roi_090 = float(np.sum(bet["place_payout"].values * odds_ratio * cfg.alpha_standard) / 100) / n_bets

    n_hits = int(is_hit.sum())
    hit_rate = n_hits / n_bets

    p_val = float(stats.binomtest(n_hits, n_bets, base_p, alternative="greater").pvalue)

    per_bet = (
        np.where(
            is_hit.values,
            capped.values * cfg.alpha_strict - 1.0,
            -1.0,
        )
        if bet_type == "win"
        else (bet["place_payout"].values * odds_ratio * cfg.alpha_strict / 100 - 1.0)
    )
    daily = pd.Series(per_bet, index=bet.index).groupby(pd.to_datetime(bet["race_date"])).sum()
    sharpe = float(daily.mean() / daily.std()) if len(daily) > 1 and daily.std() > 0 else 0.0

    return {
        "n_bets": n_bets,
        "n_hits": n_hits,
        "hit_rate": hit_rate,
        "ROI_raw": roi_raw,
        "ROI_085": roi_085,
        "ROI_090": roi_090,
        "p_value": p_val,
        "sharpe": sharpe,
    }


def run_niche_analysis(
    preds: pd.DataFrame,
    target_col: str,
    bet_type: str,
) -> pd.DataFrame:
    """条件別にスライスして ROI を算出する."""
    slicing_dims: dict[str, list[str]] = {}

    for dim in [
        "track_type_label",
        "track_cond_label",
        "distance_cat",
        "field_size_cat",
        "grade_label",
        "season",
    ]:
        if dim in preds.columns:
            vals = [str(v) for v in preds[dim].dropna().unique() if str(v) not in ("unknown", "不明", "other")]
            if vals:
                slicing_dims[dim] = sorted(vals)

    # race_number: 前半/後半
    if "race_number" in preds.columns:
        preds["race_half"] = preds["race_number"].apply(lambda x: "前半(1-6R)" if x <= 6 else "後半(7-12R)")
        slicing_dims["race_half"] = ["前半(1-6R)", "後半(7-12R)"]

    # horse_age グループ
    if "horse_age" in preds.columns:
        preds["age_group"] = preds["horse_age"].apply(
            lambda x: "2歳" if x == 2 else ("3歳" if x == 3 else "4歳+" if x >= 4 else "不明")
        )
        slicing_dims["age_group"] = ["2歳", "3歳", "4歳+"]

    base_p = 0.10 if bet_type == "win" else 0.30
    results = []

    # 全体ベースライン
    preds["race_top_prob"] = preds.groupby("race_id")["pred_proba"].transform("max")
    preds["is_top"] = preds["pred_proba"] == preds["race_top_prob"]
    baseline_bet = preds[preds["is_top"]]
    bl = evaluate_slice(baseline_bet, bet_type, base_p)
    if bl:
        bl["dimension"] = "BASELINE"
        bl["value"] = "ALL"
        results.append(bl)

    # 単一因子スライス
    for dim, values in slicing_dims.items():
        for val in values:
            mask = preds[dim].astype(str) == val
            slice_df = preds[mask].copy()
            if len(slice_df) == 0:
                continue

            slice_df["race_top_prob"] = slice_df.groupby("race_id")["pred_proba"].transform("max")
            slice_df["is_top"] = slice_df["pred_proba"] == slice_df["race_top_prob"]
            bet = slice_df[slice_df["is_top"]]

            row = evaluate_slice(bet, bet_type, base_p)
            if row:
                row["dimension"] = dim
                row["value"] = val
                results.append(row)

    # 2因子組み合わせ (track_type x track_cond のみ、爆発を防ぐ)
    combo_pairs = [
        ("track_type_label", "track_cond_label"),
        ("track_type_label", "distance_cat"),
        ("track_type_label", "field_size_cat"),
    ]
    for dim1, dim2 in combo_pairs:
        if dim1 not in slicing_dims or dim2 not in slicing_dims:
            continue
        for v1 in slicing_dims[dim1]:
            for v2 in slicing_dims[dim2]:
                mask = (preds[dim1].astype(str) == v1) & (preds[dim2].astype(str) == v2)
                slice_df = preds[mask].copy()
                if len(slice_df) == 0:
                    continue

                slice_df["race_top_prob"] = slice_df.groupby("race_id")["pred_proba"].transform("max")
                slice_df["is_top"] = slice_df["pred_proba"] == slice_df["race_top_prob"]
                bet = slice_df[slice_df["is_top"]]

                row = evaluate_slice(bet, bet_type, base_p)
                if row:
                    row["dimension"] = f"{dim1}+{dim2}"
                    row["value"] = f"{v1} x {v2}"
                    results.append(row)

    result_df = pd.DataFrame(results)
    if len(result_df) == 0:
        return result_df

    # BH FDR 補正
    n_tests = len(result_df)
    sorted_p = result_df["p_value"].sort_values()
    bh_threshold = pd.Series(
        [(i + 1) / n_tests * 0.05 for i in range(n_tests)],
        index=sorted_p.index,
    )
    significant = sorted_p <= bh_threshold
    fdr_threshold = float(bh_threshold[significant].max()) if significant.any() else 0.0
    result_df["fdr_significant"] = result_df["p_value"] <= fdr_threshold

    result_df = result_df.sort_values("ROI_raw", ascending=False)
    return result_df


def print_results(result_df: pd.DataFrame, label: str) -> None:
    """ニッチ分析結果を表示する."""
    logger.info(f"\n{'=' * 90}")
    logger.info(f"ニッチ市場分析: {label}")
    logger.info(f"{'=' * 90}")

    if len(result_df) == 0:
        logger.info("結果なし")
        return

    n_significant = int(result_df["fdr_significant"].sum())
    logger.info(f"テスト数: {len(result_df)}, FDR有意: {n_significant}")

    # ROI_raw > 90% のスライスを表示
    promising = result_df[result_df["ROI_raw"] > 0.90].head(20)
    if len(promising) > 0:
        logger.info("ROI_raw > 90% のニッチ条件 (上位20件):")
        for _, row in promising.iterrows():
            sig = "*" if row["fdr_significant"] else ""
            logger.info(
                f"  [{row['dimension']}={row['value']}]{sig}",
                n=row["n_bets"],
                hits=row["n_hits"],
                hit_rate=f"{row['hit_rate']:.1%}",
                ROI_raw=f"{row['ROI_raw']:.1%}",
                ROI_085=f"{row['ROI_085']:.1%}",
                p=f"{row['p_value']:.4f}",
                sharpe=f"{row['sharpe']:.3f}",
            )
    else:
        logger.info("ROI_raw > 90% のスライスは見つからなかった")

    # ROI_raw > 100% の候補
    edge = result_df[result_df["ROI_raw"] > 1.0]
    if len(edge) > 0:
        logger.info(f"\nROI_raw > 100% の候補 ({len(edge)} 件):")
        for _, row in edge.iterrows():
            sig = "FDR有意" if row["fdr_significant"] else "非有意"
            logger.info(
                f"  [{row['dimension']}={row['value']}] ({sig})",
                n=row["n_bets"],
                ROI_raw=f"{row['ROI_raw']:.1%}",
                ROI_085=f"{row['ROI_085']:.1%}",
                p=f"{row['p_value']:.4f}",
            )
    else:
        logger.info("\nROI_raw > 100% のスライスは存在しない")

    # 全結果サマリ
    display_cols = [
        "dimension",
        "value",
        "n_bets",
        "n_hits",
        "hit_rate",
        "ROI_raw",
        "ROI_085",
        "p_value",
        "sharpe",
        "fdr_significant",
    ]
    top = result_df.head(30)[display_cols].copy()
    top["hit_rate"] = top["hit_rate"].apply(lambda x: f"{x:.1%}")
    top["ROI_raw"] = top["ROI_raw"].apply(lambda x: f"{x:.1%}")
    top["ROI_085"] = top["ROI_085"].apply(lambda x: f"{x:.1%}")
    top["p_value"] = top["p_value"].apply(lambda x: f"{x:.4f}")
    top["sharpe"] = top["sharpe"].apply(lambda x: f"{x:.3f}")
    logger.info(f"\n全結果 (ROI 上位30件):\n{top.to_string(index=False)}")


def main() -> None:
    """ニッチ市場探索を実行する."""
    logger.info("3-B: ニッチ市場の探索 開始")

    # 予測結果の保存先
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    win_csv = PREDICTIONS_DIR / "predictions_win.csv"
    top3_csv = PREDICTIONS_DIR / "predictions_top3.csv"

    df = prepare_data()

    # P(win) Walk-Forward
    if win_csv.exists():
        logger.info("保存済み予測を読み込み (P(win))", path=str(win_csv))
        preds_win = pd.read_csv(win_csv)
    else:
        logger.info("P(win) Walk-Forward 実行中...")
        preds_win = run_walk_forward(df, "target_win")
        preds_win.to_csv(win_csv, index=False)
        logger.info("予測を保存", path=str(win_csv))

    # P(top3) Walk-Forward
    if top3_csv.exists():
        logger.info("保存済み予測を読み込み (P(top3))", path=str(top3_csv))
        preds_top3 = pd.read_csv(top3_csv)
    else:
        logger.info("P(top3) Walk-Forward 実行中...")
        preds_top3 = run_walk_forward(df, "target_top3")
        preds_top3.to_csv(top3_csv, index=False)
        logger.info("予測を保存", path=str(top3_csv))

    # ニッチ分析
    logger.info("ニッチ分析開始 (単勝)")
    results_win = run_niche_analysis(preds_win, "target_win", "win")
    print_results(results_win, "単勝 (TOP確率戦略)")

    logger.info("ニッチ分析開始 (複勝)")
    results_place = run_niche_analysis(preds_top3, "target_top3", "place")
    print_results(results_place, "複勝 (TOP P(top3) 戦略)")

    # CSV 保存
    if len(results_win) > 0:
        results_win.to_csv(PREDICTIONS_DIR / "niche_results_win.csv", index=False)
    if len(results_place) > 0:
        results_place.to_csv(PREDICTIONS_DIR / "niche_results_place.csv", index=False)

    logger.info("3-B: ニッチ市場の探索 完了")


if __name__ == "__main__":
    main()
