"""バックテスト分析の CLI エントリーポイント.

``uv run python -m vanguard.analysis`` で実行する。

Phase 1b: race_entry_stats ベースのリーク防止済みファクター検証。
Step 1: ベースライン(人気別・ゾーン別 ROI + alpha 妥当性検証)
Step 2: ファクター検証(12 仮説 x 4 ゾーン)
Step 3: EV 戦略(Step 2 で EDGE 判定されたファクターのみ)
"""

import sys

import pandas as pd
import structlog

from vanguard.analysis.backtest import TradingResult, cap_odds
from vanguard.analysis.data_loader import build_backtest_dataframe, load_odds_t30_snapshot
from vanguard.analysis.edges import (
    baseline_benchmark_fav1,
    baseline_odds_zone_roi,
    baseline_popularity_roi,
    run_all_hypotheses,
    run_composite_hypotheses,
)
from vanguard.config import settings_analysis

logger = structlog.get_logger()


def _print_header(title: str) -> None:
    """セクションヘッダを出力する."""
    logger.info("=" * 60)
    logger.info(title)
    logger.info("=" * 60)


def _print_trading_results(results: list[TradingResult]) -> None:
    """TradingResult のリストをテーブル形式で出力する."""
    if not results:
        logger.info("結果なし")
        return

    rows = []
    for r in results:
        rows.append(
            {
                "name": r.name,
                "zone": r.odds_zone,
                "n_bets": r.n_bets,
                "n_hits": r.n_hits,
                "hit%": f"{r.hit_rate:.1%}",
                "ROI": f"{r.roi:.1%}",
                "ROI@0.85": f"{r.roi_alpha085:.1%}",
                "ROI@0.90": f"{r.roi_alpha090:.1%}",
                "avg_odds": f"{r.avg_odds:.1f}",
                "maxDD": f"{r.max_drawdown:.1%}",
                "sharpe": f"{r.sharpe_ratio:.3f}",
                "p_val": f"{r.p_value:.4f}",
                "edge": r.edge_assessment,
            }
        )

    result_df = pd.DataFrame(rows)
    logger.info("\n" + result_df.to_string(index=False))


def _run_alpha_validation(df: pd.DataFrame) -> None:
    """alpha 妥当性検証: T-30オッズ(snapshots.t6)と確定オッズの乖離率を調べる."""
    _print_header("alpha 妥当性検証(race_entries.odds_anomaly snapshots.t6)")

    try:
        odds_t30 = load_odds_t30_snapshot()
    except Exception as e:
        logger.warning("T-30オッズのロードに失敗、スキップ", error=str(e))
        return

    if odds_t30.empty:
        logger.info("T-30オッズデータなし、スキップ")
        return

    final_pre = odds_t30[["race_id", "horse_number", "odds_t30"]].rename(columns={"odds_t30": "pre_final_odds"})
    final_confirmed = (
        df[["race_id", "horse_number", "odds"]].drop_duplicates().rename(columns={"odds": "confirmed_odds"})
    )

    merged = final_pre.merge(final_confirmed, on=["race_id", "horse_number"], how="inner")
    if merged.empty:
        logger.info("T-30オッズと確定オッズのマッチなし、スキップ")
        return

    merged["divergence_ratio"] = merged["confirmed_odds"] / merged["pre_final_odds"]

    # 人気帯別にまとめる
    merged = merged.merge(
        df[["race_id", "horse_number", "popularity"]].drop_duplicates(),
        on=["race_id", "horse_number"],
        how="left",
    )

    summary_rows = []
    for label, lo, hi in [("A(1-4.9倍)", 1.0, 5.0), ("B(5-19.9倍)", 5.0, 20.0), ("C(20倍+)", 20.0, 9999.0)]:
        zone = merged[(merged["confirmed_odds"] >= lo) & (merged["confirmed_odds"] < hi)]
        if zone.empty:
            continue
        summary_rows.append(
            {
                "zone": label,
                "n": len(zone),
                "mean_ratio": f"{zone['divergence_ratio'].mean():.3f}",
                "median_ratio": f"{zone['divergence_ratio'].median():.3f}",
                "p10_ratio": f"{zone['divergence_ratio'].quantile(0.10):.3f}",
                "p90_ratio": f"{zone['divergence_ratio'].quantile(0.90):.3f}",
            }
        )

    if summary_rows:
        summary_df = pd.DataFrame(summary_rows)
        logger.info("確定オッズ / 確定前最終オッズ の乖離比率")
        logger.info("(1.0 = 変動なし、>1.0 = 確定で上昇、<1.0 = 確定で下落)")
        logger.info("\n" + summary_df.to_string(index=False))
    else:
        logger.info("ゾーン別集計のデータなし")


