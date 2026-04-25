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
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
)

logger = structlog.get_logger()

DECISION_SCORE_COLUMN = "decision_score"
DECISION_RECOMMEND_COLUMN = "decision_recommend"

# ``decision_train.FEATURE_COLUMNS`` / ``build_decision_dataset`` の v0 列と同順
_FEATURE_COLUMNS: tuple[str, ...] = (
    LAYER1_PROB_PLACEHOLDER,
    PRE_RACE_ODDS_VALUE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    N_RUNNERS_COLUMN,
)
_FEATURE_COLUMNS_V0_1: tuple[str, ...] = (*_FEATURE_COLUMNS, LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN)


def _pre_race_odds_array(
    predictions: pd.DataFrame,
) -> tuple[np.ndarray, np.ndarray]:
    """Layer1 行オッズ (``odds``) と、Decision 学習と同型の有効 **発走前** オッズ (``odds_pre_race``).

    ``db_pre_race_odds`` がある行は (正のとき) それを採用し、欠損/無効は
    ``odds`` にフォールバック (``build_decision_dataset`` の同梱経路に整合)。
    """
    o1 = np.clip(
        pd.to_numeric(predictions["odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False),
        1.0e-6,
        np.inf,
    )
    if "db_pre_race_odds" in predictions.columns:
        dbv = pd.to_numeric(predictions["db_pre_race_odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        has_db = np.isfinite(dbv) & (dbv > 0.0)
        o_pre = np.where(has_db, dbv, o1)
    else:
        o_pre = o1.copy()
    o_pre = np.clip(o_pre, 1.0e-6, np.inf)
    return o1, o_pre


def _infer_feature_set_from_model(model: object) -> str:
    n = int(getattr(model, "n_features_in_", 0) or 0)
    if n == len(_FEATURE_COLUMNS):
        return "v0"
    if n == len(_FEATURE_COLUMNS_V0_1):
        return "v0_1"
    msg = f"学習列数が {n} (想定 {len(_FEATURE_COLUMNS)} または {len(_FEATURE_COLUMNS_V0_1)})"
    raise ValueError(msg)


def _derive_decision_features(
    predictions: pd.DataFrame, *, feature_set: str = "v0"
) -> pd.DataFrame:
    """predictions から Decision 特徴量を算出する.

    ``pred_proba`` と ``odds`` が最低限必要。``db_pre_race_odds`` があれば
    発走前オッズ・implied/EV/``log_odds_layer1_over_pre_race_db`` には
    同梱列を反映する (v0.1 学習列と同じ解釈)。

    ``race_id`` があれば ``n_runners`` をレース単位で集計する。
    """
    p = pd.to_numeric(predictions["pred_proba"], errors="coerce").clip(1.0e-6, 1.0 - 1.0e-6)
    o_l1, o_pre = _pre_race_odds_array(predictions)

    implied = np.where(o_pre > 0.0, 1.0 / o_pre, np.nan)
    gap = p.to_numpy() - np.nan_to_num(implied, nan=0.0)
    ev = p.to_numpy() * o_pre - 1.0

    if "race_id" in predictions.columns:
        race_ids = predictions["race_id"].astype(str)
    else:
        race_ids = pd.Series(["unknown"] * len(predictions))
    n_runners = race_ids.groupby(race_ids).transform("count")

    n_idx = len(predictions)
    if "db_pre_race_odds" in predictions.columns and "db_minutes_before_snapshot" in predictions.columns:
        dbv = pd.to_numeric(predictions["db_pre_race_odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        has_db = np.isfinite(dbv) & (dbv > 0.0)
        mins_from_db = pd.to_numeric(
            predictions["db_minutes_before_snapshot"], errors="coerce"
        ).to_numpy(dtype=np.float64, copy=False)
        minutes_out = np.where(has_db, mins_from_db, 0.0)
    elif "minutes_before_snapshot" in predictions.columns:
        minutes_out = (
            pd.to_numeric(predictions["minutes_before_snapshot"], errors="coerce")
            .fillna(0.0)
            .to_numpy(dtype=np.float64, copy=False)
        )
    else:
        minutes_out = np.zeros(n_idx, dtype=np.float64)

    out_dict: dict[str, np.ndarray] = {
        LAYER1_PROB_PLACEHOLDER: p.to_numpy(),
        PRE_RACE_ODDS_VALUE_COLUMN: o_pre,
        MINUTES_BEFORE_SNAPSHOT_COLUMN: np.nan_to_num(minutes_out, nan=0.0),
        IMPLIED_PROB_PRE_RACE_COLUMN: implied,
        CONFIDENCE_GAP_COLUMN: gap,
        EXPECTED_VALUE_COLUMN: ev,
        N_RUNNERS_COLUMN: n_runners.to_numpy(dtype=int),
    }
    if feature_set == "v0_1":
        valid = np.isfinite(o_l1) & (o_l1 > 0) & np.isfinite(o_pre) & (o_pre > 0.0)
        log_ratio = np.zeros(len(predictions), dtype=np.float64)
        log_ratio[valid] = np.log(o_l1[valid]) - np.log(o_pre[valid])
        out_dict[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN] = log_ratio
    return pd.DataFrame(out_dict, index=predictions.index)


def score_predictions(
    predictions: pd.DataFrame,
    model_path: Path,
    *,
    threshold: float = 0.5,
    feature_set: str | None = None,
) -> pd.DataFrame:
    """predictions に ``decision_score`` と ``decision_recommend`` を付与して返す.

    Args:
        predictions: ``pred_proba`` と ``odds`` を含む DataFrame (同梱 ``db_pre_race_odds`` があれば反映).
        model_path: 学習済み決定用モデル (7 特徴 ``v0`` または 8 特徴 ``v0_1``) の pickle パス.
        threshold: ``decision_recommend`` を ``BET`` にするスコア閾値.
        feature_set: 明示上書き。省略時は学習済みモデルの ``n_features_in_`` から v0 / v0.1 を推測.

    Returns:
        入力の全列 + ``decision_score`` + ``decision_recommend`` を持つ DataFrame.
    """
    with model_path.open("rb") as f:
        clf = pickle.load(f)
    fs = str(feature_set) if feature_set is not None else _infer_feature_set_from_model(clf)
    feature_cols: tuple[str, ...] = _FEATURE_COLUMNS if fs == "v0" else _FEATURE_COLUMNS_V0_1
    if fs not in ("v0", "v0_1"):
        msg = f"未知の feature_set: {fs!r}"
        raise ValueError(msg)

    features = _derive_decision_features(predictions, feature_set=fs)
    proba = clf.predict_proba(features[list(feature_cols)])[:, 1]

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
