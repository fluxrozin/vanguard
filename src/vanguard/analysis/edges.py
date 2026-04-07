"""エッジ仮説のシグナル関数群.

Step 1: ベースライン(市場効率性の確認)
Step 2: ファクター検証(各仮説をシグナル関数として定義)

各シグナル関数は DataFrame を受け取り、賭け対象の boolean Series を返す。
"""

from collections.abc import Callable

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.backtest import (
    ODDS_ZONES,
    TradingResult,
    cap_odds,
    evaluate_signal,
    evaluate_signal_all_zones,
)
from vanguard.config import settings_analysis

logger = structlog.get_logger()

# シグナル関数の型
SignalFunc = Callable[[pd.DataFrame], pd.Series]


# ---------------------------------------------------------------------------
# Step 1: ベースライン分析
# ---------------------------------------------------------------------------


def baseline_popularity_roi(df: pd.DataFrame) -> pd.DataFrame:
    """人気別の単勝・複勝回収率テーブルを算出する.

    Args:
        df: バックテスト用 DataFrame.

    Returns:
        人気別回収率の DataFrame.
    """
    cfg = settings_analysis
    capped = cap_odds(df["odds"])

    results = []
    for pop in sorted(df["popularity"].dropna().unique()):
        mask = df["popularity"] == pop
        subset = df[mask]
        n = len(subset)
        if n == 0:
            continue

        # 単勝
        win_hits = (subset["post_final_position"] == 1).sum()
        win_roi = subset["win_payout"].sum() / (n * 100) if n > 0 else 0
        capped_subset = capped[mask]
        win_roi_085 = (
            float(np.sum((subset["post_final_position"] == 1).values * capped_subset.values * cfg.alpha_strict)) / n
            if n > 0
            else 0
        )

        # 複勝
        place_hits = (subset["post_final_position"] <= 3).sum()
        place_roi = subset["place_payout"].sum() / (n * 100) if n > 0 else 0

        results.append(
            {
                "popularity": int(pop),
                "n": n,
                "win_hits": int(win_hits),
                "win_hit_rate": win_hits / n,
                "win_roi": win_roi,
                "win_roi_alpha085": win_roi_085,
                "avg_odds": float(subset["odds"].mean()),
                "avg_odds_capped": float(capped_subset.mean()),
                "place_hits": int(place_hits),
                "place_hit_rate": place_hits / n,
                "place_roi": place_roi,
            }
        )

    return pd.DataFrame(results)


def baseline_odds_zone_roi(df: pd.DataFrame) -> pd.DataFrame:
    """オッズゾーン別の回収率テーブルを算出する.

    Args:
        df: バックテスト用 DataFrame.

    Returns:
        ゾーン別回収率の DataFrame.
    """
    cfg = settings_analysis
    capped = cap_odds(df["odds"])

    results = []
    for zone_name, (lo, hi) in ODDS_ZONES.items():
        mask = (df["odds"] >= lo) & (df["odds"] < hi)
        subset = df[mask]
        n = len(subset)
        if n == 0:
            continue

        win_hits = (subset["post_final_position"] == 1).sum()
        win_roi = subset["win_payout"].sum() / (n * 100) if n > 0 else 0
        capped_subset = capped[mask]
        win_roi_085 = (
            float(np.sum((subset["post_final_position"] == 1).values * capped_subset.values * cfg.alpha_strict)) / n
            if n > 0
            else 0
        )

        place_hits = (subset["post_final_position"] <= 3).sum()
        place_roi = subset["place_payout"].sum() / (n * 100) if n > 0 else 0

        results.append(
            {
                "zone": zone_name,
                "odds_range": f"{lo}-{hi}",
                "n": n,
                "win_hits": int(win_hits),
                "win_hit_rate": win_hits / n,
                "win_roi": win_roi,
                "win_roi_alpha085": win_roi_085,
                "avg_odds": float(subset["odds"].mean()),
                "avg_odds_capped": float(capped_subset.mean()),
                "place_hits": int(place_hits),
                "place_hit_rate": place_hits / n,
                "place_roi": place_roi,
            }
        )

    return pd.DataFrame(results)


def baseline_benchmark_fav1(df: pd.DataFrame) -> TradingResult:
    """ベンチマーク: 1 番人気を全レース単勝で買い続ける.

    Args:
        df: バックテスト用 DataFrame.

    Returns:
        1 番人気戦略の TradingResult.
    """
    signal = df["popularity"] == 1
    return evaluate_signal(df, signal, "benchmark_fav1", "win", "ALL", base_hit_prob=0.33)


# ---------------------------------------------------------------------------
# Step 2: ファクター仮説シグナル関数
# ---------------------------------------------------------------------------