def _run_step1(df: pd.DataFrame) -> None:
    """Step 1: ベースライン分析."""
    _print_header("Step 1: ベースライン(市場効率性の確認)")

    # 人気別回収率
    pop_roi = baseline_popularity_roi(df)
    logger.info("人気別回収率テーブル")
    logger.info("\n" + pop_roi.to_string(index=False))

    # ゾーン別回収率
    zone_roi = baseline_odds_zone_roi(df)
    logger.info("ゾーン別回収率テーブル")
    logger.info("\n" + zone_roi.to_string(index=False))

    # ベンチマーク: 1 番人気
    benchmark = baseline_benchmark_fav1(df)
    logger.info(
        "ベンチマーク(1番人気全買い)",
        roi=f"{benchmark.roi:.1%}",
        roi_085=f"{benchmark.roi_alpha085:.1%}",
        hit_rate=f"{benchmark.hit_rate:.1%}",
        n_bets=benchmark.n_bets,
    )

    # alpha 妥当性検証
    _run_alpha_validation(df)


def _run_step2(df: pd.DataFrame) -> list[TradingResult]:
    """Step 2: ファクター検証."""
    _print_header("Step 2a: 単一ファクター検証(12 仮説 x 4 ゾーン)")

    # 単勝
    results_win = run_all_hypotheses(df, bet_type="win")
    logger.info("--- 単勝 ---")
    _print_trading_results(results_win)

    # 複勝
    results_place = run_all_hypotheses(df, bet_type="place")
    logger.info("--- 複勝 ---")
    _print_trading_results(results_place)

    # Step 2b: 複合シグナル
    _print_header("Step 2b: 複合シグナル検証(6 仮説 x 4 ゾーン)")

    composite_win = run_composite_hypotheses(df, bet_type="win")
    logger.info("--- 複合 単勝 ---")
    _print_trading_results(composite_win)

    composite_place = run_composite_hypotheses(df, bet_type="place")
    logger.info("--- 複合 複勝 ---")
    _print_trading_results(composite_place)

    return results_win + results_place + composite_win + composite_place


def _run_step3(df: pd.DataFrame, results: list[TradingResult]) -> None:
    """Step 3: EV 戦略(EDGE 判定されたファクターのみ)."""
    _print_header("Step 3: EV 戦略")

    edge_results = [r for r in results if r.edge_assessment == "EDGE" and r.odds_zone == "ALL"]
    marginal_results = [r for r in results if r.edge_assessment == "MARGINAL" and r.odds_zone == "ALL"]

    if not edge_results and not marginal_results:
        logger.info("EDGE / MARGINAL 判定されたファクターなし。Phase 1 完了")
        logger.info("次ステップ: ファクターの組み合わせや閾値調整を検討")
        return

    if edge_results:
        logger.info(f"EDGE 判定された戦略: {len(edge_results)} 件")
        for r in edge_results:
            logger.info(f"  [{r.bet_type}] {r.name}: ROI@0.85={r.roi_alpha085:.1%}, p={r.p_value:.4f}, n={r.n_bets}")

    if marginal_results:
        logger.info(f"MARGINAL 判定された戦略: {len(marginal_results)} 件")
        for r in marginal_results:
            logger.info(f"  [{r.bet_type}] {r.name}: ROI@0.85={r.roi_alpha085:.1%}, p={r.p_value:.4f}, n={r.n_bets}")

    # Kelly Criterion シミュレーション(EDGE 判定のみ)
    if edge_results:
        _print_header("Kelly Criterion シミュレーション")
        for r in edge_results:
            _simulate_kelly(df, r)


