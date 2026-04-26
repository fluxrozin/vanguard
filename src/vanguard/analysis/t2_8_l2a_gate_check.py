"""T2-8 L2a: `portfolio_bets` から p42 §4.4.2.2 系の券別ゲートを機械判定する."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

import pandas as pd

from vanguard.analysis.t2_8_l2a_bet_kpi import aggregate_bet_type_by_window_p42_s512

DEFAULT_ENFORCE_BET_TYPES: Final[tuple[str, ...]] = ("exacta", "show", "trio")


@dataclass(frozen=True)
class BetTypeGateRow:
    """1 券種の early/late に対するゲート判定 (表示用)."""

    bet_type: str
    n_early: int
    n_late: int
    roi_early: float
    roi_late: float
    slip_early: float
    slip_late: float
    min_n_ok_early: bool
    min_n_ok_late: bool
    roi_both_ge_1: bool
    slip_both_ge_1: bool
    slip_defined: bool
    stability_same_sign: bool

    def any_enforced_fail(
        self,
        *,
        min_n: int,
        require_slip: bool,
        check_stability: bool,
    ) -> bool:
        """母数・ROI・(任意) slip・(任意) 安定のいずれかが未達なら真。"""
        if not (self.min_n_ok_early and self.min_n_ok_late):
            return True
        if not self.roi_both_ge_1:
            return True
        if require_slip and self.slip_defined and not self.slip_both_ge_1:
            return True
        if require_slip and not self.slip_defined:
            return True
        return bool(check_stability and not self.stability_same_sign)


def _is_nan(x: float) -> bool:
    return isinstance(x, float) and math.isnan(x)


def _sign_excess_roi(v: float) -> int | None:
    """`roi_on_stake - 1` の符号 (-1/0/1)。`nan` なら `None`。"""
    if _is_nan(v):
        return None
    d = v - 1.0
    if d > 0.0:
        return 1
    if d < 0.0:
        return -1
    return 0


def evaluate_bet_type_gates(
    portfolio_bets: pd.DataFrame,
    *,
    min_n: int = 400,
) -> list[BetTypeGateRow]:
    """`aggregate_bet_type_by_window_p42_s512` 結果から券別ゲート行を返す。"""
    agg = aggregate_bet_type_by_window_p42_s512(portfolio_bets)
    has_slip = "profit_slip_3pct" in portfolio_bets.columns
    rows: list[BetTypeGateRow] = []
    for _, r in agg.iterrows():
        bt = str(r["bet_type"])
        ne = int(r["n_p44_early"])
        nl = int(r["n_p44_late"])
        re = float(r["roi_p44_early"])
        rl = float(r["roi_p44_late"])
        se = float(r["roi_slippage_3pct_p44_early"])
        sl = float(r["roi_slippage_3pct_p44_late"])
        slip_def = has_slip and not (_is_nan(se) and _is_nan(sl))
        s_e = _sign_excess_roi(re)
        s_l = _sign_excess_roi(rl)
        stability = s_e is not None and s_l is not None and s_e == s_l
        rows.append(
            BetTypeGateRow(
                bet_type=bt,
                n_early=ne,
                n_late=nl,
                roi_early=re,
                roi_late=rl,
                slip_early=se,
                slip_late=sl,
                min_n_ok_early=ne >= min_n,
                min_n_ok_late=nl >= min_n,
                roi_both_ge_1=(not _is_nan(re) and re >= 1.0) and (not _is_nan(rl) and rl >= 1.0),
                slip_both_ge_1=(not _is_nan(se) and se >= 1.0) and (not _is_nan(sl) and sl >= 1.0),
                slip_defined=slip_def,
                stability_same_sign=stability,
            ),
        )
    return rows


def enforced_types_fail(
    rows: list[BetTypeGateRow],
    enforce: tuple[str, ...],
    *,
    min_n: int,
    require_slip: bool,
    check_stability: bool,
) -> tuple[bool, list[str]]:
    """`enforce` に列挙した券種のいずれかがゲート未達なら (True, 理由列)。"""
    by_bt = {x.bet_type: x for x in rows}
    reasons: list[str] = []
    for bt in enforce:
        row = by_bt.get(bt)
        if row is None:
            reasons.append(f"{bt}: 集計行が無い")
            continue
        if row.any_enforced_fail(min_n=min_n, require_slip=require_slip, check_stability=check_stability):
            reasons.append(
                f"{bt}: min_n=({row.min_n_ok_early},{row.min_n_ok_late}) roi_both={row.roi_both_ge_1} "
                f"slip_both={row.slip_both_ge_1} slip_def={row.slip_defined} stability={row.stability_same_sign}",
            )
    return (len(reasons) > 0, reasons)