def signal_dm_rank_vs_popularity(df: pd.DataFrame) -> pd.Series:
    """仮説 1: DM 予想 1 位 vs 人気 1 位不一致.

    `race_entries.post_dm_rank` は成績同期の事後列のため学習特徴にも本シグナルにも用いない。
    `dm_time_sec` (`dm_mining_predictions` 由来) があればレース内で最小を 1 位相当とみなす。
    """
    if "dm_time_sec" not in df.columns or "popularity" not in df.columns:
        return pd.Series(False, index=df.index)
    rnk = df.groupby("race_id")["dm_time_sec"].rank(method="min", ascending=True)
    dm_top = (rnk == 1) & df["dm_time_sec"].notna()
    pop = pd.to_numeric(df["popularity"], errors="coerce")
    return dm_top & (pop != 1)


def signal_speed_figure_top(df: pd.DataFrame) -> pd.Series:
    """仮説 2: 前走西田式スピード指数 TOP.

    前走の西田式スピード指数がレース内で最高の馬。
    能力指標が市場に完全には織り込まれていない可能性がある。
    """
    if "prev_speed_nishida" not in df.columns:
        return pd.Series(False, index=df.index)
    # レース内で最高の指数を持つ馬
    max_per_race = df.groupby("race_id")["prev_speed_nishida"].transform("max")
    return (df["prev_speed_nishida"] == max_per_race) & df["prev_speed_nishida"].notna() & (max_per_race > 0)


def signal_last_3f_fastest(df: pd.DataFrame) -> pd.Series:
    """仮説 3: 前走上がり 3F 最速馬.

    前走の上がり 3F タイムがレース内で最速の馬。
    末脚能力の過小評価を狙う。
    """
    if "prev_last_3f" not in df.columns:
        return pd.Series(False, index=df.index)
    # 上がりタイムは小さいほど速い。レース内最小 = 最速
    min_per_race = df.groupby("race_id")["prev_last_3f"].transform("min")
    return (df["prev_last_3f"] == min_per_race) & df["prev_last_3f"].notna() & (min_per_race > 0)


def signal_weight_loss_longshot(df: pd.DataFrame) -> pd.Series:
    """仮説 4: 馬体重大幅減 x 人気薄(符号修正版).

    馬体重が -10kg 以上減少し、かつ 6 番人気以下。
    市場が減量に過剰反応している可能性がある。
    signed_weight_diff は data_loader で符号復元済み。
    """
    swd = df.get("signed_weight_diff", pd.Series(0, index=df.index))
    return (swd <= -10) & (df["popularity"] >= 6) & swd.notna()


def signal_layoff_proven(df: pd.DataFrame) -> pd.Series:
    """仮説 5: 休み明け x 実績馬(race_entry_stats 版).

    60 日以上の休養明けだが、出走時点スナップショットで通算勝率 15% 以上。
    horse_win_rate は race_entry_stats 由来でリーク防止済み。
    """
    wr = df.get("horse_win_rate", pd.Series(dtype=float))
    return (df["interval_days"] >= 60) & (wr >= 0.15) & df["interval_days"].notna() & wr.notna()


def signal_top_jockey_longshot(df: pd.DataFrame) -> pd.Series:
    """仮説 6: 騎手 TOP x 人気薄(race_entry_stats 版).

    騎手通算勝率が上位(10% 以上)だが、4 番人気以下に騎乗。
    jockey_career_win_rate は race_entry_stats 由来でリーク防止済み。
    """
    jwr = df.get("jockey_career_win_rate", pd.Series(dtype=float))
    return (jwr >= 0.10) & (df["popularity"] >= 4) & jwr.notna()


def signal_jockey_year_hot(df: pd.DataFrame) -> pd.Series:
    """仮説 7: 当年好調騎手 x 人気薄(race_entry_stats 版).

    騎手の当年勝率が 15% 以上(かつ 30 走以上)で 4 番人気以下。
    当年の好調度が市場に遅れて反映される可能性を狙う。
    jockey_year_win_rate は race_entry_stats 由来でリーク防止済み。
    """
    ywr = df.get("jockey_year_win_rate", pd.Series(dtype=float))
    yst = df.get("jockey_year_starts", pd.Series(0, index=df.index))
    return (ywr >= 0.15) & (yst >= 30) & (df["popularity"] >= 4) & ywr.notna()