def _simulate_kelly(df: pd.DataFrame, result: TradingResult) -> None:
    """Kelly Criterion による資金配分シミュレーション.

    Args:
        df: バックテスト用 DataFrame.
        result: EDGE 判定された TradingResult.
    """
    cfg = settings_analysis

    # 該当シグナルを再生成(名前からシグナル関数を検索)
    from vanguard.analysis.edges import EDGE_HYPOTHESES

    signal_func = None
    for name, func in EDGE_HYPOTHESES:
        if name == result.name:
            signal_func = func
            break

    if signal_func is None:
        logger.warning("シグナル関数が見つからない", name=result.name)
        return

    signal = signal_func(df)
    bet_df = df[signal].copy().sort_values(["race_date", "race_id"])

    if bet_df.empty:
        return

    capped = cap_odds(bet_df["odds"])
    is_hit = bet_df["post_final_position"] == 1 if result.bet_type == "win" else bet_df["post_final_position"] <= 3

    # 推定勝率 = 観測的中率(Step 2 の結果)
    p_est = result.hit_rate
    initial_bankroll = 100_000.0
    bankroll = initial_bankroll
    bankroll_history = [bankroll]
    max_bet_fraction = 0.10  # 1 回のベットは資金の最大 10%

    for i in range(len(bet_df)):
        odds_val = float(capped.iloc[i]) * cfg.alpha_strict
        b = odds_val - 1.0
        if b <= 0:
            continue

        # Kelly: f = (p*b - q) / b、1/4 Kelly に抑制
        q = 1 - p_est
        f_full = (p_est * b - q) / b
        f = max(0.0, min(f_full * cfg.kelly_fraction, max_bet_fraction))

        bet_amount = bankroll * f
        bet_amount = max(100.0, min(bet_amount, bankroll * 0.5))

        if bet_amount > bankroll:
            bet_amount = bankroll

        if is_hit.iloc[i]:
            bankroll += bet_amount * b
        else:
            bankroll -= bet_amount

        if bankroll < 100:
            logger.info(
                f"Kelly シミュレーション: {result.name} [{result.bet_type}] - 破産",
                bet_number=i + 1,
                remaining=f"{bankroll:.0f}",
            )
            return

        bankroll_history.append(bankroll)

    final_roi = bankroll / initial_bankroll
    peak = max(bankroll_history)
    trough_after_peak = min(bankroll_history[bankroll_history.index(peak) :])
    max_dd = (peak - trough_after_peak) / peak if peak > 0 else 0

    logger.info(
        f"Kelly シミュレーション: {result.name} [{result.bet_type}]",
        initial=f"{initial_bankroll:,.0f}",
        final=f"{bankroll:,.0f}",
        roi=f"{final_roi:.1%}",
        max_drawdown=f"{max_dd:.1%}",
        n_bets=len(bet_df),
    )


def main() -> None:
    """メインエントリーポイント."""
    logger.info("バックテスト分析を開始")
    logger.info(
        "設定",
        odds_cap=settings_analysis.odds_cap,
        alpha_strict=settings_analysis.alpha_strict,
        alpha_standard=settings_analysis.alpha_standard,
        min_bets=settings_analysis.min_bets_for_edge,
    )

    try:
        # データロード
        df = build_backtest_dataframe()

        # Step 1
        _run_step1(df)

        # Step 2
        results = _run_step2(df)

        # Step 3
        _run_step3(df, results)

        logger.info("バックテスト分析が完了")

    except Exception:
        logger.exception("バックテスト分析でエラーが発生")
        sys.exit(1)


if __name__ == "__main__":
    main()
