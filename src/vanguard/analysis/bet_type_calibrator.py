"""券種別校正モデル (Phase C).

複勝確率・複勝オッズ・ワイド共起係数を実績データから学習する。
Phase B の線形近似式 (show_prob_multiplier 等) を置き換える。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import structlog
from sklearn.isotonic import IsotonicRegression

logger = structlog.get_logger()


@dataclass
class BetTypeCalibrators:
    """券種別校正モデルの集合."""

    show_prob: IsotonicRegression | None = None
    quinella_prob: IsotonicRegression | None = None
    exacta_prob: IsotonicRegression | None = None
    show_odds_bins: np.ndarray = field(default_factory=lambda: np.array([]))
    show_odds_medians: np.ndarray = field(default_factory=lambda: np.array([]))
    show_odds_q20: np.ndarray = field(default_factory=lambda: np.array([]))
    show_odds_q80: np.ndarray = field(default_factory=lambda: np.array([]))
    quinella_odds_bins: np.ndarray = field(default_factory=lambda: np.array([]))
    quinella_odds_medians: np.ndarray = field(default_factory=lambda: np.array([]))
    quinella_odds_q20: np.ndarray = field(default_factory=lambda: np.array([]))
    quinella_odds_q80: np.ndarray = field(default_factory=lambda: np.array([]))
    exacta_odds_bins: np.ndarray = field(default_factory=lambda: np.array([]))
    exacta_odds_medians: np.ndarray = field(default_factory=lambda: np.array([]))
    exacta_odds_q20: np.ndarray = field(default_factory=lambda: np.array([]))
    exacta_odds_q80: np.ndarray = field(default_factory=lambda: np.array([]))
    trio_prob: IsotonicRegression | None = None
    trifecta_prob: IsotonicRegression | None = None
    trio_odds_bins: np.ndarray = field(default_factory=lambda: np.array([]))
    trio_odds_medians: np.ndarray = field(default_factory=lambda: np.array([]))
    trio_odds_q20: np.ndarray = field(default_factory=lambda: np.array([]))
    trio_odds_q80: np.ndarray = field(default_factory=lambda: np.array([]))
    trifecta_odds_bins: np.ndarray = field(default_factory=lambda: np.array([]))
    trifecta_odds_medians: np.ndarray = field(default_factory=lambda: np.array([]))
    trifecta_odds_q20: np.ndarray = field(default_factory=lambda: np.array([]))
    trifecta_odds_q80: np.ndarray = field(default_factory=lambda: np.array([]))
    wide_cooccurrence: dict[str, float] = field(default_factory=dict)


def train_show_prob_calibrator(
    pred_proba: np.ndarray,
    target_show: np.ndarray,
) -> IsotonicRegression:
    """複勝確率校正モデルを学習する.

    IsotonicRegression で pred_proba -> P(top3) の単調マッピングを構築する。

    Args:
        pred_proba: モデルの単勝確率予測 (OOF)。
        target_show: 3着以内なら 1、それ以外は 0。
    """
    iso = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip")
    iso.fit(pred_proba, target_show)
    logger.info(
        "複勝確率校正モデルを学習",
        n_samples=len(pred_proba),
        mean_target=float(target_show.mean()),
    )
    return iso


def train_pair_prob_calibrator(
    pair_prob_raw: np.ndarray,
    target_hit: np.ndarray,
    *,
    y_min: float = 0.0001,
    y_max: float = 0.95,
) -> IsotonicRegression | None:
    """ペア券の確率校正モデルを学習する.

    データ数が不足する場合は None を返し、既存近似式へフォールバックする。
    """
    if len(pair_prob_raw) < 100 or float(target_hit.sum()) < 30:
        logger.warning(
            "ペア券確率校正データ不足のため学習をスキップ",
            n_samples=len(pair_prob_raw),
            n_hits=int(target_hit.sum()),
        )
        return None
    iso = IsotonicRegression(y_min=y_min, y_max=y_max, out_of_bounds="clip")
    iso.fit(pair_prob_raw, target_hit)
    logger.info(
        "ペア券確率校正モデルを学習",
        n_samples=len(pair_prob_raw),
        mean_target=float(target_hit.mean()),
    )
    return iso


def train_show_odds_calibrator(
    win_odds: np.ndarray,
    place_payout: np.ndarray,
    is_show_hit: np.ndarray,
    *,
    n_bins: int = 30,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """複勝オッズ校正モデルを学習する.

    単勝オッズをビン化し、各ビンで複勝払戻の中央値と分位点を計算する。

    Args:
        win_odds: 単勝オッズ。
        place_payout: 複勝払戻 (100円あたり)。0 = 複勝不的中。
        is_show_hit: 複勝的中フラグ (1/0)。
        n_bins: ビン数。

    Returns:
        (ビン中央値, 複勝オッズ中央値, q20, q80) の 4 配列。
    """
    hit_mask = is_show_hit.astype(bool)
    if hit_mask.sum() < 10:
        logger.warning("複勝的中数が少なすぎるため校正スキップ", n_hits=int(hit_mask.sum()))
        return np.array([]), np.array([]), np.array([]), np.array([])

    odds_hit = win_odds[hit_mask]
    payout_hit = place_payout[hit_mask].astype(float) / 100.0

    bins = np.quantile(odds_hit, np.linspace(0, 1, n_bins + 1))
    bins = np.unique(bins)
    if len(bins) < 3:
        bins = np.array([odds_hit.min(), odds_hit.median(), odds_hit.max()])

    bin_centers = []
    medians = []
    q20s = []
    q80s = []

    for i in range(len(bins) - 1):
        lo, hi = bins[i], bins[i + 1]
        mask = (odds_hit >= lo) & (odds_hit <= hi) if i == len(bins) - 2 else (odds_hit >= lo) & (odds_hit < hi)
        subset = payout_hit[mask]
        if len(subset) < 5:
            continue
        bin_centers.append((lo + hi) / 2.0)
        medians.append(float(np.median(subset)))
        q20s.append(float(np.quantile(subset, 0.20)))
        q80s.append(float(np.quantile(subset, 0.80)))

    result = (
        np.array(bin_centers),
        np.array(medians),
        np.array(q20s),
        np.array(q80s),
    )
    logger.info(
        "複勝オッズ校正モデルを学習",
        n_hits=int(hit_mask.sum()),
        n_bins=len(bin_centers),
    )
    return result


def train_pair_odds_calibrator(
    base_win_odds: np.ndarray,
    pair_payout: np.ndarray,
    is_pair_hit: np.ndarray,
    *,
    n_bins: int = 30,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """ペア券オッズ校正モデルを学習する.

    Args:
        base_win_odds: 馬連は min(win_odds_i, win_odds_j)、馬単は max(...) を想定。
        pair_payout: 的中時払戻(100円あたり)。
        is_pair_hit: 的中フラグ(1/0)。
        n_bins: ビン数。
    """
    hit_mask = is_pair_hit.astype(bool)
    if hit_mask.sum() < 20:
        logger.warning("ペア券的中数が少なすぎるため校正スキップ", n_hits=int(hit_mask.sum()))
        return np.array([]), np.array([]), np.array([]), np.array([])

    odds_hit = base_win_odds[hit_mask]
    payout_hit = pair_payout[hit_mask].astype(float) / 100.0

    bins = np.quantile(odds_hit, np.linspace(0, 1, n_bins + 1))
    bins = np.unique(bins)
    if len(bins) < 3:
        bins = np.array([odds_hit.min(), np.median(odds_hit), odds_hit.max()])

    bin_centers: list[float] = []
    medians: list[float] = []
    q20s: list[float] = []
    q80s: list[float] = []

    for i in range(len(bins) - 1):
        lo, hi = bins[i], bins[i + 1]
        mask = (odds_hit >= lo) & (odds_hit <= hi) if i == len(bins) - 2 else (odds_hit >= lo) & (odds_hit < hi)
        subset = payout_hit[mask]
        if len(subset) < 5:
            continue
        bin_centers.append((lo + hi) / 2.0)
        medians.append(float(np.median(subset)))
        q20s.append(float(np.quantile(subset, 0.20)))
        q80s.append(float(np.quantile(subset, 0.80)))

    return np.array(bin_centers), np.array(medians), np.array(q20s), np.array(q80s)


def build_m3_calibration_dataset(
    predictions_df: pd.DataFrame,
    *,
    quinella_payouts: pd.DataFrame | None = None,
    exacta_payouts: pd.DataFrame | None = None,
    pair_topk: int = 8,
) -> pd.DataFrame:
    """M3(馬連/馬単)校正データセットを構築する."""
    required = {"race_id", "horse_number", "pred_proba", "odds", "post_final_position"}
    if not required.issubset(predictions_df.columns):
        logger.warning("M3校正データ構築をスキップ: 必須列不足", missing=list(required - set(predictions_df.columns)))
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    work = predictions_df.copy()
    work["post_final_position"] = pd.to_numeric(work["post_final_position"], errors="coerce")
    work = work.dropna(subset=["race_id", "horse_number", "pred_proba", "odds", "post_final_position"])

    for race_id, race_df in work.groupby("race_id"):
        ranked = race_df.sort_values("pred_proba", ascending=False).head(pair_topk).copy()
        if len(ranked) < 2:
            continue
        ranked = ranked.sort_values("pred_proba", ascending=False).reset_index(drop=True)
        for i in range(len(ranked) - 1):
            for j in range(i + 1, len(ranked)):
                hi = ranked.iloc[i]
                lo = ranked.iloc[j]
                p1 = float(hi["pred_proba"])
                p2 = float(lo["pred_proba"])
                pos1 = int(hi["post_final_position"])
                pos2 = int(lo["post_final_position"])
                hn1 = int(hi["horse_number"])
                hn2 = int(lo["horse_number"])
                rows.append(
                    {
                        "race_id": race_id,
                        "horse_number_1": hn1,
                        "horse_number_2": hn2,
                        "pair_prob_raw": p1 * p2,
                        "base_odds_min": min(float(hi["odds"]), float(lo["odds"])),
                        "base_odds_max": max(float(hi["odds"]), float(lo["odds"])),
                        "quinella_hit": int(pos1 <= 2 and pos2 <= 2),
                        "exacta_hit": int(pos1 == 1 and pos2 == 2),
                    }
                )
                rows.append(
                    {
                        "race_id": race_id,
                        "horse_number_1": hn2,
                        "horse_number_2": hn1,
                        "pair_prob_raw": p1 * p2,
                        "base_odds_min": min(float(hi["odds"]), float(lo["odds"])),
                        "base_odds_max": max(float(hi["odds"]), float(lo["odds"])),
                        "quinella_hit": int(pos1 <= 2 and pos2 <= 2),
                        "exacta_hit": int(pos2 == 1 and pos1 == 2),
                    }
                )

    if not rows:
        return pd.DataFrame()

    out = pd.DataFrame(rows)
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number_1"] = pd.to_numeric(out["horse_number_1"], errors="coerce").fillna(0).astype(int)
    out["horse_number_2"] = pd.to_numeric(out["horse_number_2"], errors="coerce").fillna(0).astype(int)
    out["quinella_payout"] = 0.0
    out["exacta_payout"] = 0.0

    if quinella_payouts is not None and not quinella_payouts.empty:
        qdf = quinella_payouts.copy()
        qdf["race_id"] = qdf["race_id"].astype(str)
        h1 = qdf["horse_number_1"].astype(int)
        h2 = qdf["horse_number_2"].astype(int)
        qdf["horse_number_1"] = np.minimum(h1, h2)
        qdf["horse_number_2"] = np.maximum(h1, h2)
        qdf = qdf.groupby(["race_id", "horse_number_1", "horse_number_2"], as_index=False)["payout_amount"].sum()
        merged = out.merge(
            qdf.rename(columns={"payout_amount": "quinella_payout_db"}),
            on=["race_id", "horse_number_1", "horse_number_2"],
            how="left",
        )
        out["quinella_payout"] = pd.to_numeric(merged["quinella_payout_db"], errors="coerce").fillna(0.0)

    if exacta_payouts is not None and not exacta_payouts.empty:
        edf = exacta_payouts.copy()
        edf["race_id"] = edf["race_id"].astype(str)
        edf["horse_number_1"] = pd.to_numeric(edf["horse_number_1"], errors="coerce").fillna(0).astype(int)
        edf["horse_number_2"] = pd.to_numeric(edf["horse_number_2"], errors="coerce").fillna(0).astype(int)
        edf = edf.groupby(["race_id", "horse_number_1", "horse_number_2"], as_index=False)["payout_amount"].sum()
        merged = out.merge(
            edf.rename(columns={"payout_amount": "exacta_payout_db"}),
            on=["race_id", "horse_number_1", "horse_number_2"],
            how="left",
        )
        out["exacta_payout"] = pd.to_numeric(merged["exacta_payout_db"], errors="coerce").fillna(0.0)

    return out


def build_triple_calibration_dataset(
    predictions_df: pd.DataFrame,
    *,
    trio_payouts: pd.DataFrame | None = None,
    trifecta_payouts: pd.DataFrame | None = None,
    triple_topk: int = 8,
) -> pd.DataFrame:
    """三連複/三連単の校正データセットを構築する."""
    from itertools import combinations, permutations

    required = {"race_id", "horse_number", "pred_proba", "odds", "post_final_position"}
    if not required.issubset(predictions_df.columns):
        logger.warning(
            "三連系校正データ構築をスキップ: 必須列不足",
            missing=list(required - set(predictions_df.columns)),
        )
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    work = predictions_df.copy()
    work["post_final_position"] = pd.to_numeric(work["post_final_position"], errors="coerce")
    work = work.dropna(subset=["race_id", "horse_number", "pred_proba", "odds", "post_final_position"])

    for race_id, race_df in work.groupby("race_id"):
        ranked = race_df.sort_values("pred_proba", ascending=False).head(triple_topk).copy()
        if len(ranked) < 3:
            continue
        records = ranked.to_dict("records")

        for r_i, r_j, r_k in combinations(records, 3):
            p1, p2, p3 = float(r_i["pred_proba"]), float(r_j["pred_proba"]), float(r_k["pred_proba"])
            hn1, hn2, hn3 = int(r_i["horse_number"]), int(r_j["horse_number"]), int(r_k["horse_number"])
            pos1, pos2, pos3 = (
                int(r_i["post_final_position"]),
                int(r_j["post_final_position"]),
                int(r_k["post_final_position"]),
            )
            odds_vals = [float(r_i["odds"]), float(r_j["odds"]), float(r_k["odds"])]
            sorted_hn = tuple(sorted([hn1, hn2, hn3]))
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number_1": sorted_hn[0],
                    "horse_number_2": sorted_hn[1],
                    "horse_number_3": sorted_hn[2],
                    "triple_prob_raw": p1 * p2 * p3,
                    "base_odds_min": min(odds_vals),
                    "base_odds_max": max(odds_vals),
                    "trio_hit": int(pos1 <= 3 and pos2 <= 3 and pos3 <= 3),
                    "bet_type": "trio",
                }
            )

        for r_i, r_j, r_k in permutations(records, 3):
            p1, p2, p3 = float(r_i["pred_proba"]), float(r_j["pred_proba"]), float(r_k["pred_proba"])
            hn1, hn2, hn3 = int(r_i["horse_number"]), int(r_j["horse_number"]), int(r_k["horse_number"])
            pos1, pos2, pos3 = (
                int(r_i["post_final_position"]),
                int(r_j["post_final_position"]),
                int(r_k["post_final_position"]),
            )
            odds_vals = [float(r_i["odds"]), float(r_j["odds"]), float(r_k["odds"])]
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number_1": hn1,
                    "horse_number_2": hn2,
                    "horse_number_3": hn3,
                    "triple_prob_raw": p1 * p2 * p3,
                    "base_odds_min": min(odds_vals),
                    "base_odds_max": max(odds_vals),
                    "trifecta_hit": int(pos1 == 1 and pos2 == 2 and pos3 == 3),
                    "bet_type": "trifecta",
                }
            )

    if not rows:
        return pd.DataFrame()

    out = pd.DataFrame(rows)
    out["race_id"] = out["race_id"].astype(str)
    for col in ("horse_number_1", "horse_number_2", "horse_number_3"):
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0).astype(int)
    if "trio_hit" not in out.columns:
        out["trio_hit"] = 0
    if "trifecta_hit" not in out.columns:
        out["trifecta_hit"] = 0
    out["trio_hit"] = out["trio_hit"].fillna(0).astype(int)
    out["trifecta_hit"] = out["trifecta_hit"].fillna(0).astype(int)
    out["trio_payout"] = 0.0
    out["trifecta_payout"] = 0.0

    if trio_payouts is not None and not trio_payouts.empty:
        tdf = trio_payouts.copy()
        tdf["race_id"] = tdf["race_id"].astype(str)
        for col in ("horse_number_1", "horse_number_2", "horse_number_3"):
            tdf[col] = pd.to_numeric(tdf[col], errors="coerce").fillna(0).astype(int)
        h1, h2, h3 = tdf["horse_number_1"], tdf["horse_number_2"], tdf["horse_number_3"]
        stacked = np.column_stack([h1.values, h2.values, h3.values])
        stacked.sort(axis=1)
        tdf["horse_number_1"] = stacked[:, 0]
        tdf["horse_number_2"] = stacked[:, 1]
        tdf["horse_number_3"] = stacked[:, 2]
        tdf = tdf.groupby(["race_id", "horse_number_1", "horse_number_2", "horse_number_3"], as_index=False)[
            "payout_amount"
        ].sum()
        trio_rows = out[out["bet_type"] == "trio"].copy()
        if not trio_rows.empty:
            merged = trio_rows.merge(
                tdf.rename(columns={"payout_amount": "trio_payout_db"}),
                on=["race_id", "horse_number_1", "horse_number_2", "horse_number_3"],
                how="left",
            )
            out.loc[out["bet_type"] == "trio", "trio_payout"] = (
                pd.to_numeric(merged["trio_payout_db"], errors="coerce").fillna(0.0).values
            )

    if trifecta_payouts is not None and not trifecta_payouts.empty:
        edf = trifecta_payouts.copy()
        edf["race_id"] = edf["race_id"].astype(str)
        for col in ("horse_number_1", "horse_number_2", "horse_number_3"):
            edf[col] = pd.to_numeric(edf[col], errors="coerce").fillna(0).astype(int)
        edf = edf.groupby(["race_id", "horse_number_1", "horse_number_2", "horse_number_3"], as_index=False)[
            "payout_amount"
        ].sum()
        trifecta_rows = out[out["bet_type"] == "trifecta"].copy()
        if not trifecta_rows.empty:
            merged = trifecta_rows.merge(
                edf.rename(columns={"payout_amount": "trifecta_payout_db"}),
                on=["race_id", "horse_number_1", "horse_number_2", "horse_number_3"],
                how="left",
            )
            out.loc[out["bet_type"] == "trifecta", "trifecta_payout"] = (
                pd.to_numeric(merged["trifecta_payout_db"], errors="coerce").fillna(0.0).values
            )

    return out


def train_wide_cooccurrence(
    wide_payouts: pd.DataFrame,
    predictions: pd.DataFrame,
    show_prob_calibrator: IsotonicRegression,
) -> dict[str, float]:
    """ワイド共起係数を実測ベースで推定する.

    人気順バケット(top3 / mid / low) ごとに、
    校正済み複勝確率の積と実測ワイド的中率の比率を計算する。

    Args:
        wide_payouts: race_id, horse_number_1, horse_number_2, payout_amount を含む DataFrame。
        predictions: race_id, horse_number, pred_proba, popularity を含む OOF DataFrame。
        show_prob_calibrator: 学習済みの複勝確率校正モデル。

    Returns:
        {"top3": float, "mid": float, "low": float} の辞書。
    """
    if wide_payouts.empty or predictions.empty:
        logger.warning("ワイドデータが不足のため校正スキップ")
        return {"top3": 1.10, "mid": 0.95, "low": 0.80}

    pred_lookup = predictions.set_index(["race_id", "horse_number"])[["pred_proba", "popularity"]].to_dict("index")

    buckets: dict[str, list[float]] = {"top3": [], "mid": [], "low": []}

    for _, row in wide_payouts.iterrows():
        race_id = str(row.get("race_id", ""))
        hn1 = int(row.get("horse_number_1", 0))
        hn2 = int(row.get("horse_number_2", 0))

        key1 = (race_id, hn1)
        key2 = (race_id, hn2)
        if key1 not in pred_lookup or key2 not in pred_lookup:
            continue

        pp1 = pred_lookup[key1]["pred_proba"]
        pp2 = pred_lookup[key2]["pred_proba"]
        pop1 = pred_lookup[key1]["popularity"]
        pop2 = pred_lookup[key2]["popularity"]

        p_show1 = float(show_prob_calibrator.predict(np.array([pp1]))[0])
        p_show2 = float(show_prob_calibrator.predict(np.array([pp2]))[0])

        p_independent = p_show1 * p_show2
        if p_independent < 1e-6:
            continue

        is_hit = 1.0 if float(row.get("payout_amount", 0.0)) > 0 else 0.0
        ratio = is_hit / p_independent

        pop_max = max(int(pop1), int(pop2))
        if pop_max <= 3:
            buckets["top3"].append(ratio)
        elif pop_max <= 8:
            buckets["mid"].append(ratio)
        else:
            buckets["low"].append(ratio)

    result: dict[str, float] = {}
    defaults = {"top3": 1.10, "mid": 0.95, "low": 0.80}
    for bucket_name, ratios in buckets.items():
        if len(ratios) >= 20:
            result[bucket_name] = float(np.clip(np.median(ratios), 0.3, 2.0))
        else:
            result[bucket_name] = defaults[bucket_name]

    logger.info(
        "ワイド共起係数を校正",
        top3=result.get("top3"),
        mid=result.get("mid"),
        low=result.get("low"),
        n_samples={k: len(v) for k, v in buckets.items()},
    )
    return result


def train_all(
    predictions_df: pd.DataFrame,
    *,
    wide_payouts: pd.DataFrame | None = None,
    quinella_payouts: pd.DataFrame | None = None,
    exacta_payouts: pd.DataFrame | None = None,
    trio_payouts: pd.DataFrame | None = None,
    trifecta_payouts: pd.DataFrame | None = None,
) -> BetTypeCalibrators:
    """全券種の校正モデルを一括学習する.

    Args:
        predictions_df: OOF 予測結果。必須列: pred_proba, target_show (or post_final_position),
                         odds, place_payout, popularity。
        wide_payouts: ワイド払戻データ。None の場合はデフォルト値を使用。
        quinella_payouts: 馬連払戻データ。
        exacta_payouts: 馬単払戻データ。
        trio_payouts: 三連複払戻データ。
        trifecta_payouts: 三連単払戻データ。

    Note:
        ``frame_quinella`` 専用の校正器は学習しない。``portfolio_simulator`` の枠連候補は馬連用の
        ``predict_quinella_probability`` / ``predict_quinella_odds`` をフォールバックとして用いる。
    """
    df = predictions_df.copy()

    if "target_show" not in df.columns:
        df["target_show"] = (pd.to_numeric(df["post_final_position"], errors="coerce").fillna(999) <= 3).astype(int)

    valid = df.dropna(subset=["pred_proba", "target_show"])

    show_prob = train_show_prob_calibrator(
        valid["pred_proba"].values,
        valid["target_show"].values,
    )

    show_hit_mask = valid["target_show"].values.astype(bool)
    show_odds_bins, show_odds_medians, show_odds_q20, show_odds_q80 = train_show_odds_calibrator(
        valid["odds"].values,
        valid["place_payout"].values,
        show_hit_mask,
    )

    if wide_payouts is not None and not wide_payouts.empty:
        wide_cooccurrence = train_wide_cooccurrence(wide_payouts, valid, show_prob)
    else:
        wide_cooccurrence = {"top3": 1.10, "mid": 0.95, "low": 0.80}

    m3_df = build_m3_calibration_dataset(
        valid,
        quinella_payouts=quinella_payouts,
        exacta_payouts=exacta_payouts,
    )
    quinella_prob: IsotonicRegression | None = None
    exacta_prob: IsotonicRegression | None = None
    quinella_bins = np.array([])
    quinella_medians = np.array([])
    quinella_q20 = np.array([])
    quinella_q80 = np.array([])
    exacta_bins = np.array([])
    exacta_medians = np.array([])
    exacta_q20 = np.array([])
    exacta_q80 = np.array([])
    if not m3_df.empty:
        quinella_prob = train_pair_prob_calibrator(
            m3_df["pair_prob_raw"].to_numpy(dtype=float),
            m3_df["quinella_hit"].to_numpy(dtype=float),
            y_min=0.0005,
            y_max=0.80,
        )
        exacta_prob = train_pair_prob_calibrator(
            m3_df["pair_prob_raw"].to_numpy(dtype=float),
            m3_df["exacta_hit"].to_numpy(dtype=float),
            y_min=0.0001,
            y_max=0.60,
        )
        quinella_bins, quinella_medians, quinella_q20, quinella_q80 = train_pair_odds_calibrator(
            m3_df["base_odds_min"].to_numpy(dtype=float),
            m3_df["quinella_payout"].to_numpy(dtype=float),
            m3_df["quinella_hit"].to_numpy(dtype=float),
        )
        exacta_bins, exacta_medians, exacta_q20, exacta_q80 = train_pair_odds_calibrator(
            m3_df["base_odds_max"].to_numpy(dtype=float),
            m3_df["exacta_payout"].to_numpy(dtype=float),
            m3_df["exacta_hit"].to_numpy(dtype=float),
        )

    trio_prob_cal: IsotonicRegression | None = None
    trifecta_prob_cal: IsotonicRegression | None = None
    trio_odds_bins_arr = np.array([])
    trio_odds_medians_arr = np.array([])
    trio_odds_q20_arr = np.array([])
    trio_odds_q80_arr = np.array([])
    trifecta_odds_bins_arr = np.array([])
    trifecta_odds_medians_arr = np.array([])
    trifecta_odds_q20_arr = np.array([])
    trifecta_odds_q80_arr = np.array([])

    triple_df = build_triple_calibration_dataset(
        valid,
        trio_payouts=trio_payouts,
        trifecta_payouts=trifecta_payouts,
    )
    if not triple_df.empty:
        trio_rows = triple_df[triple_df["bet_type"] == "trio"]
        trifecta_rows = triple_df[triple_df["bet_type"] == "trifecta"]

        if not trio_rows.empty and len(trio_rows) >= 100 and float(trio_rows["trio_hit"].sum()) >= 30:
            trio_prob_cal = train_triple_prob_calibrator(
                trio_rows["triple_prob_raw"].to_numpy(dtype=float),
                trio_rows["trio_hit"].to_numpy(dtype=float),
                y_min=0.0001,
                y_max=0.95,
            )
            trio_odds_bins_arr, trio_odds_medians_arr, trio_odds_q20_arr, trio_odds_q80_arr = (
                train_pair_odds_calibrator(
                    trio_rows["base_odds_min"].to_numpy(dtype=float),
                    trio_rows["trio_payout"].to_numpy(dtype=float),
                    trio_rows["trio_hit"].to_numpy(dtype=float),
                )
            )

        if not trifecta_rows.empty and len(trifecta_rows) >= 100 and float(trifecta_rows["trifecta_hit"].sum()) >= 30:
            trifecta_prob_cal = train_triple_prob_calibrator(
                trifecta_rows["triple_prob_raw"].to_numpy(dtype=float),
                trifecta_rows["trifecta_hit"].to_numpy(dtype=float),
                y_min=0.00001,
                y_max=0.80,
            )
            trifecta_odds_bins_arr, trifecta_odds_medians_arr, trifecta_odds_q20_arr, trifecta_odds_q80_arr = (
                train_pair_odds_calibrator(
                    trifecta_rows["base_odds_max"].to_numpy(dtype=float),
                    trifecta_rows["trifecta_payout"].to_numpy(dtype=float),
                    trifecta_rows["trifecta_hit"].to_numpy(dtype=float),
                )
            )

    return BetTypeCalibrators(
        show_prob=show_prob,
        quinella_prob=quinella_prob,
        exacta_prob=exacta_prob,
        show_odds_bins=show_odds_bins,
        show_odds_medians=show_odds_medians,
        show_odds_q20=show_odds_q20,
        show_odds_q80=show_odds_q80,
        quinella_odds_bins=quinella_bins,
        quinella_odds_medians=quinella_medians,
        quinella_odds_q20=quinella_q20,
        quinella_odds_q80=quinella_q80,
        exacta_odds_bins=exacta_bins,
        exacta_odds_medians=exacta_medians,
        exacta_odds_q20=exacta_q20,
        exacta_odds_q80=exacta_q80,
        trio_prob=trio_prob_cal,
        trifecta_prob=trifecta_prob_cal,
        trio_odds_bins=trio_odds_bins_arr,
        trio_odds_medians=trio_odds_medians_arr,
        trio_odds_q20=trio_odds_q20_arr,
        trio_odds_q80=trio_odds_q80_arr,
        trifecta_odds_bins=trifecta_odds_bins_arr,
        trifecta_odds_medians=trifecta_odds_medians_arr,
        trifecta_odds_q20=trifecta_odds_q20_arr,
        trifecta_odds_q80=trifecta_odds_q80_arr,
        wide_cooccurrence=wide_cooccurrence,
    )


def predict_show_probability(
    calibrators: BetTypeCalibrators | None,
    pred_proba: np.ndarray | float,
    *,
    fallback_multiplier: float = 2.1,
    fallback_cap: float = 0.98,
) -> np.ndarray:
    """校正済み複勝確率を返す。校正モデルがない場合は線形近似にフォールバックする。"""
    arr = np.atleast_1d(np.asarray(pred_proba, dtype=float))
    if calibrators is not None and calibrators.show_prob is not None:
        return calibrators.show_prob.predict(arr)
    return np.minimum(fallback_cap, arr * fallback_multiplier)


def predict_pair_probability(
    calibrator: IsotonicRegression | None,
    pair_prob_raw: np.ndarray | float,
    *,
    fallback_multiplier: float,
    fallback_cap: float,
) -> np.ndarray:
    """ペア券確率を校正する共通関数."""
    arr = np.atleast_1d(np.asarray(pair_prob_raw, dtype=float))
    if calibrator is not None:
        return calibrator.predict(arr)
    return np.minimum(fallback_cap, arr * fallback_multiplier)


def predict_quinella_probability(
    calibrators: BetTypeCalibrators | None,
    pair_prob_raw: np.ndarray | float,
    *,
    fallback_multiplier: float = 7.0,
    fallback_cap: float = 0.99,
) -> np.ndarray:
    calibrator = calibrators.quinella_prob if calibrators is not None else None
    return predict_pair_probability(
        calibrator,
        pair_prob_raw,
        fallback_multiplier=fallback_multiplier,
        fallback_cap=fallback_cap,
    )


def predict_exacta_probability(
    calibrators: BetTypeCalibrators | None,
    pair_prob_raw: np.ndarray | float,
    *,
    fallback_multiplier: float = 3.5,
    fallback_cap: float = 0.99,
) -> np.ndarray:
    calibrator = calibrators.exacta_prob if calibrators is not None else None
    return predict_pair_probability(
        calibrator,
        pair_prob_raw,
        fallback_multiplier=fallback_multiplier,
        fallback_cap=fallback_cap,
    )


def _predict_binned_odds(
    *,
    bins: np.ndarray,
    medians: np.ndarray,
    q20: np.ndarray,
    q80: np.ndarray,
    base_odds: np.ndarray | float,
    quantile: str,
    fallback_slope: float,
    fallback_intercept: float,
) -> np.ndarray:
    arr = np.atleast_1d(np.asarray(base_odds, dtype=float))
    if len(bins) > 0 and len(medians) > 0:
        if quantile == "q20":
            values = q20
        elif quantile == "q80":
            values = q80
        else:
            values = medians
        if len(values) > 0:
            result = np.interp(arr, bins, values, left=values[0], right=values[-1])
            return np.maximum(result, 1.1)
    return np.maximum(1.1, arr * fallback_slope + fallback_intercept)


def predict_show_odds(
    calibrators: BetTypeCalibrators | None,
    win_odds: np.ndarray | float,
    *,
    quantile: str = "median",
    fallback_slope: float = 0.42,
    fallback_intercept: float = 0.70,
) -> np.ndarray:
    """校正済み複勝オッズを返す。校正モデルがない場合は線形近似にフォールバックする。

    Args:
        quantile: "median", "q20", "q80" のいずれか。
    """
    bins = calibrators.show_odds_bins if calibrators is not None else np.array([])
    medians = calibrators.show_odds_medians if calibrators is not None else np.array([])
    q20 = calibrators.show_odds_q20 if calibrators is not None else np.array([])
    q80 = calibrators.show_odds_q80 if calibrators is not None else np.array([])
    return _predict_binned_odds(
        bins=bins,
        medians=medians,
        q20=q20,
        q80=q80,
        base_odds=win_odds,
        quantile=quantile,
        fallback_slope=fallback_slope,
        fallback_intercept=fallback_intercept,
    )


def predict_quinella_odds(
    calibrators: BetTypeCalibrators | None,
    base_win_odds: np.ndarray | float,
    *,
    quantile: str = "median",
    fallback_multiplier: float = 1.2,
) -> np.ndarray:
    bins = calibrators.quinella_odds_bins if calibrators is not None else np.array([])
    medians = calibrators.quinella_odds_medians if calibrators is not None else np.array([])
    q20 = calibrators.quinella_odds_q20 if calibrators is not None else np.array([])
    q80 = calibrators.quinella_odds_q80 if calibrators is not None else np.array([])
    return _predict_binned_odds(
        bins=bins,
        medians=medians,
        q20=q20,
        q80=q80,
        base_odds=base_win_odds,
        quantile=quantile,
        fallback_slope=fallback_multiplier,
        fallback_intercept=0.0,
    )


def predict_exacta_odds(
    calibrators: BetTypeCalibrators | None,
    base_win_odds: np.ndarray | float,
    *,
    quantile: str = "median",
    fallback_multiplier: float = 1.6,
) -> np.ndarray:
    bins = calibrators.exacta_odds_bins if calibrators is not None else np.array([])
    medians = calibrators.exacta_odds_medians if calibrators is not None else np.array([])
    q20 = calibrators.exacta_odds_q20 if calibrators is not None else np.array([])
    q80 = calibrators.exacta_odds_q80 if calibrators is not None else np.array([])
    return _predict_binned_odds(
        bins=bins,
        medians=medians,
        q20=q20,
        q80=q80,
        base_odds=base_win_odds,
        quantile=quantile,
        fallback_slope=fallback_multiplier,
        fallback_intercept=0.0,
    )


def predict_trio_probability(
    calibrators: BetTypeCalibrators | None,
    triple_prob_raw: np.ndarray | float,
    *,
    fallback_multiplier: float = 20.0,
    fallback_cap: float = 0.999,
) -> np.ndarray:
    """三連複の的中確率を推定する."""
    calibrator = calibrators.trio_prob if calibrators is not None else None
    return predict_pair_probability(
        calibrator,
        triple_prob_raw,
        fallback_multiplier=fallback_multiplier,
        fallback_cap=fallback_cap,
    )


def predict_trifecta_probability(
    calibrators: BetTypeCalibrators | None,
    triple_prob_raw: np.ndarray | float,
    *,
    fallback_multiplier: float = 10.0,
    fallback_cap: float = 0.999,
) -> np.ndarray:
    """三連単の的中確率を推定する."""
    calibrator = calibrators.trifecta_prob if calibrators is not None else None
    return predict_pair_probability(
        calibrator,
        triple_prob_raw,
        fallback_multiplier=fallback_multiplier,
        fallback_cap=fallback_cap,
    )


def predict_trio_odds(
    calibrators: BetTypeCalibrators | None,
    base_win_odds: np.ndarray | float,
    *,
    quantile: str = "median",
    fallback_multiplier: float = 3.0,
) -> np.ndarray:
    """三連複のオッズを推定する."""
    bins = calibrators.trio_odds_bins if calibrators is not None else np.array([])
    medians = calibrators.trio_odds_medians if calibrators is not None else np.array([])
    q20 = calibrators.trio_odds_q20 if calibrators is not None else np.array([])
    q80 = calibrators.trio_odds_q80 if calibrators is not None else np.array([])
    return _predict_binned_odds(
        bins=bins,
        medians=medians,
        q20=q20,
        q80=q80,
        base_odds=base_win_odds,
        quantile=quantile,
        fallback_slope=fallback_multiplier,
        fallback_intercept=0.0,
    )


def predict_trifecta_odds(
    calibrators: BetTypeCalibrators | None,
    base_win_odds: np.ndarray | float,
    *,
    quantile: str = "median",
    fallback_multiplier: float = 5.0,
) -> np.ndarray:
    """三連単のオッズを推定する."""
    bins = calibrators.trifecta_odds_bins if calibrators is not None else np.array([])
    medians = calibrators.trifecta_odds_medians if calibrators is not None else np.array([])
    q20 = calibrators.trifecta_odds_q20 if calibrators is not None else np.array([])
    q80 = calibrators.trifecta_odds_q80 if calibrators is not None else np.array([])
    return _predict_binned_odds(
        bins=bins,
        medians=medians,
        q20=q20,
        q80=q80,
        base_odds=base_win_odds,
        quantile=quantile,
        fallback_slope=fallback_multiplier,
        fallback_intercept=0.0,
    )


def train_triple_prob_calibrator(
    triple_prob_raw: np.ndarray,
    target_hit: np.ndarray,
    *,
    y_min: float = 0.0001,
    y_max: float = 0.95,
) -> IsotonicRegression | None:
    """三連系の確率校正モデルを学習する.

    データ数が不足する場合は None を返す。
    """
    if len(triple_prob_raw) < 100 or float(target_hit.sum()) < 30:
        logger.warning(
            "三連系確率校正データ不足のため学習をスキップ",
            n_samples=len(triple_prob_raw),
            n_hits=int(target_hit.sum()),
        )
        return None
    iso = IsotonicRegression(y_min=y_min, y_max=y_max, out_of_bounds="clip")
    iso.fit(triple_prob_raw, target_hit)
    logger.info(
        "三連系確率校正モデルを学習",
        n_samples=len(triple_prob_raw),
        mean_target=float(target_hit.mean()),
    )
    return iso


def get_wide_cooccurrence(
    calibrators: BetTypeCalibrators | None,
    pop_i: float,
    pop_j: float,
    *,
    fallback_top3: float = 1.10,
    fallback_mid: float = 0.95,
    fallback_low: float = 0.80,
) -> float:
    """校正済みワイド共起係数を返す。"""
    p1 = int(max(1, min(pop_i, 18)))
    p2 = int(max(1, min(pop_j, 18)))
    bucket_max = max(p1, p2)

    if calibrators is not None and calibrators.wide_cooccurrence:
        cooc = calibrators.wide_cooccurrence
        if bucket_max <= 3:
            return cooc.get("top3", fallback_top3)
        if bucket_max <= 8:
            return cooc.get("mid", fallback_mid)
        return cooc.get("low", fallback_low)

    if bucket_max <= 3:
        return fallback_top3
    if bucket_max <= 8:
        return fallback_mid
    return fallback_low


def save_calibrators(calibrators: BetTypeCalibrators, output_dir: Path) -> Path:
    """校正モデルをファイルに保存する。"""
    import joblib

    output_dir.mkdir(parents=True, exist_ok=True)

    if calibrators.show_prob is not None:
        path = output_dir / "show_prob_calibrator.joblib"
        joblib.dump(calibrators.show_prob, path)
        logger.info("複勝確率校正モデルを保存", path=str(path))

    if calibrators.quinella_prob is not None:
        path = output_dir / "quinella_prob_calibrator.joblib"
        joblib.dump(calibrators.quinella_prob, path)
        logger.info("馬連確率校正モデルを保存", path=str(path))

    if calibrators.exacta_prob is not None:
        path = output_dir / "exacta_prob_calibrator.joblib"
        joblib.dump(calibrators.exacta_prob, path)
        logger.info("馬単確率校正モデルを保存", path=str(path))

    odds_data = {
        "bins": calibrators.show_odds_bins,
        "medians": calibrators.show_odds_medians,
        "q20": calibrators.show_odds_q20,
        "q80": calibrators.show_odds_q80,
    }
    path = output_dir / "show_odds_calibrator.joblib"
    joblib.dump(odds_data, path)
    logger.info("複勝オッズ校正モデルを保存", path=str(path))

    quinella_odds_data = {
        "bins": calibrators.quinella_odds_bins,
        "medians": calibrators.quinella_odds_medians,
        "q20": calibrators.quinella_odds_q20,
        "q80": calibrators.quinella_odds_q80,
    }
    path = output_dir / "quinella_odds_calibrator.joblib"
    joblib.dump(quinella_odds_data, path)
    logger.info("馬連オッズ校正モデルを保存", path=str(path))

    exacta_odds_data = {
        "bins": calibrators.exacta_odds_bins,
        "medians": calibrators.exacta_odds_medians,
        "q20": calibrators.exacta_odds_q20,
        "q80": calibrators.exacta_odds_q80,
    }
    path = output_dir / "exacta_odds_calibrator.joblib"
    joblib.dump(exacta_odds_data, path)
    logger.info("馬単オッズ校正モデルを保存", path=str(path))

    if calibrators.trio_prob is not None:
        path = output_dir / "trio_prob_calibrator.joblib"
        joblib.dump(calibrators.trio_prob, path)
        logger.info("三連複確率校正モデルを保存", path=str(path))

    if calibrators.trifecta_prob is not None:
        path = output_dir / "trifecta_prob_calibrator.joblib"
        joblib.dump(calibrators.trifecta_prob, path)
        logger.info("三連単確率校正モデルを保存", path=str(path))

    trio_odds_data = {
        "bins": calibrators.trio_odds_bins,
        "medians": calibrators.trio_odds_medians,
        "q20": calibrators.trio_odds_q20,
        "q80": calibrators.trio_odds_q80,
    }
    path = output_dir / "trio_odds_calibrator.joblib"
    joblib.dump(trio_odds_data, path)
    logger.info("三連複オッズ校正モデルを保存", path=str(path))

    trifecta_odds_data = {
        "bins": calibrators.trifecta_odds_bins,
        "medians": calibrators.trifecta_odds_medians,
        "q20": calibrators.trifecta_odds_q20,
        "q80": calibrators.trifecta_odds_q80,
    }
    path = output_dir / "trifecta_odds_calibrator.joblib"
    joblib.dump(trifecta_odds_data, path)
    logger.info("三連単オッズ校正モデルを保存", path=str(path))

    path = output_dir / "wide_cooccurrence.json"
    path.write_text(json.dumps(calibrators.wide_cooccurrence, ensure_ascii=False), encoding="utf-8")
    logger.info("ワイド共起係数を保存", path=str(path))

    return output_dir


def load_calibrators(models_dir: Path) -> BetTypeCalibrators | None:
    """保存済み校正モデルをロードする。ファイルがなければ None を返す。"""
    import joblib

    show_prob_path = models_dir / "show_prob_calibrator.joblib"
    if not show_prob_path.exists():
        return None

    show_prob: Any = joblib.load(show_prob_path)
    quinella_prob: Any = None
    quinella_prob_path = models_dir / "quinella_prob_calibrator.joblib"
    if quinella_prob_path.exists():
        quinella_prob = joblib.load(quinella_prob_path)
    exacta_prob: Any = None
    exacta_prob_path = models_dir / "exacta_prob_calibrator.joblib"
    if exacta_prob_path.exists():
        exacta_prob = joblib.load(exacta_prob_path)

    show_odds_path = models_dir / "show_odds_calibrator.joblib"
    odds_data: dict[str, np.ndarray] = {
        "bins": np.array([]),
        "medians": np.array([]),
        "q20": np.array([]),
        "q80": np.array([]),
    }
    if show_odds_path.exists():
        odds_data = joblib.load(show_odds_path)

    quinella_odds_path = models_dir / "quinella_odds_calibrator.joblib"
    quinella_odds_data: dict[str, np.ndarray] = {
        "bins": np.array([]),
        "medians": np.array([]),
        "q20": np.array([]),
        "q80": np.array([]),
    }
    if quinella_odds_path.exists():
        quinella_odds_data = joblib.load(quinella_odds_path)

    exacta_odds_path = models_dir / "exacta_odds_calibrator.joblib"
    exacta_odds_data: dict[str, np.ndarray] = {
        "bins": np.array([]),
        "medians": np.array([]),
        "q20": np.array([]),
        "q80": np.array([]),
    }
    if exacta_odds_path.exists():
        exacta_odds_data = joblib.load(exacta_odds_path)

    trio_prob: Any = None
    trio_prob_path = models_dir / "trio_prob_calibrator.joblib"
    if trio_prob_path.exists():
        trio_prob = joblib.load(trio_prob_path)
    trifecta_prob: Any = None
    trifecta_prob_path = models_dir / "trifecta_prob_calibrator.joblib"
    if trifecta_prob_path.exists():
        trifecta_prob = joblib.load(trifecta_prob_path)

    trio_odds_path = models_dir / "trio_odds_calibrator.joblib"
    trio_odds_data: dict[str, np.ndarray] = {
        "bins": np.array([]),
        "medians": np.array([]),
        "q20": np.array([]),
        "q80": np.array([]),
    }
    if trio_odds_path.exists():
        trio_odds_data = joblib.load(trio_odds_path)

    trifecta_odds_path = models_dir / "trifecta_odds_calibrator.joblib"
    trifecta_odds_data: dict[str, np.ndarray] = {
        "bins": np.array([]),
        "medians": np.array([]),
        "q20": np.array([]),
        "q80": np.array([]),
    }
    if trifecta_odds_path.exists():
        trifecta_odds_data = joblib.load(trifecta_odds_path)

    wide_path = models_dir / "wide_cooccurrence.json"
    wide_cooccurrence: dict[str, float] = {"top3": 1.10, "mid": 0.95, "low": 0.80}
    if wide_path.exists():
        wide_cooccurrence = json.loads(wide_path.read_text(encoding="utf-8"))

    logger.info("券種校正モデルをロード", models_dir=str(models_dir))
    return BetTypeCalibrators(
        show_prob=show_prob,
        quinella_prob=quinella_prob,
        exacta_prob=exacta_prob,
        trio_prob=trio_prob,
        trifecta_prob=trifecta_prob,
        show_odds_bins=odds_data.get("bins", np.array([])),
        show_odds_medians=odds_data.get("medians", np.array([])),
        show_odds_q20=odds_data.get("q20", np.array([])),
        show_odds_q80=odds_data.get("q80", np.array([])),
        quinella_odds_bins=quinella_odds_data.get("bins", np.array([])),
        quinella_odds_medians=quinella_odds_data.get("medians", np.array([])),
        quinella_odds_q20=quinella_odds_data.get("q20", np.array([])),
        quinella_odds_q80=quinella_odds_data.get("q80", np.array([])),
        exacta_odds_bins=exacta_odds_data.get("bins", np.array([])),
        exacta_odds_medians=exacta_odds_data.get("medians", np.array([])),
        exacta_odds_q20=exacta_odds_data.get("q20", np.array([])),
        exacta_odds_q80=exacta_odds_data.get("q80", np.array([])),
        trio_odds_bins=trio_odds_data.get("bins", np.array([])),
        trio_odds_medians=trio_odds_data.get("medians", np.array([])),
        trio_odds_q20=trio_odds_data.get("q20", np.array([])),
        trio_odds_q80=trio_odds_data.get("q80", np.array([])),
        trifecta_odds_bins=trifecta_odds_data.get("bins", np.array([])),
        trifecta_odds_medians=trifecta_odds_data.get("medians", np.array([])),
        trifecta_odds_q20=trifecta_odds_data.get("q20", np.array([])),
        trifecta_odds_q80=trifecta_odds_data.get("q80", np.array([])),
        wide_cooccurrence=wide_cooccurrence,
    )