def signal_course_specialist(df: pd.DataFrame) -> pd.Series:
    """仮説 8: コース巧者(race_entry_stats 版).

    該当コースでの複勝率が 50% 以上(かつ 5 走以上)。
    horse_course_show_rate / horse_course_starts は
    race_entry_stats から動的マッピング済みでリーク防止済み。
    """
    csr = df.get("horse_course_show_rate", pd.Series(dtype=float))
    cst = df.get("horse_course_starts", pd.Series(0, index=df.index))
    return (csr >= 0.50) & (cst >= 5) & csr.notna()


def signal_front_runner_small_field(df: pd.DataFrame) -> pd.Series:
    """仮説 9: 逃げ馬 x 少頭数(race_entry_stats 版).

    過去の脚質分布で逃げ確率 40% 以上(かつ 3 走以上)、出走頭数 10 頭以下。
    事後データの running_style_type ではなく、出走時点の horse_front_runner_prob を使用。
    """
    frp = df.get("horse_front_runner_prob", pd.Series(0, index=df.index))
    hrc = df.get("horse_race_count", pd.Series(0, index=df.index))
    return (frp >= 0.40) & (hrc >= 3) & (df["starter_count"] <= 10)


def signal_inner_draw_sprint(df: pd.DataFrame) -> pd.Series:
    """仮説 10: 内枠 x 短距離.

    枠番 1-2 かつ距離 1400m 以下。
    短距離の内枠有利を狙う(リーク要素なし)。
    """
    return (df["bracket_number"] <= 2) & (df["distance"] <= 1400)


def signal_jockey_course_specialist(df: pd.DataFrame) -> pd.Series:
    """仮説 11: 騎手コース巧者 x 人気薄.

    騎手のコース別勝率が 15% 以上(かつ 50 走以上)で 5 番人気以下。
    騎手のコース適性は市場が見落としやすい。
    """
    jcwr = df.get("jockey_course_win_rate", pd.Series(dtype=float))
    jcst = df.get("jockey_course_starts", pd.Series(0, index=df.index))
    return (jcwr >= 0.15) & (jcst >= 50) & (df["popularity"] >= 5) & jcwr.notna()


def signal_trainer_top_longshot(df: pd.DataFrame) -> pd.Series:
    """仮説 12: 調教師 TOP x 人気薄.

    調教師通算勝率が 12% 以上(かつ 200 走以上)で 5 番人気以下。
    trainer_career_win_rate は race_entry_stats 由来でリーク防止済み。
    """
    twr = df.get("trainer_career_win_rate", pd.Series(dtype=float))
    tst = df.get("trainer_career_starts", pd.Series(0, index=df.index))
    return (twr >= 0.12) & (tst >= 200) & (df["popularity"] >= 5) & twr.notna()


# ---------------------------------------------------------------------------
# Step 2b: 複合シグナル(ファクター組み合わせ)
# ---------------------------------------------------------------------------


def signal_speed_and_last3f(df: pd.DataFrame) -> pd.Series:
    """複合 1: 前走指数 TOP かつ前走上がり 3F 最速.

    スピードと末脚の両方でレース内 TOP の馬。
    単一ファクターでは B ゾーン 79-80% だが組み合わせで精度向上を狙う。
    """
    return signal_speed_figure_top(df) & signal_last_3f_fastest(df)


def signal_course_specialist_layoff(df: pd.DataFrame) -> pd.Series:
    """複合 2: コース巧者 かつ 休み明け.

    該当コースで好成績(show_rate>=50%, 5走以上)かつ 60 日以上の休養明け。
    コース実績馬の休み明け = 人気が落ちやすいが実力は維持。
    """
    return signal_course_specialist(df) & ((df["interval_days"] >= 60) & df["interval_days"].notna())


def signal_dm_top_speed_top(df: pd.DataFrame) -> pd.Series:
    """複合 3: DM 予想 1 位 かつ 前走指数 TOP.

    JRA 公式予想とスピード指数が一致して高評価するが人気は低い馬。
    """
    return signal_dm_rank_vs_popularity(df) & signal_speed_figure_top(df)


def signal_top_jockey_course(df: pd.DataFrame) -> pd.Series:
    """複合 4: 騎手 TOP x コース巧者(馬).

    騎手通算勝率 10% 以上で、馬がコース巧者(show_rate>=50%, 5走以上)。
    騎手の腕 + 馬のコース適性の二重過小評価を狙う。
    """
    jwr = df.get("jockey_career_win_rate", pd.Series(dtype=float))
    return (jwr >= 0.10) & jwr.notna() & signal_course_specialist(df)


def signal_speed_top_b_zone(df: pd.DataFrame) -> pd.Series:
    """複合 5: 前走指数 TOP x B ゾーン(5-20 倍)限定.

    B ゾーンに限定した指数 TOP。A ゾーンの「すでに高評価」を除外し、
    C ゾーンの「ノイズ」を除外することで精度向上を狙う。
    """
    return signal_speed_figure_top(df) & (df["odds"] >= 5.0) & (df["odds"] < 20.0)


