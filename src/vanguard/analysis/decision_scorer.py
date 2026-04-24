"""Decision モデルによる Shadow スコアリング.

学習済み LightGBM モデル (pickle) を読み込み、predictions DataFrame の
各行に ``decision_score`` (= P(profitable)) を付与する。
本番の買い判定は変更せず、``race_decision.csv`` に列を追加して
既存ルールとの比較を可能にするための推論専用モジュールである。
"""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.decision_contract import (
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    LAYER1_PROB_PLACEHOLDER,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
)

logger = structlog.get_logger()

DECISION_SCORE_COLUMN = "decision_score"
DECISION_RECOMMEND_COLUMN = "decision_recommend"

_FEATURE_COLUMNS: tuple[str, ...] = (
    LAYER1_PROB_PLACEHOLDER,
    PRE_RACE_ODDS_VALUE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    N_RUNNERS_COLUMN,
)


def _derive_decision_features(predictions: pd.DataFrame) -> pd.DataFrame:
    """predictions から Decision 特徴量を算出する.

    ``pred_proba`` と ``odds`` が最低限必要。``race_id`` があれば
    ``n_runners`` をレース単位で集計する。
    """
    p = pd.to_numeric(predictions["pred_proba"], errors="coerce").clip(1.0e-6, 1.0 - 1.0e-6)
    odds = pd.to_numeric(predictions["odds"], errors="coerce").clip(lower=1.0e-6)

    implied = np.where(odds > 0.0, 1.0 / odds, np.nan)
    gap = p.to_numpy() - np.nan_to_num(implied, nan=0.0)
    ev = p.to_numpy() * odds.to_numpy() - 1.0

    if "race_id" in predictions.columns:
        race_ids = predictions["race_id"].astype(str)
    else:
        race_ids = pd.Series(["unknown"] * len(predictions))
    n_runners = race_ids.groupby(race_ids).transform("count")

    if "minutes_before_snapshot" in predictions.columns:
        mins = pd.to_numeric(predictions["minutes_before_snapshot"], errors="coerce").fillna(0.0)
    else:
        mins = pd.Series(np.zeros(len(predictions)), index=predictions.index)

    return pd.DataFrame(
        {
            LAYER1_PROB_PLACEHOLDER: p.to_numpy(),
            PRE_RACE_ODDS_VALUE_COLUMN: odds.to_numpy(),
            MINUTES_BEFORE_SNAPSHOT_COLUMN: mins.to_numpy(),
            IMPLIED_PROB_PRE_RACE_COLUMN: implied,
            CONFIDENCE_GAP_COLUMN: gap,
            EXPECTED_VALUE_COLUMN: ev,
            N_RUNNERS_COLUMN: n_runners.to_numpy(dtype=int),
        },
        index=predictions.index,
    )


def score_predictions(
    predictions: pd.DataFrame,
    model_path: Path,
    *,
    threshold: float = 0.5,
) -> pd.DataFrame:
    """predictions に ``decision_score`` と ``decision_recommend`` を付与して返す.

    Args:
        predictions: ``pred_proba`` と ``odds`` を含む DataFrame.
        model_path: 学習済み LightGBM モデルの pickle パス.
        threshold: ``decision_recommend`` を ``BET`` にするスコア閾値.

    Returns:
        入力の全列 + ``decision_score`` + ``decision_recommend`` を持つ DataFrame.
    """
    with model_path.open("rb") as f:
        clf = pickle.load(f)

    features = _derive_decision_features(predictions)
    proba = clf.predict_proba(features[list(_FEATURE_COLUMNS)])[:, 1]

    out = predictions.copy()
    out[DECISION_SCORE_COLUMN] = proba
    out[DECISION_RECOMMEND_COLUMN] = np.where(proba >= threshold, "BET", "NO_BET")
    return out


def score_race_decision(
    race_decision: pd.DataFrame,
    scored_predictions: pd.DataFrame,
) -> pd.DataFrame:
    """``race_decision`` にレース単位の Decision スコアを結合する.

    scored_predictions のレースごとの ``decision_score`` の最大値を
    race_decision の各行に付与する (レース内に 1 頭でも BET 推奨があれば
    レース全体として "BET" に近いスコアになる)。
    """
    if DECISION_SCORE_COLUMN not in scored_predictions.columns:
        logger.warning("scored_predictions に decision_score 列がない")
        return race_decision

    if "race_id" not in scored_predictions.columns or "race_id" not in race_decision.columns:
        logger.warning("race_id 列が欠けているため Decision スコアを付与できない")
        return race_decision

    race_agg = (
        scored_predictions.groupby("race_id")[DECISION_SCORE_COLUMN]
        .max()
        .reset_index()
        .rename(columns={DECISION_SCORE_COLUMN: "decision_score_max"})
    )
    race_agg["decision_recommend_race"] = np.where(race_agg["decision_score_max"] >= 0.5, "BET", "NO_BET")

    merged = race_decision.merge(race_agg, on="race_id", how="left")
    merged["decision_score_max"] = merged["decision_score_max"].fillna(0.0)
    merged["decision_recommend_race"] = merged["decision_recommend_race"].fillna("NO_BET")
    return merged


def compare_decisions(race_decision: pd.DataFrame) -> dict[str, object]:
    """ルール判定と Decision 推奨の一致・不一致を集計する.

    ``score_race_decision`` で結合済みの DataFrame を受け取り、
    4 象限 (agree_bet / agree_nobet / rule_only / decision_only) の
    件数と、不一致ケースがあれば race_id リストを返す。
    """
    if "decision" not in race_decision.columns or "decision_recommend_race" not in race_decision.columns:
        return {"status": "missing_columns"}

    n = len(race_decision)
    rule = race_decision["decision"]
    model = race_decision["decision_recommend_race"]

    agree_bet = int(((rule == "BET") & (model == "BET")).sum())
    agree_nobet = int(((rule == "NO_BET") & (model == "NO_BET")).sum())
    rule_only = race_decision[(rule == "BET") & (model == "NO_BET")]
    decision_only = race_decision[(rule == "NO_BET") & (model == "BET")]

    return {
        "status": "ok",
        "n_races": n,
        "agree_bet": agree_bet,
        "agree_nobet": agree_nobet,
        "rule_bet_decision_nobet": len(rule_only),
        "rule_nobet_decision_bet": len(decision_only),
        "agreement_rate": (agree_bet + agree_nobet) / n if n > 0 else 0.0,
        "rule_bet_decision_nobet_race_ids": rule_only["race_id"].tolist() if not rule_only.empty else [],
        "rule_nobet_decision_bet_race_ids": decision_only["race_id"].tolist() if not decision_only.empty else [],
    }
