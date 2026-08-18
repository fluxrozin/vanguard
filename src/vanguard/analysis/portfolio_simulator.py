"""フェーズ1: 予測固定ポートフォリオシミュレータ."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Final, Literal, cast

import numpy as np
import pandas as pd
import structlog
from pydantic import BaseModel, Field, field_validator

from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights
from vanguard.analysis.bet_type_spec import apply_bet_type_spec_race_stake_profile
from vanguard.analysis.metrics_utils import compute_drawdown, compute_sharpe_ratio
from vanguard.analysis.pandas_datetime import as_normalized_timestamp
from vanguard.analysis.race_type import classify_race_type_from_df
from vanguard.analysis.zone import (
    ZoneLabel,
    implied_probability,
    kl_zone_multiplier,
    resolve_rank_ratio,
    signed_kl,
)

if TYPE_CHECKING:
    from vanguard.analysis.bet_type_calibrator import BetTypeCalibrators

logger = structlog.get_logger()
_BET_UNIT_JPY = 100

BetType = Literal["win", "show", "wide", "frame_quinella", "quinella", "exacta", "trio", "trifecta"]
ALL_BET_TYPES: tuple[BetType, ...] = (
    "win",
    "show",
    "wide",
    "frame_quinella",
    "quinella",
    "exacta",
    "trio",
    "trifecta",
)

# L2 収益ゲート用: 的中時の払戻オッズを `odds_adj` から**追加で**この率だけ悪化させたストレス。
# (`profitability_runner` の rolling が用いる「EV 計算スリッページ率 0.03」とは別経路の定義である)
L2_SETTLEMENT_EXTRA_SLIPPAGE_STRESS_RATE: Final[float] = 0.03


class NoBetConfig(BaseModel):
    """No-Bet判定の閾値."""

    skip_if_odds_drop_gt: float = 0.15
    skip_if_volatility_gt: float = 0.25
    skip_if_feature_missing_rate_gt: float = 0.30
    min_race_ev: float = 0.0
    min_confidence_gap: float = 0.03
    # None: 差不足でレース全体 NO_BET(現行)。非空: 閾値数値は据え置き、指定券種だけ候補除外。
    confidence_gap_applies_to_bet_types: list[str] | None = None


class GradeSpecialConfig(BaseModel):
    """重賞特例の設定."""

    enabled: bool = False
    target_grade_cds: list[str] = Field(default_factory=lambda: ["A", "B", "C", "D"])
    relaxable_no_bet_reasons: list[str] = Field(default_factory=lambda: ["min_race_ev", "min_confidence_gap"])
    bet_amount_multiplier: float = 1.0
    max_bet_per_ticket_grade: int = 0
    max_bet_per_race_grade: int = 0
    max_bet_per_day_grade: int = 0
    grade_budget_ratio_per_day: float = 0.0


StakingMode = Literal["fixed", "fractional_kelly", "halt"]


def _default_liquidity_pool_sizes_by_bet_type() -> dict[BetType, int]:
    return {
        "win": 3_000_000,
        "show": 4_000_000,
        "wide": 3_000_000,
        "frame_quinella": 2_000_000,
        "quinella": 2_000_000,
        "exacta": 1_500_000,
        "trio": 1_000_000,
        "trifecta": 800_000,
    }


class PortfolioParams(BaseModel):
    """ポートフォリオ探索パラメータ."""

    w_win: float = 0.5
    w_show: float = 0.3
    w_wide: float = 0.2
    w_frame_quinella: float = 0.0
    w_quinella: float = 0.0
    w_exacta: float = 0.0
    w_trio: float = 0.0
    w_trifecta: float = 0.0
    ev_threshold_win: float = 0.0
    ev_threshold_show: float = 0.0
    ev_threshold_wide: float = 0.0
    ev_threshold_frame_quinella: float = 0.0
    ev_threshold_quinella: float = 0.0
    ev_threshold_exacta: float = 0.0
    ev_threshold_trio: float = 0.0
    ev_threshold_trifecta: float = 0.0
    min_odds_win: float = 1.1
    max_odds_win: float = 80.0
    min_odds_show: float = 1.1
    max_odds_show: float = 20.0
    min_odds_wide: float = 1.1
    max_odds_wide: float = 40.0
    min_odds_frame_quinella: float = 1.1
    max_odds_frame_quinella: float = 80.0
    min_odds_quinella: float = 1.1
    max_odds_quinella: float = 80.0
    min_odds_exacta: float = 1.1
    max_odds_exacta: float = 120.0
    min_odds_trio: float = 5.0
    max_odds_trio: float = 500.0
    min_odds_trifecta: float = 10.0
    max_odds_trifecta: float = 2000.0
    fixed_bet_amount: int = 100
    max_bet_per_race: int = 2000
    max_bet_per_day: int = 30000
    max_tickets_per_race_per_type: int = 2
    odds_slippage_rate: float = 0.03
    high_odds_threshold: float = 20.0
    high_odds_decay: float = 0.6
    wide_pair_topk: int = 6
    wide_odds_multiplier: float = 0.6
    quinella_pair_topk: int = 6
    frame_quinella_pair_topk: int = 6
    quinella_odds_multiplier: float = 1.2
    exacta_odds_multiplier: float = 1.6
    quinella_prob_multiplier: float = 7.0
    exacta_prob_multiplier: float = 3.5
    trio_topk: int = 6
    trio_odds_multiplier: float = 3.0
    trio_prob_multiplier: float = 20.0
    trifecta_topk: int = 6
    trifecta_odds_multiplier: float = 5.0
    trifecta_prob_multiplier: float = 10.0
    joint_distribution_mode: Literal["independent", "plackett_luce"] = "independent"
    plackett_luce_mc_samples: int = Field(default=1000, ge=100, le=5000)
    decision_score_threshold: float = Field(default=0.0, ge=0.0, le=1.0)
    decision_model_path: str | None = None
    odds_slippage_rate_trio: float = 0.05
    odds_slippage_rate_trifecta: float = 0.08
    enable_domain_decay_odds5to10_pop4to6: bool = False
    domain_decay_odds5to10_pop4to6: float = 1.0
    no_bet: NoBetConfig = Field(default_factory=NoBetConfig)
    grade_special: GradeSpecialConfig = Field(default_factory=GradeSpecialConfig)
    single_race_max_bet_per_race: int = 3000
    single_race_max_tickets_total: int = 6
    single_race_max_tickets_per_bet_type: int = 4
    single_race_min_expected_return_index: float = 1.03
    single_race_max_share_per_bet_type: float = 0.6
    single_race_max_share_per_horse: float = 1.0
    single_race_min_total_expected_profit_jpy: int = 0
    single_race_selector_mode: Literal["greedy", "milp"] = "greedy"
    meta_ev_separation_enabled: bool = Field(
        default=True,
        description="M-10 案 A: Stage1 確率を EV に使い Meta は selection_weight のみ",
    )
    meta_selection_weight_mode: Literal["min_shift", "softmax"] = Field(
        default="min_shift",
        description="M-10 案 B: softmax 時は OOF 学習温度で Meta 順位重みを確率写像",
    )
    single_race_objective_profit_sum_weight: float = 1.0
    single_race_objective_profit_median_weight: float = 0.0
    single_race_objective_profit_p10_weight: float = 0.0
    single_race_objective_ticket_count_weight: float = 0.0
    single_race_objective_concentration_penalty_weight: float = 0.0
    # confidence を券別的中確率の代理とし、1 - Π(1-p) を目的に加算する重み(0 で従来どおり)
    single_race_objective_or_hit_weight: float = Field(default=0.0, ge=0.0)
    single_race_gate_min_ticket_count: int = 1
    single_race_gate_min_profit_p10_jpy: float = -1_000_000.0
    single_race_gate_max_concentration_share: float = 1.0
    single_race_min_distinct_horses: int = 1
    single_race_max_distinct_horses: int = 18
    single_race_stake_scaling_mode: Literal["none", "moderate"] = "moderate"
    # 単体レース: 第1段選抜後に残予算で相関を抑えつつ的中寄り券を足すカバー通過
    single_race_cover_pass_enabled: bool = False
    # カバー通過 ON 時、第1段のレース予算に上乗せして第2段のみで使える枠(円)
    single_race_cover_pass_extra_budget_jpy: int = Field(default=0, ge=0)
    single_race_cover_eri_discount: float = 0.03
    # カバー通過: 既に同一2着の馬単があるとき、追加馬単を許す条件(第2段のみ)
    single_race_cover_exacta_same_second_min_eri: float = 1.08
    single_race_cover_exacta_same_second_min_expected_profit_jpy: float = 0.0
    single_race_cover_exacta_same_second_max_extra_per_second: int = 1

    # --- Phase B: パラメトリック校正 ---
    show_prob_multiplier: float = 2.1
    show_prob_cap: float = 0.98
    show_odds_slope: float = 0.42
    show_odds_intercept: float = 0.70
    cooccurrence_top3: float = 1.10
    cooccurrence_mid: float = 0.95
    cooccurrence_low: float = 0.80

    # --- Phase B: 分数ケリー配分 ---
    staking_mode: StakingMode = "fixed"
    kelly_fraction: float = 0.25
    kelly_bankroll: int = 100_000
    kelly_max_bet_per_ticket: int = 1000
    # P7 shrink: ガードレール乗数 (1.0=通常 · 0.5=慎重 · 0.0=halt 相当)
    guardrail_multiplier: float = Field(default=1.0, ge=0.0, le=1.0)
    liquidity_cap_enabled: bool = False
    liquidity_max_pool_share_per_ticket: float = 0.01
    liquidity_min_ticket_jpy: int = 100
    liquidity_default_pool_size_by_bet_type: dict[BetType, int] = cast(
        dict[BetType, int],
        Field(default_factory=_default_liquidity_pool_sizes_by_bet_type),
    )

    # --- Doctrine P2: Zone Doctrine (既定無効で現行数値不変) ---
    zone_filter_enabled: bool = False
    zone_min_ev_a: float = 1.05
    zone_min_ev_b: float = 1.10
    zone_min_ev_c: float = 1.30
    zone_share_min: dict[str, float] = Field(default_factory=lambda: {"A": 0.10, "B": 0.30, "C": 0.00})
    zone_share_max: dict[str, float] = Field(default_factory=lambda: {"A": 0.40, "B": 0.70, "C": 0.20})

    # --- Doctrine P3: signed KL x Zone 6 マス (既定無効で現行数値不変) ---
    kl_filter_enabled: bool = False
    kl_theta_high: float = 0.10
    kl_gamma: float = 2.0

    # --- Doctrine P6: race_type 5 分類 (既定無効) ---
    race_type_filter_enabled: bool = False
    race_type_skip_set: set[str] = Field(default_factory=lambda: {"SKIP"})
    # --- 新馬戦明示除外 (既定無効 · 有効時は race_type_skip / RACE_TYPE_SKIP) ---
    skip_maiden_races_enabled: bool = False

    # --- Phase C: ロバスト最適化 ---
    tau_win: float = 0.0
    tau_show: float = 0.0
    tau_wide: float = 0.0
    tau_frame_quinella: float = 0.0
    tau_quinella: float = 0.0
    tau_exacta: float = 0.0
    tau_trio: float = 0.0
    tau_trifecta: float = 0.0
    use_robust_ev: bool = False
    # 複勝オッズ推定が校正器の 1.1 最小フロアに張り付く場合、win 一次式へ差し替える (8 券種 L1 比較用)
    use_linear_show_odds_when_floored: bool = False
    # Phase C: 券別最小購入 (円)。L2c 探索枠。候補が無い券種には掛けない。0 未満は不可。floor>type_cap 等は
    # 当該券の下限制約を加えない。MILP 不可行なら従来どおり貪欲へフォールバック
    milp_min_spend_jpy_by_bet_type: dict[BetType, int] = Field(default_factory=dict)
    # hard: 合計購入円 >= floor を等式最適 (不可なら 2 段目へ)。soft: スラック+ペナルティ
    milp_min_spend_mode: Literal["hard", "soft"] = "hard"
    # 硬下限のみで行問題が空のとき、1 度だけ soft で再解する
    milp_on_hard_infeasible_try_soft: bool = True
    # soft: 1 円短かけあたり目的から減算 (ev スケールに合わせ小さめにとる)
    milp_min_spend_soft_penalty_per_yen: float = Field(default=0.0001, ge=0.0)
    # PuLP (CBC) 時間上限 (秒)
    milp_cbc_time_limit_sec: float = Field(default=5.0, ge=0.5, le=300.0)

    # --- Phase T U1: 保守プリセット再設計 ablation (既定 OFF で現行数値不変) ---
    # True のとき min_odds_wide を raw 推定オッズの下限除外に使う (馬連と同型)
    wide_min_odds_exclude_enabled: bool = False
    # 1番人気を含むワイド候補の EV 乗数 (1.0=無効)
    favorite_included_wide_ev_penalty: float = Field(default=1.0, ge=0.0, le=1.0)
    # 低オッズワイドの EV 乗数 (1.0=無効)
    low_odds_wide_ev_penalty: float = Field(default=1.0, ge=0.0, le=1.0)
    # low_odds_wide_ev_penalty を適用する raw ワイド推定オッズ上限
    low_odds_wide_ev_penalty_max_odds: float = Field(default=3.0, ge=0.0)

    @field_validator("milp_min_spend_jpy_by_bet_type", mode="after")
    @classmethod
    def _milp_mins_non_negative(cls, v: dict[BetType, int]) -> dict[BetType, int]:
        for _bt, jpy in v.items():
            if jpy < 0:
                msg = "milp_min_spend_jpy_by_bet_type の各値は 0 以上である"
                raise ValueError(msg)
        return v


@dataclass(frozen=True)
class SimulationMetrics:
    """シミュレーション評価指標."""

    roi_slippage_3pct: float
    max_drawdown: float
    sharpe_ratio: float
    n_bets: int
    total_bet: int
    total_return: int
    total_profit: int
    skip_rate: float
    skipped_race_count: int
    n_races: int
    turnover: float


@dataclass(frozen=True)
class WindowSimulationResult:
    """単一窓シミュレーション結果."""

    window: str
    metrics: SimulationMetrics
    race_decision: pd.DataFrame
    tickets: pd.DataFrame
    daily_summary: pd.DataFrame


def _cooccurrence_factor(pop_i: float, pop_j: float, params: PortfolioParams) -> float:
    p1 = int(max(1, min(pop_i, 18)))
    p2 = int(max(1, min(pop_j, 18)))
    bucket = max(p1, p2)
    if bucket <= 3:
        return params.cooccurrence_top3
    if bucket <= 8:
        return params.cooccurrence_mid
    return params.cooccurrence_low


def _prepare_predictions(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    if "target_show" not in out.columns:
        out["target_show"] = (pd.to_numeric(out["post_final_position"], errors="coerce").fillna(999) <= 3).astype(int)
    required = [
        "race_id",
        "horse_number",
        "race_date",
        "pred_proba",
        "odds",
        "post_final_position",
        "target_win",
        "target_show",
    ]
    missing = [c for c in required if c not in out.columns]
    if missing:
        msg = f"予測CSVの必須列不足: {missing}"
        raise ValueError(msg)
    out["popularity"] = pd.to_numeric(out.get("popularity", 9.0), errors="coerce").fillna(9.0)
    out["odds"] = pd.to_numeric(out["odds"], errors="coerce").fillna(1.1).clip(lower=1.1)
    out["pred_proba"] = pd.to_numeric(out["pred_proba"], errors="coerce").fillna(0.0).clip(lower=0.0, upper=1.0)
    return out


def _build_single_candidates(
    race_df: pd.DataFrame,
    params: PortfolioParams,
    *,
    bet_type: BetType,
    calibrators: BetTypeCalibrators | None = None,
) -> pd.DataFrame:
    if bet_type not in {"win", "show"}:
        return pd.DataFrame()
    out = race_df[
        ["race_id", "race_date", "horse_number", "pred_proba", "odds", "popularity", "post_final_position"]
    ].copy()
    out["bet_type"] = bet_type
    out["ticket_key"] = out["horse_number"].astype(str)
    if bet_type == "win":
        out["p_hit"] = out["pred_proba"]
        out["odds_raw"] = out["odds"]
        out["ev_threshold"] = params.ev_threshold_win
        out = out[(out["odds_raw"] >= params.min_odds_win) & (out["odds_raw"] <= params.max_odds_win)]
        out["is_hit"] = (out["post_final_position"] == 1).astype(int)
    else:
        from vanguard.analysis.bet_type_calibrator import predict_show_odds, predict_show_probability

        p_hit_arr = predict_show_probability(
            calibrators,
            out["pred_proba"].values,
            fallback_multiplier=params.show_prob_multiplier,
            fallback_cap=params.show_prob_cap,
        )
        p_show_odds = predict_show_odds(
            calibrators,
            out["odds"].values,
            fallback_slope=params.show_odds_slope,
            fallback_intercept=params.show_odds_intercept,
        )
        p_show_odds = np.atleast_1d(np.asarray(p_show_odds, dtype=np.float64))
        o_win = out["odds"].to_numpy(dtype=np.float64, copy=False)
        if params.use_linear_show_odds_when_floored and p_show_odds.size == o_win.size:
            linear = np.maximum(1.1, o_win * float(params.show_odds_slope) + float(params.show_odds_intercept))
            floored = p_show_odds <= 1.1001
            p_show_odds = np.where(floored, linear, p_show_odds)
        out["p_hit"] = p_hit_arr
        out["odds_raw"] = p_show_odds
        out["ev_threshold"] = params.ev_threshold_show
        out = out[(out["odds_raw"] >= params.min_odds_show) & (out["odds_raw"] <= params.max_odds_show)]
        out["is_hit"] = (out["post_final_position"] <= 3).astype(int)

    out["odds_adj"] = out["odds_raw"] * (1.0 - params.odds_slippage_rate)
    out["ev_adj"] = out["p_hit"] * out["odds_adj"] - 1.0
    out = out[out["ev_adj"] >= out["ev_threshold"]].copy()

    if params.use_robust_ev and bet_type != "win":
        from vanguard.analysis.bet_type_calibrator import predict_show_odds as _pso

        tau = params.tau_show
        p_low = out["p_hit"] * 0.85
        odds_q20 = _pso(calibrators, out["odds"].values, quantile="q20")
        out["eri_robust"] = p_low * odds_q20
        out = out[out["eri_robust"] >= 1.0 + tau].copy()

    return out


def _safe_pos(val: object) -> int:
    """post_final_position を安全に int 変換する。NaN は 99 を返す。"""
    try:
        if isinstance(val, (bool, int, float)):
            v = float(val)
        elif isinstance(val, str):
            raw = val.strip()
            if not raw:
                return 99
            v = float(raw)
        else:
            return 99
        if np.isnan(v):
            return 99
        return int(v)
    except (ValueError, TypeError):
        return 99


def _build_wide_candidates(
    race_df: pd.DataFrame,
    params: PortfolioParams,
    *,
    calibrators: BetTypeCalibrators | None = None,
) -> pd.DataFrame:
    base = race_df.sort_values("pred_proba", ascending=False).head(params.wide_pair_topk).copy()
    if len(base) < 2:
        return pd.DataFrame()

    from vanguard.analysis.bet_type_calibrator import get_wide_cooccurrence, predict_show_probability

    rows: list[dict[str, object]] = []
    for i in range(len(base)):
        for j in range(i + 1, len(base)):
            r_i = base.iloc[i]
            r_j = base.iloc[j]
            pair = f"{int(r_i['horse_number'])}-{int(r_j['horse_number'])}"
            p_show_i = float(
                predict_show_probability(
                    calibrators,
                    float(r_i["pred_proba"]),
                    fallback_multiplier=params.show_prob_multiplier,
                    fallback_cap=params.show_prob_cap,
                )[0]
            )
            p_show_j = float(
                predict_show_probability(
                    calibrators,
                    float(r_j["pred_proba"]),
                    fallback_multiplier=params.show_prob_multiplier,
                    fallback_cap=params.show_prob_cap,
                )[0]
            )
            corr = get_wide_cooccurrence(
                calibrators,
                float(r_i["popularity"]),
                float(r_j["popularity"]),
                fallback_top3=params.cooccurrence_top3,
                fallback_mid=params.cooccurrence_mid,
                fallback_low=params.cooccurrence_low,
            )
            p_joint = min(0.999, p_show_i * p_show_j * corr)
            odds_lb = max(
                params.min_odds_wide,
                min(float(r_i["odds"]), float(r_j["odds"])) * params.wide_odds_multiplier,
            )
            odds_adj = odds_lb * (1.0 - params.odds_slippage_rate)
            ev_adj = p_joint * odds_adj - 1.0
            if odds_lb > params.max_odds_wide or ev_adj < params.ev_threshold_wide:
                continue
            if params.use_robust_ev:
                p_low = p_joint * 0.85
                eri_robust = p_low * odds_adj
                if eri_robust < 1.0 + params.tau_wide:
                    continue
            rows.append(
                {
                    "race_id": r_i["race_id"],
                    "race_date": r_i["race_date"],
                    "bet_type": "wide",
                    "ticket_key": pair,
                    "horse_number": int(r_i["horse_number"]),
                    "horse_number_2": int(r_j["horse_number"]),
                    "p_hit": p_joint,
                    "odds_raw": odds_lb,
                    "odds_adj": odds_adj,
                    "ev_threshold": params.ev_threshold_wide,
                    "ev_adj": ev_adj,
                    "is_hit": int(
                        _safe_pos(r_i["post_final_position"]) <= 3 and _safe_pos(r_j["post_final_position"]) <= 3
                    ),
                    "popularity": max(float(r_i["popularity"]), float(r_j["popularity"])),
                }
            )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def _nested_quinella_bracket_odds(qb_df: pd.DataFrame | None) -> dict[str, dict[tuple[int, int], float]]:
    """`load_quinella_bracket_odds` の結果を race_id ごとの (枠ペア)->オッズ に変換する."""
    if qb_df is None or qb_df.empty:
        return {}
    out: dict[str, dict[tuple[int, int], float]] = {}
    work = qb_df.copy()
    work["race_id"] = work["race_id"].astype(str)
    for rid, grp in work.groupby("race_id", sort=False):
        inner: dict[tuple[int, int], float] = {}
        for _, row in grp.iterrows():
            lo = int(row["bracket_low"])
            hi = int(row["bracket_high"])
            key = (min(lo, hi), max(lo, hi))
            inner[key] = float(row["odds_value"])
        out[str(rid)] = inner
    return out


def _brackets_of_top_two_finishers(race_df: pd.DataFrame) -> tuple[int, int] | None:
    """1着・2着馬の枠番を昇順ペアで返す。取得できなければ None."""
    if "bracket_number" not in race_df.columns:
        return None
    pos = pd.to_numeric(race_df["post_final_position"], errors="coerce")
    row1 = race_df[pos == 1]
    row2 = race_df[pos == 2]
    if row1.empty or row2.empty:
        return None
    b1 = int(pd.to_numeric(row1.iloc[0]["bracket_number"], errors="coerce"))
    b2 = int(pd.to_numeric(row2.iloc[0]["bracket_number"], errors="coerce"))
    if b1 <= 0 or b2 <= 0:
        return None
    return (min(b1, b2), max(b1, b2))


def _build_frame_quinella_candidates(
    race_df: pd.DataFrame,
    params: PortfolioParams,
    *,
    calibrators: BetTypeCalibrators | None = None,
    qb_odds_by_pair: dict[tuple[int, int], float] | None = None,
) -> pd.DataFrame:
    """枠連候補を生成する.

    各枠の代表馬(pred_proba 最大)同士のペアを列挙し、馬連と同系の校正・オッズ近似を流用する。
    ``horse_number`` / ``horse_number_2`` には**枠番**を格納する。
    ``qb_odds_by_pair`` に ``(枠低, 枠高)`` キーがあれば ``odds.quinella_bracket`` の値を優先する。
    ``w_frame_quinella <= 0`` または ``bracket_number`` 列が無いときは空を返す。
    """
    if params.w_frame_quinella <= 0:
        return pd.DataFrame()
    if "bracket_number" not in race_df.columns:
        return pd.DataFrame()

    from vanguard.analysis.bet_type_calibrator import predict_quinella_odds, predict_quinella_probability

    work = race_df.copy()
    work["_bn"] = pd.to_numeric(work["bracket_number"], errors="coerce")
    work = work[work["_bn"].notna() & (work["_bn"] > 0)]
    if len(work) < 2:
        return pd.DataFrame()

    idx = work.groupby("_bn", sort=False)["pred_proba"].idxmax()
    reps = work.loc[idx].reset_index(drop=True)
    topk = max(2, int(params.frame_quinella_pair_topk))
    reps = reps.sort_values("pred_proba", ascending=False).head(topk).reset_index(drop=True)
    if len(reps) < 2:
        return pd.DataFrame()

    top2_pair = _brackets_of_top_two_finishers(race_df)

    rows: list[dict[str, object]] = []
    for i in range(len(reps)):
        for j in range(i + 1, len(reps)):
            r_i = reps.iloc[i]
            r_j = reps.iloc[j]
            b_i = int(r_i["_bn"])
            b_j = int(r_j["_bn"])
            b_lo, b_hi = (b_i, b_j) if b_i < b_j else (b_j, b_i)
            pair = f"{b_lo}-{b_hi}"

            p_win_i = float(r_i["pred_proba"])
            p_win_j = float(r_j["pred_proba"])
            p_pair = p_win_i * p_win_j

            fq_prob = float(
                predict_quinella_probability(
                    calibrators,
                    p_pair,
                    fallback_multiplier=params.quinella_prob_multiplier,
                    fallback_cap=0.999,
                )[0]
            )
            base_odds = min(float(r_i["odds"]), float(r_j["odds"]))
            db_o: float | None = None
            if qb_odds_by_pair is not None:
                raw_db = qb_odds_by_pair.get((b_lo, b_hi))
                if raw_db is not None and math.isfinite(raw_db) and raw_db >= params.min_odds_frame_quinella:
                    db_o = float(raw_db)

            if db_o is not None:
                fq_odds_raw = db_o
                fq_odds_adj = fq_odds_raw * (1.0 - params.odds_slippage_rate)
                fq_q20_odds_adj = fq_odds_adj * 0.95
            else:
                fq_odds_raw = max(
                    params.min_odds_frame_quinella,
                    float(
                        predict_quinella_odds(
                            calibrators,
                            base_odds,
                            fallback_multiplier=params.quinella_odds_multiplier,
                        )[0]
                    ),
                )
                fq_odds_adj = fq_odds_raw * (1.0 - params.odds_slippage_rate)
                fq_q20_odds_adj = float(
                    predict_quinella_odds(
                        calibrators,
                        base_odds,
                        quantile="q20",
                        fallback_multiplier=params.quinella_odds_multiplier,
                    )[0]
                ) * (1.0 - params.odds_slippage_rate)
            fq_ev_adj = fq_prob * fq_odds_adj - 1.0
            if not (
                fq_odds_raw <= params.max_odds_frame_quinella
                and fq_ev_adj >= params.ev_threshold_frame_quinella
                and (not params.use_robust_ev or fq_prob * 0.85 * fq_q20_odds_adj >= 1.0 + params.tau_frame_quinella)
            ):
                continue

            is_hit = 0
            if top2_pair is not None:
                is_hit = int(top2_pair == (b_lo, b_hi))

            rows.append(
                {
                    "race_id": r_i["race_id"],
                    "race_date": r_i["race_date"],
                    "bet_type": "frame_quinella",
                    "ticket_key": pair,
                    "horse_number": b_lo,
                    "horse_number_2": b_hi,
                    "p_hit": fq_prob,
                    "odds_raw": fq_odds_raw,
                    "odds_adj": fq_odds_adj,
                    "ev_threshold": params.ev_threshold_frame_quinella,
                    "ev_adj": fq_ev_adj,
                    "is_hit": is_hit,
                    "popularity": max(float(r_i["popularity"]), float(r_j["popularity"])),
                }
            )

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def _build_quinella_exacta_candidates(
    race_df: pd.DataFrame,
    params: PortfolioParams,
    *,
    calibrators: BetTypeCalibrators | None = None,
) -> pd.DataFrame:
    from vanguard.analysis.bet_type_calibrator import (
        predict_exacta_odds,
        predict_exacta_probability,
        predict_quinella_odds,
        predict_quinella_probability,
    )

    base = race_df.sort_values("pred_proba", ascending=False).head(params.quinella_pair_topk).copy()
    if len(base) < 2:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    for i in range(len(base)):
        for j in range(i + 1, len(base)):
            r_i = base.iloc[i]
            r_j = base.iloc[j]
            horse_1 = int(r_i["horse_number"])
            horse_2 = int(r_j["horse_number"])
            pair = f"{horse_1}-{horse_2}"

            p_win_1 = float(r_i["pred_proba"])
            p_win_2 = float(r_j["pred_proba"])
            p_pair = p_win_1 * p_win_2

            quinella_prob = float(
                predict_quinella_probability(
                    calibrators,
                    p_pair,
                    fallback_multiplier=params.quinella_prob_multiplier,
                    fallback_cap=0.999,
                )[0]
            )
            quinella_base_odds = min(float(r_i["odds"]), float(r_j["odds"]))
            quinella_odds_raw = max(
                params.min_odds_quinella,
                float(
                    predict_quinella_odds(
                        calibrators,
                        quinella_base_odds,
                        fallback_multiplier=params.quinella_odds_multiplier,
                    )[0]
                ),
            )
            quinella_odds_adj = quinella_odds_raw * (1.0 - params.odds_slippage_rate)
            quinella_ev_adj = quinella_prob * quinella_odds_adj - 1.0
            quinella_q20_odds_adj = float(
                predict_quinella_odds(
                    calibrators,
                    quinella_base_odds,
                    quantile="q20",
                    fallback_multiplier=params.quinella_odds_multiplier,
                )[0]
            ) * (1.0 - params.odds_slippage_rate)
            if (
                quinella_odds_raw <= params.max_odds_quinella
                and quinella_ev_adj >= params.ev_threshold_quinella
                and (
                    not params.use_robust_ev
                    or quinella_prob * 0.85 * quinella_q20_odds_adj >= 1.0 + params.tau_quinella
                )
            ):
                rows.append(
                    {
                        "race_id": r_i["race_id"],
                        "race_date": r_i["race_date"],
                        "bet_type": "quinella",
                        "ticket_key": pair,
                        "horse_number": horse_1,
                        "horse_number_2": horse_2,
                        "p_hit": quinella_prob,
                        "odds_raw": quinella_odds_raw,
                        "odds_adj": quinella_odds_adj,
                        "ev_threshold": params.ev_threshold_quinella,
                        "ev_adj": quinella_ev_adj,
                        "is_hit": int(
                            _safe_pos(r_i["post_final_position"]) <= 2 and _safe_pos(r_j["post_final_position"]) <= 2
                        ),
                        "popularity": max(float(r_i["popularity"]), float(r_j["popularity"])),
                    }
                )

            exacta_prob = float(
                predict_exacta_probability(
                    calibrators,
                    p_pair,
                    fallback_multiplier=params.exacta_prob_multiplier,
                    fallback_cap=0.999,
                )[0]
            )
            exacta_base_odds = max(float(r_i["odds"]), float(r_j["odds"]))
            exacta_odds_raw = max(
                params.min_odds_exacta,
                float(
                    predict_exacta_odds(
                        calibrators,
                        exacta_base_odds,
                        fallback_multiplier=params.exacta_odds_multiplier,
                    )[0]
                ),
            )
            exacta_odds_adj = exacta_odds_raw * (1.0 - params.odds_slippage_rate)
            exacta_ev_adj = exacta_prob * exacta_odds_adj - 1.0
            exacta_q20_odds_adj = float(
                predict_exacta_odds(
                    calibrators,
                    exacta_base_odds,
                    quantile="q20",
                    fallback_multiplier=params.exacta_odds_multiplier,
                )[0]
            ) * (1.0 - params.odds_slippage_rate)
            if (
                exacta_odds_raw <= params.max_odds_exacta
                and exacta_ev_adj >= params.ev_threshold_exacta
                and (not params.use_robust_ev or exacta_prob * 0.85 * exacta_q20_odds_adj >= 1.0 + params.tau_exacta)
            ):
                rows.append(
                    {
                        "race_id": r_i["race_id"],
                        "race_date": r_i["race_date"],
                        "bet_type": "exacta",
                        "ticket_key": pair,
                        "horse_number": horse_1,
                        "horse_number_2": horse_2,
                        "p_hit": exacta_prob,
                        "odds_raw": exacta_odds_raw,
                        "odds_adj": exacta_odds_adj,
                        "ev_threshold": params.ev_threshold_exacta,
                        "ev_adj": exacta_ev_adj,
                        # 簡易近似: 上位確率馬順を着順順序の代理とする。
                        "is_hit": int(
                            _safe_pos(r_i["post_final_position"]) == 1 and _safe_pos(r_j["post_final_position"]) == 2
                        ),
                        "popularity": max(float(r_i["popularity"]), float(r_j["popularity"])),
                    }
                )

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def _build_trio_trifecta_candidates(
    race_df: pd.DataFrame,
    params: PortfolioParams,
    *,
    calibrators: BetTypeCalibrators | None = None,
) -> pd.DataFrame:
    """三連複/三連単の候補を生成する.

    pred_proba 上位 topk 頭から組合せ(trio)と順列(trifecta)を列挙し、
    EV フィルタを通過した候補を返す。
    """
    from itertools import combinations, permutations

    from vanguard.analysis.bet_type_calibrator import (
        predict_trifecta_odds,
        predict_trifecta_probability,
        predict_trio_odds,
        predict_trio_probability,
    )

    topk = max(params.trio_topk, params.trifecta_topk)
    base = race_df.sort_values("pred_proba", ascending=False).head(topk).copy()
    if len(base) < 3:
        return pd.DataFrame()

    records = base.to_dict("records")
    rows: list[dict[str, object]] = []

    use_pl = params.joint_distribution_mode == "plackett_luce"
    pl_weights: dict[int, float] = {}
    pl_seed = 0
    mc_samples = params.plackett_luce_mc_samples
    if use_pl:
        from vanguard.analysis.plackett_luce import PlackettLuceMcCache

        pl_seed = hash(str(race_df["race_id"].iloc[0])) & 0xFFFFFFFF
        for rec in race_df.to_dict("records"):
            horse_no = int(rec["horse_number"])
            pl_weights[horse_no] = max(float(rec["pred_proba"]), 1e-18)
        pl_cache = PlackettLuceMcCache(pl_weights, n_samples=mc_samples, seed=pl_seed)
    else:
        pl_cache = None

    for r_i, r_j, r_k in combinations(records, 3):
        p_raw = float(r_i["pred_proba"]) * float(r_j["pred_proba"]) * float(r_k["pred_proba"])
        h1, h2, h3 = int(r_i["horse_number"]), int(r_j["horse_number"]), int(r_k["horse_number"])
        trio_key = tuple(sorted([h1, h2, h3]))

        if use_pl and pl_cache is not None:
            trio_prob = min(pl_cache.trio_probability((h1, h2, h3)), 0.999)
        else:
            trio_prob = float(
                predict_trio_probability(
                    calibrators,
                    p_raw,
                    fallback_multiplier=params.trio_prob_multiplier,
                    fallback_cap=0.999,
                )[0]
            )
        trio_base_odds = min(float(r_i["odds"]), float(r_j["odds"]), float(r_k["odds"]))
        trio_odds_raw = max(
            params.min_odds_trio,
            float(
                predict_trio_odds(
                    calibrators,
                    trio_base_odds,
                    fallback_multiplier=params.trio_odds_multiplier,
                )[0]
            ),
        )
        slippage_trio = params.odds_slippage_rate_trio
        trio_odds_adj = trio_odds_raw * (1.0 - slippage_trio)
        trio_ev_adj = trio_prob * trio_odds_adj - 1.0
        pos_i = _safe_pos(r_i["post_final_position"])
        pos_j = _safe_pos(r_j["post_final_position"])
        pos_k = _safe_pos(r_k["post_final_position"])
        trio_hit = int(pos_i <= 3 and pos_j <= 3 and pos_k <= 3)

        if (
            trio_odds_raw <= params.max_odds_trio
            and trio_ev_adj >= params.ev_threshold_trio
            and (not params.use_robust_ev or trio_prob * 0.85 * trio_odds_adj >= 1.0 + params.tau_trio)
        ):
            rows.append(
                {
                    "race_id": r_i["race_id"],
                    "race_date": r_i["race_date"],
                    "bet_type": "trio",
                    "ticket_key": trio_key,
                    "horse_number": h1,
                    "horse_number_2": h2,
                    "horse_number_3": h3,
                    "p_hit": trio_prob,
                    "odds_raw": trio_odds_raw,
                    "odds_adj": trio_odds_adj,
                    "ev_threshold": params.ev_threshold_trio,
                    "ev_adj": trio_ev_adj,
                    "is_hit": trio_hit,
                    "popularity": max(float(r_i["popularity"]), float(r_j["popularity"]), float(r_k["popularity"])),
                }
            )

    for r_i, r_j, r_k in permutations(records, 3):
        h1, h2, h3 = int(r_i["horse_number"]), int(r_j["horse_number"]), int(r_k["horse_number"])
        trifecta_key = (h1, h2, h3)
        p_raw = float(r_i["pred_proba"]) * float(r_j["pred_proba"]) * float(r_k["pred_proba"])

        if use_pl and pl_cache is not None:
            trifecta_prob = min(pl_cache.trifecta_probability((h1, h2, h3)), 0.999)
        else:
            trifecta_prob = float(
                predict_trifecta_probability(
                    calibrators,
                    p_raw,
                    fallback_multiplier=params.trifecta_prob_multiplier,
                    fallback_cap=0.999,
                )[0]
            )
        trifecta_base_odds = max(float(r_i["odds"]), float(r_j["odds"]), float(r_k["odds"]))
        trifecta_odds_raw = max(
            params.min_odds_trifecta,
            float(
                predict_trifecta_odds(
                    calibrators,
                    trifecta_base_odds,
                    fallback_multiplier=params.trifecta_odds_multiplier,
                )[0]
            ),
        )
        slippage_trifecta = params.odds_slippage_rate_trifecta
        trifecta_odds_adj = trifecta_odds_raw * (1.0 - slippage_trifecta)
        trifecta_ev_adj = trifecta_prob * trifecta_odds_adj - 1.0
        pos_i = _safe_pos(r_i["post_final_position"])
        pos_j = _safe_pos(r_j["post_final_position"])
        pos_k = _safe_pos(r_k["post_final_position"])
        trifecta_hit = int(pos_i == 1 and pos_j == 2 and pos_k == 3)

        if (
            trifecta_odds_raw <= params.max_odds_trifecta
            and trifecta_ev_adj >= params.ev_threshold_trifecta
            and (not params.use_robust_ev or trifecta_prob * 0.85 * trifecta_odds_adj >= 1.0 + params.tau_trifecta)
        ):
            rows.append(
                {
                    "race_id": r_i["race_id"],
                    "race_date": r_i["race_date"],
                    "bet_type": "trifecta",
                    "ticket_key": trifecta_key,
                    "horse_number": h1,
                    "horse_number_2": h2,
                    "horse_number_3": h3,
                    "p_hit": trifecta_prob,
                    "odds_raw": trifecta_odds_raw,
                    "odds_adj": trifecta_odds_adj,
                    "ev_threshold": params.ev_threshold_trifecta,
                    "ev_adj": trifecta_ev_adj,
                    "is_hit": trifecta_hit,
                    "popularity": max(float(r_i["popularity"]), float(r_j["popularity"]), float(r_k["popularity"])),
                }
            )

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def _race_confidence_gap(race_df: pd.DataFrame) -> float | None:
    """1位-2位 pred_proba 差。出走が足りなければ None."""
    if "pred_proba" not in race_df.columns:
        return None
    top = race_df.sort_values("pred_proba", ascending=False).head(2)
    if len(top) < 2:
        return None
    return float(top.iloc[0]["pred_proba"] - top.iloc[1]["pred_proba"])


def _confidence_gap_scope_set(params: PortfolioParams) -> set[str] | None:
    """差ゲートの券種スコープ。None はレース全体ブロック(現行)."""
    raw = params.no_bet.confidence_gap_applies_to_bet_types
    if raw is None:
        return None
    scoped = {str(x).strip() for x in raw if str(x).strip()}
    return scoped


def apply_confidence_gap_bet_type_scope_to_candidates(
    race_df: pd.DataFrame,
    race_candidates: pd.DataFrame,
    params: PortfolioParams,
) -> pd.DataFrame:
    """差不足時、スコープ指定券種だけ候補から落とす(閾値数値は不変)."""
    scope = _confidence_gap_scope_set(params)
    if scope is None or race_candidates.empty or "bet_type" not in race_candidates.columns:
        return race_candidates
    gap = _race_confidence_gap(race_df)
    if gap is None or gap >= float(params.no_bet.min_confidence_gap):
        return race_candidates
    out = race_candidates[~race_candidates["bet_type"].astype(str).isin(scope)].copy()
    return out


def _race_no_bet_reasons(race_df: pd.DataFrame, race_candidates: pd.DataFrame, params: PortfolioParams) -> list[str]:
    reasons: list[str] = []
    max_ev = float(race_candidates["ev_adj"].max()) if not race_candidates.empty else -999.0
    if max_ev < params.no_bet.min_race_ev:
        reasons.append("min_race_ev")
    gap = _race_confidence_gap(race_df)
    if gap is None:
        reasons.append("insufficient_runners")
    else:
        scope = _confidence_gap_scope_set(params)
        # スコープ指定時はレース全体ブロックにしない(候補フィルタ側で扱う)
        if scope is None and gap < float(params.no_bet.min_confidence_gap):
            reasons.append("min_confidence_gap")

    def _col_max(col_name: str) -> float:
        if col_name not in race_df.columns:
            return 0.0
        return float(pd.to_numeric(race_df[col_name], errors="coerce").fillna(0.0).max())

    # 以下3軸は列がある場合のみ評価する
    odds_drop_max = _col_max("odds_drop_rate")
    if "odds_drop_rate" in race_df.columns and odds_drop_max > params.no_bet.skip_if_odds_drop_gt:
        reasons.append("skip_if_odds_drop_gt")
    vol_max = _col_max("odds_volatility")
    if "odds_volatility" in race_df.columns and vol_max > params.no_bet.skip_if_volatility_gt:
        reasons.append("skip_if_volatility_gt")
    missing_rate_max = _col_max("feature_missing_rate")
    if "feature_missing_rate" in race_df.columns and missing_rate_max > params.no_bet.skip_if_feature_missing_rate_gt:
        reasons.append("skip_if_feature_missing_rate_gt")
    return reasons


def _extract_race_grade_cd(race_df: pd.DataFrame) -> str:
    """単一レース DataFrame から grade_cd を抽出する."""
    if "grade_cd" not in race_df.columns:
        return ""
    grade_series = race_df["grade_cd"].dropna().astype(str).str.strip()
    if grade_series.empty:
        return ""
    return grade_series.iloc[0].upper()


def _is_grade_special_target(grade_cd: str, params: PortfolioParams) -> bool:
    if not params.grade_special.enabled:
        return False
    if not grade_cd:
        return False
    targets = {x.strip().upper() for x in params.grade_special.target_grade_cds if x.strip()}
    return grade_cd in targets


def _apply_grade_special_no_bet_relaxation(reasons: list[str], params: PortfolioParams) -> list[str]:
    relaxable = {x.strip() for x in params.grade_special.relaxable_no_bet_reasons if x.strip()}
    return [reason for reason in reasons if reason not in relaxable]


def _scale_bet_amounts_to_cap(df: pd.DataFrame, *, cap: int) -> pd.DataFrame:
    """bet_amount 合計が cap を超える場合に比例縮小する."""
    if df.empty:
        return df
    if cap <= 0:
        return df.iloc[0:0].copy()
    total = int(df["bet_amount"].sum())
    if total <= cap:
        return df
    scale = cap / max(total, 1)
    out = df.copy()
    out["bet_amount"] = np.floor(out["bet_amount"] * scale).astype(int).clip(lower=0)
    out["bet_amount"] = (out["bet_amount"] // _BET_UNIT_JPY * _BET_UNIT_JPY).astype(int)
    return out[out["bet_amount"] > 0].copy()


def _scale_bet_amounts_to_exact_cap(
    df: pd.DataFrame,
    *,
    cap: int,
    max_per_ticket: int | None = None,
) -> pd.DataFrame:
    """bet_amount 合計を cap に一致させる (100 円単位・比例スケール後に余剰を配分)."""
    if df.empty:
        return df
    if cap <= 0:
        return df.iloc[0:0].copy()

    out = df.copy()
    total = int(out["bet_amount"].sum())
    if total == 0:
        return out.iloc[0:0].copy()
    if total == cap:
        return out

    scale = cap / total
    scaled = np.floor(out["bet_amount"].astype(float) * scale / _BET_UNIT_JPY) * _BET_UNIT_JPY
    out["bet_amount"] = scaled.astype(int).clip(lower=0)
    out = out[out["bet_amount"] > 0].copy()
    if out.empty:
        return out

    ticket_cap = max_per_ticket if max_per_ticket and max_per_ticket > 0 else None
    remainder = cap - int(out["bet_amount"].sum())
    while remainder >= _BET_UNIT_JPY:
        eligible_idx = out.index[out["bet_amount"] < ticket_cap] if ticket_cap else out.index
        if len(eligible_idx) == 0:
            break
        idx = out.loc[eligible_idx, "bet_amount"].idxmax()
        out.loc[idx, "bet_amount"] = int(out.loc[idx, "bet_amount"]) + _BET_UNIT_JPY
        remainder -= _BET_UNIT_JPY

    current = int(out["bet_amount"].sum())
    if current > cap:
        return _scale_bet_amounts_to_cap(out, cap=cap)
    return out[out["bet_amount"] > 0].copy()


def _apply_grade_special_bet_sizing(selected: pd.DataFrame, *, params: PortfolioParams) -> pd.DataFrame:
    """重賞特例の賭け額調整を適用する."""
    if selected.empty:
        return selected

    out = selected.copy()
    out["bet_amount_before_grade_special"] = out["bet_amount"].astype(int)
    multiplier = max(float(params.grade_special.bet_amount_multiplier), 0.0)
    if multiplier != 1.0:
        out["bet_amount"] = np.floor(out["bet_amount"] * multiplier).astype(int).clip(lower=0)
        out["bet_amount"] = (out["bet_amount"] // _BET_UNIT_JPY * _BET_UNIT_JPY).astype(int)
        out = out[out["bet_amount"] > 0].copy()
        if out.empty:
            return out

    max_ticket = int(params.grade_special.max_bet_per_ticket_grade)
    if max_ticket > 0:
        out["bet_amount"] = out["bet_amount"].clip(upper=max_ticket).astype(int)
        out["bet_amount"] = (out["bet_amount"] // _BET_UNIT_JPY * _BET_UNIT_JPY).astype(int)
        out = out[out["bet_amount"] > 0].copy()
        if out.empty:
            return out

    max_race = int(params.grade_special.max_bet_per_race_grade)
    if max_race > 0:
        out = _scale_bet_amounts_to_cap(out, cap=max_race)
    return out


def _resolve_grade_day_budget_cap(params: PortfolioParams) -> int:
    """重賞枠の日次上限を算出する."""
    caps: list[int] = []
    raw_cap = int(params.grade_special.max_bet_per_day_grade)
    if raw_cap > 0:
        caps.append(raw_cap)
    ratio = float(params.grade_special.grade_budget_ratio_per_day)
    if ratio > 0:
        caps.append(max(0, int(np.floor(params.max_bet_per_day * ratio))))
    if not caps:
        return 0
    return min(caps)


def _format_no_bet_reason(
    *,
    reason_codes: list[str],
    bet_types: list[BetType] | None = None,
) -> str:
    normalized_reasons = sorted(set(reason_codes or ["no_candidate"]))
    target_types: list[BetType] = bet_types if bet_types else list(ALL_BET_TYPES)
    tokens: list[str] = []
    for bet_type in target_types:
        for reason in normalized_reasons:
            tokens.append(f"{bet_type}:{reason}")
    return "|".join(tokens)


def _zone_min_ev_for_label(zone: str, params: PortfolioParams) -> float:
    if zone == "A":
        return params.zone_min_ev_a
    if zone == "B":
        return params.zone_min_ev_b
    return params.zone_min_ev_c


def attach_zone_columns_to_candidates(candidates: pd.DataFrame, *, n_horses: int) -> pd.DataFrame:
    """候補 dataframe に rank_ratio / zone 列を付与する (Plan §5.2)."""
    if candidates.empty or "popularity" not in candidates.columns:
        return candidates
    out = candidates.copy()
    rank_ratios: list[float] = []
    zones: list[ZoneLabel] = []
    for popularity in out["popularity"]:
        ratio, zone = resolve_rank_ratio(popularity, n_horses)
        rank_ratios.append(ratio)
        zones.append(zone)
    out["rank_ratio"] = rank_ratios
    out["zone"] = zones
    return out


def _apply_zone_ev_filter(candidates: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    """zone_filter_enabled=True のとき Zone 別 EV ハードルで候補を絞る."""
    if not params.zone_filter_enabled or candidates.empty:
        return candidates
    if "zone" not in candidates.columns or "ev_adj" not in candidates.columns:
        return candidates
    min_ev = candidates["zone"].map(lambda z: _zone_min_ev_for_label(str(z), params) - 1.0)
    return candidates[candidates["ev_adj"] >= min_ev].copy()


def attach_signed_kl_columns_to_candidates(
    candidates: pd.DataFrame,
    *,
    race_win_odds: list[float],
    params: PortfolioParams,
) -> pd.DataFrame:
    """候補に implied_prob_normalized / signed_kl / kl_zone_multiplier を付与する (Plan §5.3)."""
    if candidates.empty:
        return candidates
    out = candidates.copy()
    implied_list: list[float] = []
    skl_list: list[float] = []
    mult_list: list[float] = []
    for _, row in out.iterrows():
        odds_raw = float(row.get("odds_raw", 0.0) or 0.0)
        p_hit = float(row.get("p_hit", 0.0) or 0.0)
        zone_label = str(row.get("zone", "C"))
        if odds_raw <= 0 or zone_label not in ("A", "B", "C"):
            implied_list.append(float("nan"))
            skl_list.append(0.0)
            mult_list.append(1.0)
            continue
        others = [o for o in race_win_odds if o > 0 and o != odds_raw]
        p_impl = implied_probability(odds_raw, others if others else None)
        skl_val = signed_kl(p_hit, p_impl)
        mult = kl_zone_multiplier(
            cast(ZoneLabel, zone_label),
            skl_val,
            theta_high=params.kl_theta_high,
            gamma=params.kl_gamma,
        )
        implied_list.append(p_impl)
        skl_list.append(skl_val)
        mult_list.append(mult)
    out["implied_prob_normalized"] = implied_list
    out["signed_kl"] = skl_list
    out["kl_zone_multiplier"] = mult_list
    return out


def _apply_kl_zone_ev_scale(candidates: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    """kl_filter_enabled=True のとき ev_adj に kl_zone_multiplier を乗じる."""
    if not params.kl_filter_enabled or candidates.empty:
        return candidates
    if "ev_adj" not in candidates.columns or "kl_zone_multiplier" not in candidates.columns:
        return candidates
    out = candidates.copy()
    out["ev_adj"] = out["ev_adj"] * out["kl_zone_multiplier"]
    return out[out["kl_zone_multiplier"] > 0.0].copy()


def compute_zone_share(tickets: pd.DataFrame) -> dict[str, float]:
    """選択済み ticket の zone 別 bet_amount シェアを返す."""
    if tickets.empty or "zone" not in tickets.columns or "bet_amount" not in tickets.columns:
        return {"A": 0.0, "B": 0.0, "C": 0.0}
    total = float(tickets["bet_amount"].sum())
    if total <= 0:
        return {"A": 0.0, "B": 0.0, "C": 0.0}
    grouped = tickets.groupby("zone", sort=False)["bet_amount"].sum()
    return {label: float(grouped.get(label, 0.0)) / total for label in ("A", "B", "C")}


def _compute_kelly_bet_amount(p_hit: float, odds_adj: float, *, params: PortfolioParams) -> int:
    """分数 Kelly でベット額を算出する (100円単位丸め)."""
    b = odds_adj - 1.0
    if b <= 0:
        return 0
    f_star = (p_hit * b - (1.0 - p_hit)) / b
    f_exec = max(0.0, f_star) * params.kelly_fraction
    raw = params.kelly_bankroll * f_exec
    amount = int(raw // 100) * 100
    return min(max(amount, 0), params.kelly_max_bet_per_ticket)


def _select_tickets(race_candidates: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    if race_candidates.empty:
        return race_candidates
    if params.staking_mode == "halt":
        return race_candidates.iloc[0:0].copy()
    weights = normalize_portfolio_weights(params)
    selected_chunks: list[pd.DataFrame] = []
    for bet_type, type_df in race_candidates.groupby("bet_type", sort=False):
        w = weights.get(cast(BetType, str(bet_type)), 0.0)
        type_cap = int(params.max_bet_per_race * w)
        if type_cap <= 0:
            continue
        type_df = type_df.sort_values("ev_adj", ascending=False).head(params.max_tickets_per_race_per_type).copy()

        if params.staking_mode == "fractional_kelly":
            type_df["bet_amount"] = type_df.apply(
                lambda row: _compute_kelly_bet_amount(float(row["p_hit"]), float(row["odds_adj"]), params=params),
                axis=1,
            )
        else:
            base_amount = min(params.fixed_bet_amount, type_cap)
            type_df["bet_amount"] = base_amount
            if "odds_adj" in type_df.columns:
                high_mask = type_df["odds_adj"] >= params.high_odds_threshold
                type_df.loc[high_mask, "bet_amount"] = (
                    type_df.loc[high_mask, "bet_amount"] * params.high_odds_decay
                ).astype(int)
                type_df["bet_amount"] = type_df["bet_amount"].clip(lower=0).astype(int)

                if (
                    params.enable_domain_decay_odds5to10_pop4to6
                    and 0.0 < params.domain_decay_odds5to10_pop4to6 < 1.0
                    and "odds" in type_df.columns
                    and "popularity" in type_df.columns
                ):
                    dom_mask = type_df["odds"].between(5.0, 10.0, inclusive="left") & type_df["popularity"].between(
                        4.0, 6.0, inclusive="both"
                    )
                    type_df.loc[dom_mask, "bet_amount"] = (
                        type_df.loc[dom_mask, "bet_amount"] * params.domain_decay_odds5to10_pop4to6
                    ).astype(int)
                    type_df["bet_amount"] = type_df["bet_amount"].clip(lower=0).astype(int)
        if params.guardrail_multiplier < 1.0:
            scaled = (type_df["bet_amount"].astype(float) * params.guardrail_multiplier).astype(int).clip(lower=0)
            type_df["bet_amount"] = (scaled // _BET_UNIT_JPY * _BET_UNIT_JPY).astype(int)
        type_df = type_df[type_df["bet_amount"] > 0]
        if type_df.empty:
            continue
        total = int(type_df["bet_amount"].sum())
        if total > type_cap:
            scale = type_cap / max(total, 1)
            type_df["bet_amount"] = np.floor(type_df["bet_amount"] * scale).astype(int).clip(lower=0)
            type_df["bet_amount"] = (type_df["bet_amount"] // _BET_UNIT_JPY * _BET_UNIT_JPY).astype(int)
            type_df = type_df[type_df["bet_amount"] > 0]
        selected_chunks.append(type_df)

    if not selected_chunks:
        return race_candidates.iloc[0:0].copy()
    selected = pd.concat(selected_chunks, ignore_index=True)
    return apply_bet_type_spec_race_stake_profile(
        selected,
        kelly_max_bet_per_ticket=params.kelly_max_bet_per_ticket,
        max_bet_per_race=params.max_bet_per_race,
    )


def _settle_tickets(tickets: pd.DataFrame) -> pd.DataFrame:
    if tickets.empty:
        return tickets
    out = tickets.copy()
    slip = L2_SETTLEMENT_EXTRA_SLIPPAGE_STRESS_RATE
    hit = out["is_hit"] == 1
    out["payout"] = np.where(hit, out["odds_adj"] * out["bet_amount"], 0.0)
    out["profit"] = out["payout"] - out["bet_amount"]
    out["payout_slip_3pct"] = np.where(hit, out["odds_adj"] * (1.0 - slip) * out["bet_amount"], 0.0)
    out["profit_slip_3pct"] = out["payout_slip_3pct"] - out["bet_amount"]
    return out


@dataclass(frozen=True)
class _SimWindowRaceStepResult:
    """simulate_window の 1 レース分の結果(状態更新は呼び出し側で適用する)."""

    decision_row: dict[str, object]
    tickets: pd.DataFrame | None
    day_used_entry: tuple[pd.Timestamp, int] | None
    grade_day_entry: tuple[pd.Timestamp, int] | None


def _simulate_window_one_race(
    *,
    window: str,
    race_id: object,
    race_df: pd.DataFrame,
    params: PortfolioParams,
    qb_nested: dict[str, dict[tuple[int, int], float]],
    calibrators: BetTypeCalibrators | None,
    decision_scores: pd.DataFrame | None,
    decision_score_threshold: float,
    day_used: dict[pd.Timestamp, int],
    grade_day_used: dict[pd.Timestamp, int],
) -> _SimWindowRaceStepResult:
    """1 レースの候補構築・NO_BET 判定・MILP・日次予算までを実行する."""
    race_date = as_normalized_timestamp(race_df["race_date"].iloc[0])
    grade_cd = _extract_race_grade_cd(race_df)
    is_grade_special_target = _is_grade_special_target(grade_cd, params)
    qb_map = qb_nested.get(str(race_id), {})
    qb_for_race: dict[tuple[int, int], float] | None = qb_map if qb_map else None
    candidates = [
        _build_single_candidates(race_df, params, bet_type="win", calibrators=calibrators),
        _build_single_candidates(race_df, params, bet_type="show", calibrators=calibrators),
        _build_wide_candidates(race_df, params, calibrators=calibrators),
        _build_frame_quinella_candidates(race_df, params, calibrators=calibrators, qb_odds_by_pair=qb_for_race),
        _build_quinella_exacta_candidates(race_df, params, calibrators=calibrators),
        _build_trio_trifecta_candidates(race_df, params, calibrators=calibrators),
    ]
    race_candidates = (
        pd.concat([c for c in candidates if not c.empty], ignore_index=True)
        if any(not c.empty for c in candidates)
        else pd.DataFrame()
    )
    n_horses = len(race_df)
    race_candidates = attach_zone_columns_to_candidates(race_candidates, n_horses=n_horses)
    race_candidates = _apply_zone_ev_filter(race_candidates, params)
    win_odds = pd.to_numeric(race_df["odds"], errors="coerce").dropna().tolist() if "odds" in race_df.columns else []
    race_candidates = attach_signed_kl_columns_to_candidates(
        race_candidates,
        race_win_odds=[float(x) for x in win_odds if float(x) > 0],
        params=params,
    )
    race_candidates = _apply_kl_zone_ev_scale(race_candidates, params)

    race_type_label = classify_race_type_from_df(race_df)
    if not race_candidates.empty:
        race_candidates = race_candidates.copy()
        race_candidates["race_type"] = race_type_label

    n_candidates_before_gap_scope = len(race_candidates)
    race_candidates = apply_confidence_gap_bet_type_scope_to_candidates(race_df, race_candidates, params)
    gap_scope_emptied = n_candidates_before_gap_scope > 0 and race_candidates.empty

    reasons = _race_no_bet_reasons(race_df, race_candidates, params)
    if gap_scope_emptied and "min_confidence_gap" not in reasons:
        reasons.append("min_confidence_gap")
    from vanguard.analysis.maiden_race import append_race_exclusion_reasons

    append_race_exclusion_reasons(
        reasons,
        params=params,
        race_id=str(race_id),
        race_type_label=race_type_label,
        race_df=race_df,
    )
    if decision_scores is not None and decision_score_threshold > 0.0:
        race_scores = decision_scores.loc[decision_scores["race_id"].astype(str) == str(race_id), "decision_score"]
        if race_scores.empty or float(race_scores.max()) < decision_score_threshold:
            reasons.append("decision_score_below_threshold")
    grade_special_no_bet_relaxed = False
    if is_grade_special_target:
        relaxed_reasons = _apply_grade_special_no_bet_relaxation(reasons, params)
        grade_special_no_bet_relaxed = len(relaxed_reasons) < len(reasons)
        reasons = relaxed_reasons
    candidate_types = (
        sorted(set(str(x) for x in race_candidates["bet_type"].dropna().tolist()))
        if not race_candidates.empty and "bet_type" in race_candidates.columns
        else []
    )
    bet_types_for_reason: list[BetType] = list(ALL_BET_TYPES)
    if candidate_types:
        selected_types: list[BetType] = []
        for bet_type in ALL_BET_TYPES:
            if bet_type in candidate_types:
                selected_types.append(bet_type)
        if selected_types:
            bet_types_for_reason = selected_types
    if reasons or race_candidates.empty:
        return _SimWindowRaceStepResult(
            decision_row={
                "window": window,
                "race_id": race_id,
                "race_date": race_date.date().isoformat(),
                "decision": "NO_BET",
                "no_bet_reason": _format_no_bet_reason(
                    reason_codes=reasons,
                    bet_types=bet_types_for_reason,
                ),
                "grade_cd": grade_cd,
                "grade_special_target": is_grade_special_target,
                "grade_special_applied": False,
                "grade_special_reason": (
                    "no_bet_relaxed_but_other_reasons_remaining" if grade_special_no_bet_relaxed else ""
                ),
            },
            tickets=None,
            day_used_entry=None,
            grade_day_entry=None,
        )

    from vanguard.analysis.milp_selector import select_tickets_milp

    selected = select_tickets_milp(race_candidates, params)
    grade_special_applied = False
    grade_special_reason = ""
    if is_grade_special_target and not selected.empty:
        special_selected = _apply_grade_special_bet_sizing(selected, params=params)
        if special_selected.empty:
            selected = special_selected
        else:
            selected = special_selected
            grade_special_applied = True
            grade_special_reason = "grade_special_bet_sizing"
    if selected.empty:
        return _SimWindowRaceStepResult(
            decision_row={
                "window": window,
                "race_id": race_id,
                "race_date": race_date.date().isoformat(),
                "decision": "NO_BET",
                "no_bet_reason": _format_no_bet_reason(
                    reason_codes=["allocation_zero"],
                    bet_types=bet_types_for_reason,
                ),
                "grade_cd": grade_cd,
                "grade_special_target": is_grade_special_target,
                "grade_special_applied": grade_special_applied,
                "grade_special_reason": grade_special_reason,
            },
            tickets=None,
            day_used_entry=None,
            grade_day_entry=None,
        )

    if is_grade_special_target:
        grade_cap = _resolve_grade_day_budget_cap(params)
        if grade_cap > 0:
            grade_total = int(grade_day_used.get(race_date, 0))
            remaining_grade_budget = grade_cap - grade_total
            if remaining_grade_budget <= 0:
                return _SimWindowRaceStepResult(
                    decision_row={
                        "window": window,
                        "race_id": race_id,
                        "race_date": race_date.date().isoformat(),
                        "decision": "NO_BET",
                        "no_bet_reason": _format_no_bet_reason(
                            reason_codes=["grade_special_max_bet_per_day"],
                            bet_types=bet_types_for_reason,
                        ),
                        "grade_cd": grade_cd,
                        "grade_special_target": True,
                        "grade_special_applied": grade_special_applied,
                        "grade_special_reason": "grade_special_day_budget_exhausted",
                    },
                    tickets=None,
                    day_used_entry=None,
                    grade_day_entry=None,
                )
            selected = _scale_bet_amounts_to_cap(selected, cap=remaining_grade_budget)
            if selected.empty:
                return _SimWindowRaceStepResult(
                    decision_row={
                        "window": window,
                        "race_id": race_id,
                        "race_date": race_date.date().isoformat(),
                        "decision": "NO_BET",
                        "no_bet_reason": _format_no_bet_reason(
                            reason_codes=["grade_special_max_bet_per_day"],
                            bet_types=bet_types_for_reason,
                        ),
                        "grade_cd": grade_cd,
                        "grade_special_target": True,
                        "grade_special_applied": grade_special_applied,
                        "grade_special_reason": "grade_special_day_budget_scaled_to_zero",
                    },
                    tickets=None,
                    day_used_entry=None,
                    grade_day_entry=None,
                )

    day_total = int(day_used.get(race_date, 0))
    race_total = int(selected["bet_amount"].sum())
    if day_total + race_total > params.max_bet_per_day:
        return _SimWindowRaceStepResult(
            decision_row={
                "window": window,
                "race_id": race_id,
                "race_date": race_date.date().isoformat(),
                "decision": "NO_BET",
                "no_bet_reason": _format_no_bet_reason(
                    reason_codes=["max_bet_per_day"],
                    bet_types=bet_types_for_reason,
                ),
                "grade_cd": grade_cd,
                "grade_special_target": is_grade_special_target,
                "grade_special_applied": grade_special_applied,
                "grade_special_reason": grade_special_reason,
            },
            tickets=None,
            day_used_entry=None,
            grade_day_entry=None,
        )

    new_day_total = day_total + race_total
    grade_day_entry: tuple[pd.Timestamp, int] | None = None
    if is_grade_special_target:
        grade_day_entry = (race_date, int(grade_day_used.get(race_date, 0)) + race_total)
    selected["grade_cd"] = grade_cd
    selected["grade_special_applied"] = grade_special_applied
    return _SimWindowRaceStepResult(
        decision_row={
            "window": window,
            "race_id": race_id,
            "race_date": race_date.date().isoformat(),
            "decision": "BET",
            "no_bet_reason": "",
            "grade_cd": grade_cd,
            "grade_special_target": is_grade_special_target,
            "grade_special_applied": grade_special_applied,
            "grade_special_reason": grade_special_reason,
        },
        tickets=selected,
        day_used_entry=(race_date, new_day_total),
        grade_day_entry=grade_day_entry,
    )


def simulate_window(
    window: str,
    predictions: pd.DataFrame,
    params: PortfolioParams,
    *,
    calibrators: BetTypeCalibrators | None = None,
    quinella_bracket_odds: pd.DataFrame | None = None,
    decision_scores: pd.DataFrame | None = None,
    decision_score_threshold: float = 0.0,
) -> WindowSimulationResult:
    df = _prepare_predictions(predictions)
    if params.skip_maiden_races_enabled:
        from vanguard.analysis.maiden_race import prefetch_maiden_flags_for_race_ids

        prefetch_maiden_flags_for_race_ids([str(race_id) for race_id in df["race_id"].unique()])
    qb_nested = _nested_quinella_bracket_odds(quinella_bracket_odds)
    day_used: dict[pd.Timestamp, int] = {}
    all_tickets: list[pd.DataFrame] = []
    grade_day_used: dict[pd.Timestamp, int] = {}
    decision_rows: list[dict[str, object]] = []
    n_races = 0

    for race_id, race_df in df.groupby("race_id", sort=False):
        n_races += 1
        step = _simulate_window_one_race(
            window=window,
            race_id=race_id,
            race_df=race_df,
            params=params,
            qb_nested=qb_nested,
            calibrators=calibrators,
            decision_scores=decision_scores,
            decision_score_threshold=decision_score_threshold,
            day_used=day_used,
            grade_day_used=grade_day_used,
        )
        decision_rows.append(step.decision_row)
        if step.tickets is not None:
            all_tickets.append(step.tickets)
        if step.day_used_entry is not None:
            rd, val = step.day_used_entry
            day_used[rd] = val
        if step.grade_day_entry is not None:
            rd, val = step.grade_day_entry
            grade_day_used[rd] = val

    race_decision = pd.DataFrame(decision_rows)
    tickets = pd.concat(all_tickets, ignore_index=True) if all_tickets else pd.DataFrame()
    tickets = _settle_tickets(tickets)
    if not tickets.empty:
        tickets["window"] = window

    daily_summary = (
        tickets.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=("payout", "sum"),
            profit_sum=("profit", "sum"),
        )
        .sort_values("race_date")
        if not tickets.empty
        else pd.DataFrame(columns=["race_date", "n_bets", "bet_amount_sum", "payout_sum", "profit_sum"])
    )

    total_bet = int(tickets["bet_amount"].sum()) if not tickets.empty else 0
    total_return = int(tickets["payout"].sum()) if not tickets.empty else 0
    total_return_slip = int(tickets["payout_slip_3pct"].sum()) if not tickets.empty else 0
    total_profit = total_return - total_bet
    roi_slip = total_return_slip / total_bet if total_bet > 0 else 0.0
    max_dd = (
        compute_drawdown(daily_summary["profit_sum"], initial_capital=100_000.0) if not daily_summary.empty else 0.0
    )
    sharpe = (
        compute_sharpe_ratio(daily_summary["profit_sum"], initial_capital=100_000.0) if not daily_summary.empty else 0.0
    )
    skipped = int((race_decision["decision"] == "NO_BET").sum()) if not race_decision.empty else 0
    skip_rate = skipped / n_races if n_races > 0 else 0.0
    turnover = total_bet / 100_000.0

    metrics = SimulationMetrics(
        roi_slippage_3pct=float(roi_slip),
        max_drawdown=float(max_dd),
        sharpe_ratio=float(sharpe),
        n_bets=len(tickets),
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        skip_rate=float(skip_rate),
        skipped_race_count=skipped,
        n_races=n_races,
        turnover=float(turnover),
    )
    return WindowSimulationResult(
        window=window,
        metrics=metrics,
        race_decision=race_decision,
        tickets=tickets,
        daily_summary=daily_summary,
    )


def simulate_windows(
    window_to_path: dict[str, Path],
    params: PortfolioParams,
    *,
    calibrators: BetTypeCalibrators | None = None,
    quinella_bracket_odds: pd.DataFrame | None = None,
    decision_scores: pd.DataFrame | None = None,
    decision_score_threshold: float = 0.0,
) -> list[WindowSimulationResult]:
    results: list[WindowSimulationResult] = []
    for window, path in window_to_path.items():
        pred_df = pd.read_csv(path)
        results.append(
            simulate_window(
                window,
                pred_df,
                params,
                calibrators=calibrators,
                quinella_bracket_odds=quinella_bracket_odds,
                decision_scores=decision_scores,
                decision_score_threshold=decision_score_threshold,
            )
        )
    return results


def save_results(results: list[WindowSimulationResult], params: PortfolioParams, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    all_metrics = []
    all_decisions = []
    all_tickets = []
    for r in results:
        all_metrics.append({"window": r.window, **asdict(r.metrics)})
        if not r.race_decision.empty:
            all_decisions.append(r.race_decision)
        if not r.tickets.empty:
            all_tickets.append(r.tickets)
        if not r.daily_summary.empty:
            r.daily_summary.to_csv(output_dir / f"daily_summary_{r.window}.csv", index=False)

    pd.DataFrame(all_metrics).to_csv(output_dir / "portfolio_metrics.csv", index=False)
    if all_decisions:
        pd.concat(all_decisions, ignore_index=True).to_csv(output_dir / "race_decision.csv", index=False)
    if all_tickets:
        pd.concat(all_tickets, ignore_index=True).to_csv(output_dir / "portfolio_bets.csv", index=False)

    reason_summary = (
        pd.concat(all_decisions, ignore_index=True)["no_bet_reason"]
        .replace("", np.nan)
        .dropna()
        .value_counts()
        .to_dict()
        if all_decisions
        else {}
    )
    meta = {
        "params": {k: (sorted(v) if isinstance(v, set) else v) for k, v in params.model_dump().items()},
        "skip_rate": float(np.mean([m["skip_rate"] for m in all_metrics])) if all_metrics else 0.0,
        "skip_by_reason": reason_summary,
        "skipped_race_count": int(sum(m["skipped_race_count"] for m in all_metrics)),
    }
    (output_dir / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def compute_metrics_by_bet_type(tickets: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    """券種別メトリクスを計算する."""
    if tickets.empty or "bet_type" not in tickets.columns:
        return {}
    result: dict[str, dict[str, float | int]] = {}
    for bet_type, group in tickets.groupby("bet_type"):
        n_bets = len(group)
        n_hits = int(group["is_hit"].sum()) if "is_hit" in group.columns else 0
        total_bet = int(group["bet_amount"].sum())
        total_return = int(group["payout"].sum())
        total_profit = total_return - total_bet
        entry: dict[str, float | int] = {
            "n_bets": n_bets,
            "n_hits": n_hits,
            "hit_rate": float(n_hits / n_bets) if n_bets > 0 else 0.0,
            "total_bet": total_bet,
            "total_return": total_return,
            "total_profit": total_profit,
            "roi": float(total_return / total_bet) if total_bet > 0 else 0.0,
        }
        if "payout_slip_3pct" in group.columns:
            trs = int(pd.to_numeric(group["payout_slip_3pct"], errors="coerce").fillna(0.0).sum())
            entry["roi_slippage_3pct"] = float(trs / total_bet) if total_bet > 0 else 0.0
        result[str(bet_type)] = entry
    return result


def load_params_from_toml(
    path: Path,
    *,
    use_default_budget_profile: bool = True,
    budget_profile_path: Path | None = None,
    runtime_override_path: Path | None = None,
) -> PortfolioParams:
    """TOML 設定から PortfolioParams をロードする.

    ``use_default_budget_profile`` が真で予算正本
    (``configs/portfolio/budget_profile_5000_180000.toml``) が存在するとき、
    同ファイルの予算系キーが *path* より優先され、*path* に重複した行があっても
    予算正本の値に置き換えられる
    (「実験用」TOML は重み・閾値等のみを記述する方針とする) 。

    ``budget_profile_path`` を指定すると、そのファイルを予算正本として *path* と
    マージする (旧 800/21000 円枠の再現等)。指定時は ``use_default_budget_profile`` を
    無視して**常に**マージする。

    ``runtime_override_path`` を指定すると、予算正本の上に PRO 設定 UI commit 先
    (``active_overrides.toml``) をシャローマージしてから実験 TOML と結合する。

    L2c: ``[milp_min_spend_jpy_by_bet_type]`` および ``milp_min_spend_mode`` 等
    (MILP 週辺) を実験 TOML に書くとマージ後に ``PortfolioParams`` へ入る
    (予算正本側に同名キーは無い) 。

    日次・重賞枠等が本流と異なる TOML (M3 枝など) では
    ``use_default_budget_profile=False`` とし、単一ファイルとする。
    """
    import tomllib

    from vanguard.analysis.portfolio_toml import (
        budget_profile_toml_path,
        merge_experiment_with_effective_budget,
        overlay_effective_budget_on_params,
        resolve_runtime_path,
    )

    if budget_profile_path is not None:
        bpath = Path(budget_profile_path).resolve()
        if not bpath.is_file():
            msg = f"予算プロファイル TOML が無い: {bpath}"
            raise FileNotFoundError(msg)
        if not path.is_file():
            msg = f"実験 TOML が無い: {path}"
            raise FileNotFoundError(msg)
        if path.resolve() != bpath.resolve():
            with path.open("rb") as f:
                experiment = tomllib.load(f)
            data = merge_experiment_with_effective_budget(
                experiment,
                budget_path=bpath,
                override_path=runtime_override_path,
            )
        else:
            with path.open("rb") as f:
                data = tomllib.load(f)
    else:
        bpath = budget_profile_toml_path()
        has_budget = bpath.is_file()
        has_override = runtime_override_path is not None and resolve_runtime_path(runtime_override_path).is_file()
        if not path.is_file():
            msg = f"実験 TOML が無い: {path}"
            raise FileNotFoundError(msg)
        if use_default_budget_profile and path.resolve() != bpath.resolve() and (has_budget or has_override):
            with path.open("rb") as f:
                experiment = tomllib.load(f)
            data = merge_experiment_with_effective_budget(
                experiment,
                budget_path=bpath if has_budget else None,
                override_path=runtime_override_path,
            )
        else:
            with path.open("rb") as f:
                data = tomllib.load(f)
    resolved_override = resolve_runtime_path(runtime_override_path) if runtime_override_path is not None else None
    if resolved_override is not None and resolved_override.is_file():
        filtered_pre = {k: v for k, v in data.items() if k in PortfolioParams.model_fields}
        params_pre = PortfolioParams.model_validate(filtered_pre)
        return overlay_effective_budget_on_params(params_pre, override_path=resolved_override)
    filtered: dict = {k: v for k, v in data.items() if k in PortfolioParams.model_fields}
    return PortfolioParams.model_validate(filtered)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="予測固定ポートフォリオシミュレータ")
    parser.add_argument(
        "--input-2024",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
        help="2024-2025 OOF予測CSV",
    )
    parser.add_argument(
        "--input-2023",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
        help="2023-2024 OOF予測CSV",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/portfolio_opt/manual"), help="出力先")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    params = PortfolioParams()
    qb_odds_df = None
    try:
        from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_csvs

        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            (args.input_2024, args.input_2023),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したため手動シミュレーションは近似オッズで継続", exc_info=True)
    results = simulate_windows(
        {"2024_2025": args.input_2024, "2023_2024": args.input_2023},
        params=params,
        quinella_bracket_odds=qb_odds_df,
    )
    save_results(results, params=params, output_dir=args.output_dir)
    logger.info("ポートフォリオシミュレーション完了", output=str(args.output_dir))


def update_kelly_bankroll_from_weekly_pnl(
    params: PortfolioParams,
    realized_pnl_week_jpy: int,
    *,
    floor_ratio: float = 0.5,
) -> PortfolioParams:
    """週次実現損益で ``kelly_bankroll`` を更新する (m-P3).

    下限は ``floor_ratio * 現行 bankroll`` とする。上振れは損益をそのまま加算する。
    """
    if floor_ratio <= 0.0 or floor_ratio > 1.0:
        msg = f"floor_ratio は (0, 1] が必要: {floor_ratio}"
        raise ValueError(msg)
    floor = int(params.kelly_bankroll * floor_ratio)
    new_bankroll = max(floor, int(params.kelly_bankroll) + int(realized_pnl_week_jpy))
    return params.model_copy(update={"kelly_bankroll": new_bankroll})


if __name__ == "__main__":
    main()