def signal_multi_factor_score(df: pd.DataFrame) -> pd.Series:
    """複合 6: マルチファクタースコア(3 つ以上のシグナルが一致).

    以下 5 つのファクターのうち 3 つ以上に該当する馬:
    - DM 予想 1 位(人気不一致)
    - 前走西田式指数 TOP
    - 前走上がり 3F 最速
    - 騎手 TOP(勝率 10% 以上)
    - コース巧者(show_rate >= 50%)
    """
    jwr = df.get("jockey_career_win_rate", pd.Series(0.0, index=df.index))
    csr = df.get("horse_course_show_rate", pd.Series(0.0, index=df.index))
    cst = df.get("horse_course_starts", pd.Series(0, index=df.index))

    score = (
        signal_dm_rank_vs_popularity(df).astype(int)
        + signal_speed_figure_top(df).astype(int)
        + signal_last_3f_fastest(df).astype(int)
        + ((jwr >= 0.10) & jwr.notna()).astype(int)
        + ((csr >= 0.50) & (cst >= 5) & csr.notna()).astype(int)
    )
    return score >= 3


# ---------------------------------------------------------------------------
# シグナル関数のレジストリ
# ---------------------------------------------------------------------------

EDGE_HYPOTHESES: list[tuple[str, SignalFunc]] = [
    ("DM予想1位vs人気不一致", signal_dm_rank_vs_popularity),
    ("前走西田式指数TOP", signal_speed_figure_top),
    ("前走上がり3F最速", signal_last_3f_fastest),
    ("馬体重大幅減x人気薄", signal_weight_loss_longshot),
    ("休み明けx実績馬", signal_layoff_proven),
    ("騎手TOPx人気薄", signal_top_jockey_longshot),
    ("当年好調騎手x人気薄", signal_jockey_year_hot),
    ("コース巧者", signal_course_specialist),
    ("逃げ馬x少頭数", signal_front_runner_small_field),
    ("内枠x短距離", signal_inner_draw_sprint),
    ("騎手コース巧者x人気薄", signal_jockey_course_specialist),
    ("調教師TOPx人気薄", signal_trainer_top_longshot),
]

COMPOSITE_HYPOTHESES: list[tuple[str, SignalFunc]] = [
    ("複合:指数TOP+上がり3F", signal_speed_and_last3f),
    ("複合:コース巧者+休み明け", signal_course_specialist_layoff),
    ("複合:DM1位+指数TOP", signal_dm_top_speed_top),
    ("複合:騎手TOP+コース巧者", signal_top_jockey_course),
    ("複合:指数TOPxBゾーン", signal_speed_top_b_zone),
    ("複合:マルチファクター3+", signal_multi_factor_score),
]


def _run_hypothesis_list(
    df: pd.DataFrame,
    hypotheses: list[tuple[str, SignalFunc]],
    bet_type: str,
) -> list[TradingResult]:
    """仮説リストを実行し、ゾーン別の TradingResult を返す."""
    all_results: list[TradingResult] = []
    for name, signal_func in hypotheses:
        signal = signal_func(df)
        n_signals = int(signal.sum())
        logger.info("シグナル生成", hypothesis=name, n_signals=n_signals)

        if n_signals == 0:
            logger.warning("シグナルなし、スキップ", hypothesis=name)
            continue

        results = evaluate_signal_all_zones(df, signal, name, bet_type)
        all_results.extend(results)

    return all_results


def run_all_hypotheses(
    df: pd.DataFrame,
    bet_type: str = "win",
) -> list[TradingResult]:
    """全仮説(単一ファクター)を実行し、ゾーン別の TradingResult を返す.

    Args:
        df: バックテスト用 DataFrame.
        bet_type: "win"(単勝) or "place"(複勝).

    Returns:
        全仮説 x 全ゾーンの TradingResult リスト.
    """
    return _run_hypothesis_list(df, EDGE_HYPOTHESES, bet_type)


def run_composite_hypotheses(
    df: pd.DataFrame,
    bet_type: str = "win",
) -> list[TradingResult]:
    """複合シグナル仮説を実行し、ゾーン別の TradingResult を返す.

    Args:
        df: バックテスト用 DataFrame.
        bet_type: "win"(単勝) or "place"(複勝).

    Returns:
        複合仮説 x 全ゾーンの TradingResult リスト.
    """
    return _run_hypothesis_list(df, COMPOSITE_HYPOTHESES, bet_type)
