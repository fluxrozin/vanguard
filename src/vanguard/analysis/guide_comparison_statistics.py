"""指南書 §6: 複数系比較の統計検定・相関・被覆度."""

from __future__ import annotations

import math
from itertools import combinations
from typing import TypedDict

import numpy as np
import pandas as pd
from scipy import stats

from vanguard.analysis.guide_backtest_metrics import _race_level_returns
from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.t6_native_ev_shadow_run_execution import format_ticket_selection

DEFAULT_ALPHA = 0.05
DEFAULT_N_BOOTSTRAP = 2000
HOLDOUT_PROXY_WINDOW_DEFAULT = "2024_2025"


class GuideComparisonStats(TypedDict, total=False):
    alpha: float
    n_systems: int
    roi_z_tests: dict[str, dict[str, object]]
    bh_fdr: dict[str, dict[str, object]]
    bonferroni: dict[str, dict[str, object]]
    diebold_mariano: dict[str, object]
    pairwise: list[dict[str, object]]
    block_bootstrap_roi_diff: list[dict[str, object]]
    profit_top5_overlap: list[dict[str, object]]
    sealed_test: dict[str, object]
    holdout_proxy: dict[str, object]
    selection_bias: dict[str, object]
    clv_summary: dict[str, object]


def benjamini_hochberg_q(p_values: list[float | None]) -> list[float | None]:
    """BH FDR q 値 (scripts/analyze_intraday と同ロジック)."""
    n = len(p_values)
    entries = [
        (i, float(p)) for i, p in enumerate(p_values) if p is not None and math.isfinite(p) and 0.0 <= float(p) <= 1.0
    ]
    if not entries:
        return [None] * n
    entries.sort(key=lambda x: x[1])
    m = len(entries)
    sorted_q = [0.0] * m
    running = 1.0
    for j in range(m - 1, -1, -1):
        rank = j + 1
        pv = entries[j][1]
        candidate = pv * m / rank
        running = min(candidate, running)
        sorted_q[j] = running
    out: list[float | None] = [None] * n
    for j, (orig_i, _) in enumerate(entries):
        out[orig_i] = min(float(sorted_q[j]), 1.0)
    return out


def _ticket_bet_key(row: pd.Series) -> str:
    payload = {
        "bet_type": row.get("bet_type", ""),
        "horse_number": row.get("horse_number"),
        "horse_number_2": row.get("horse_number_2"),
        "horse_number_3": row.get("horse_number_3"),
    }
    return f"{row['race_id']}|{format_ticket_selection(payload)}"


def bet_selection_keys(tickets: pd.DataFrame) -> set[str]:
    """指南書 I01: race_id x bet_selection の集合."""
    if tickets.empty or "race_id" not in tickets.columns:
        return set()
    keys: set[str] = set()
    for _, row in tickets.iterrows():
        keys.add(_ticket_bet_key(row))
    return keys


def _race_profit_series(tickets: pd.DataFrame) -> pd.Series:
    if tickets.empty or "race_id" not in tickets.columns or "profit" not in tickets.columns:
        return pd.Series(dtype=float)
    profits = pd.to_numeric(tickets["profit"], errors="coerce").groupby(tickets["race_id"], observed=True).sum()
    return profits.astype(float)


def _aligned_race_profits(
    tickets_a: pd.DataFrame,
    tickets_b: pd.DataFrame,
    *,
    universe_race_ids: set[str] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    pa = _race_profit_series(tickets_a)
    pb = _race_profit_series(tickets_b)
    universe = set(pa.index.astype(str)) | set(pb.index.astype(str)) if universe_race_ids is None else universe_race_ids
    if not universe:
        return np.array([]), np.array([])
    ordered = sorted(universe)
    a_vals = np.array([float(pa.get(rid, 0.0)) for rid in ordered], dtype=float)
    b_vals = np.array([float(pb.get(rid, 0.0)) for rid in ordered], dtype=float)
    return a_vals, b_vals


def bet_overlap_metrics(keys_a: set[str], keys_b: set[str]) -> dict[str, object]:
    overlap = keys_a & keys_b
    n_a, n_b, n_o = len(keys_a), len(keys_b), len(overlap)
    union = len(keys_a | keys_b)
    return {
        "overlap_n": n_o,
        "keys_a": n_a,
        "keys_b": n_b,
        "overlap_pct_of_a": (n_o / n_a) if n_a else None,
        "overlap_pct_of_b": (n_o / n_b) if n_b else None,
        "jaccard": (n_o / union) if union else None,
    }


def pearson_return_correlation(tickets_a: pd.DataFrame, tickets_b: pd.DataFrame) -> float | None:
    """指南書 I02: レース収支ベクトル (未購入レースは 0) の Pearson."""
    a_vals, b_vals = _aligned_race_profits(tickets_a, tickets_b)
    if a_vals.size < 2:
        return None
    if float(np.std(a_vals)) < 1e-12 or float(np.std(b_vals)) < 1e-12:
        return None
    corr, _ = stats.pearsonr(a_vals, b_vals)
    return float(corr) if math.isfinite(corr) else None


def roi_z_test_one_system(tickets: pd.DataFrame, *, null_roi: float = 1.0) -> dict[str, object]:
    """指南書 C06: z = (ROI - 1) / (std / sqrt(n)). ROI は合算回収率."""
    returns = _race_level_returns(tickets)
    if returns.empty:
        return {"available": False, "reason": "購入レースなし"}
    arr = returns.astype(float).to_numpy()
    n = int(arr.size)
    stake_col = "bet_amount" if "bet_amount" in tickets.columns else None
    profit_col = "profit" if "profit" in tickets.columns else None
    if stake_col is None or profit_col is None:
        return {"available": False, "reason": "bet_amount/profit 列なし"}
    total_bet = float(pd.to_numeric(tickets[stake_col], errors="coerce").fillna(0.0).sum())
    total_profit = float(pd.to_numeric(tickets[profit_col], errors="coerce").fillna(0.0).sum())
    if total_bet <= 0.0:
        return {"available": False, "reason": "購入額ゼロ"}
    roi_system = (total_bet + total_profit) / total_bet
    std = float(arr.std(ddof=1)) if n > 1 else 0.0
    if std < 1e-12 or n < 2:
        return {
            "available": True,
            "n_races": n,
            "roi": roi_system,
            "z_stat": None,
            "p_value_two_sided": None,
            "note": "分散ゼロまたは n<2",
        }
    z_stat = (roi_system - null_roi) / (std / math.sqrt(n))
    p_value = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))
    return {
        "available": True,
        "n_races": n,
        "roi": roi_system,
        "z_stat": z_stat,
        "p_value_two_sided": p_value,
        "reject_h0_roi_eq_null_at_alpha": p_value < DEFAULT_ALPHA,
    }


def _monthly_roi_from_tickets(tickets: pd.DataFrame) -> dict[str, float]:
    """月キー → その月の合算 ROI (total_return / total_bet)."""
    if tickets.empty or "race_id" not in tickets.columns:
        return {}
    work = tickets.copy()
    if "race_date" not in work.columns:
        rets = _race_level_returns(tickets)
        if rets.empty:
            return {}
        return {"all": float(1.0 + rets.mean())}
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work = work.dropna(subset=["race_date"])
    if work.empty or "bet_amount" not in work.columns or "profit" not in work.columns:
        return {}
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    out: dict[str, float] = {}
    for month, grp in work.groupby("month", observed=True):
        bet = float(pd.to_numeric(grp["bet_amount"], errors="coerce").fillna(0.0).sum())
        prof = float(pd.to_numeric(grp["profit"], errors="coerce").fillna(0.0).sum())
        if bet > 0.0:
            out[str(month)] = (bet + prof) / bet
    return out


def block_bootstrap_roi_difference(
    tickets_a: pd.DataFrame,
    tickets_b: pd.DataFrame,
    *,
    n_bootstrap: int = DEFAULT_N_BOOTSTRAP,
    random_seed: int = 42,
) -> dict[str, object]:
    """指南書 P02: 共通月ブロックで ROI 差の BS CI (ペアリング)."""
    roi_a = _monthly_roi_from_tickets(tickets_a)
    roi_b = _monthly_roi_from_tickets(tickets_b)
    months = sorted(set(roi_a.keys()) & set(roi_b.keys()))
    if len(months) < 2:
        return {"available": False, "reason": "共通月ブロック<2"}
    rng = np.random.default_rng(random_seed)
    diffs = np.empty(n_bootstrap, dtype=float)
    n_blocks = len(months)
    month_arr = np.array(months, dtype=object)
    for i in range(n_bootstrap):
        picked = rng.choice(month_arr, size=n_blocks, replace=True)
        mean_a = float(np.mean([roi_a[str(m)] for m in picked]))
        mean_b = float(np.mean([roi_b[str(m)] for m in picked]))
        diffs[i] = mean_a - mean_b
    lo, hi = float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))
    mean_diff = float(diffs.mean())
    return {
        "available": True,
        "n_bootstrap": n_bootstrap,
        "n_blocks": n_blocks,
        "mean_roi_diff": mean_diff,
        "ci_95_low": lo,
        "ci_95_high": hi,
        "excludes_zero": (lo > 0.0) or (hi < 0.0),
    }


def wilcoxon_race_profit_diff(tickets_a: pd.DataFrame, tickets_b: pd.DataFrame) -> dict[str, object]:
    """指南書 P03: レース収支差の Wilcoxon (外れ値頑健)."""
    a_vals, b_vals = _aligned_race_profits(tickets_a, tickets_b)
    if a_vals.size < 10:
        return {"available": False, "reason": "n<10"}
    diff = a_vals - b_vals
    if float(np.std(diff)) < 1e-12:
        return {"available": False, "reason": "差分が定数"}
    try:
        res = stats.wilcoxon(diff, alternative="two-sided", method="auto")
    except ValueError as exc:
        return {"available": False, "reason": str(exc)}
    return {
        "available": True,
        "n_pairs": int(a_vals.size),
        "statistic": float(res.statistic),
        "p_value_two_sided": float(res.pvalue),
    }


def profit_top5_percent_overlap(
    tickets_a: pd.DataFrame,
    tickets_b: pd.DataFrame,
) -> dict[str, object]:
    """指南書 I04: 利益上位 5% レースの重複."""
    pa = _race_profit_series(tickets_a)
    pb = _race_profit_series(tickets_b)
    if pa.empty or pb.empty:
        return {"available": False}
    k_a = max(1, math.ceil(pa.size * 0.05))
    k_b = max(1, math.ceil(pb.size * 0.05))
    top_a = set(pa.nlargest(k_a).index.astype(str))
    top_b = set(pb.nlargest(k_b).index.astype(str))
    overlap = top_a & top_b
    return {
        "available": True,
        "top_a_n": len(top_a),
        "top_b_n": len(top_b),
        "overlap_n": len(overlap),
        "overlap_pct_of_a": len(overlap) / len(top_a) if top_a else None,
        "overlap_pct_of_b": len(overlap) / len(top_b) if top_b else None,
    }


def _build_sealed_and_holdout(
    *,
    by_window: dict[str, list[dict[str, object]]] | None,
    sealed_window_keys: tuple[str, ...] | None,
    holdout_proxy_window: str,
    slot_labels: dict[str, str],
) -> tuple[dict[str, object], dict[str, object]]:
    sealed: dict[str, object] = {
        "configured": sealed_window_keys is not None and len(sealed_window_keys) > 0,
        "window_keys": list(sealed_window_keys) if sealed_window_keys else [],
        "rows": [],
        "note": "",
    }
    holdout: dict[str, object] = {
        "proxy_window": holdout_proxy_window,
        "is_sealed_substitute": False,
        "rows": [],
        "note": (
            "本比較は OOF eval 窓合算のみ。真の封印テスト用の未使用期間は別途確保が必要。"
            f"以下は後半窓 `{holdout_proxy_window}` の感度参考 (封印代替ではない)。"
        ),
    }
    if not by_window:
        sealed["note"] = "窓別メトリクスなし"
        return sealed, holdout

    def _rows_for_window(window_key: str) -> list[dict[str, object]]:
        raw = by_window.get(window_key, [])
        out: list[dict[str, object]] = []
        for row in raw:
            if not isinstance(row, dict):
                continue
            key = str(row.get("key", ""))
            out.append(
                {
                    "key": key,
                    "label": slot_labels.get(key, key),
                    "available": row.get("available", True),
                    "reason": row.get("reason"),
                    "roi": row.get("roi"),
                    "total_profit": row.get("total_profit"),
                    "purchase_rate": row.get("purchase_rate"),
                    "n_bet_races": row.get("n_bet_races"),
                }
            )
        return out

    if sealed_window_keys:
        sealed["note"] = "設定済み窓のみで評価 (比較完了後に開ける期間として指定)"
        for wk in sealed_window_keys:
            sealed["rows"].extend([{**r, "window": wk} for r in _rows_for_window(wk)])
    else:
        sealed["note"] = "封印窓未設定。全 eval 窓を比較に使用済み。"

    holdout["rows"] = [{**r, "window": holdout_proxy_window} for r in _rows_for_window(holdout_proxy_window)]
    return sealed, holdout


def _daily_profits_by_preset(purchased_by_key: dict[str, pd.DataFrame]) -> dict[str, pd.Series]:
    out: dict[str, pd.Series] = {}
    for key, frame in purchased_by_key.items():
        if frame.empty or "race_date" not in frame.columns or "profit" not in frame.columns:
            continue
        daily = frame.groupby("race_date", observed=True)["profit"].sum().sort_index()
        out[key] = pd.to_numeric(daily, errors="coerce").fillna(0.0)
    return out


def compute_clv_summary(purchased_by_key: dict[str, pd.DataFrame]) -> dict[str, object]:
    """指南書 H07: プリセット別 CLV 集計 (odds_at_decision · final_odds 必須)."""
    by_preset: dict[str, dict[str, object]] = {}
    missing_columns = 0
    valid_rows = 0
    for key, frame in purchased_by_key.items():
        if frame.empty:
            by_preset[key] = {"available": False, "reason": "購入0件"}
            continue
        if "odds_at_decision" not in frame.columns or "final_odds" not in frame.columns:
            missing_columns += 1
            by_preset[key] = {"available": False, "reason": "odds_at_decision / final_odds 列なし"}
            continue
        decision = pd.to_numeric(frame["odds_at_decision"], errors="coerce")
        final = pd.to_numeric(frame["final_odds"], errors="coerce")
        mask = decision.notna() & final.notna() & (final > 0.0)
        if not bool(mask.any()):
            by_preset[key] = {"available": False, "reason": "CLV 算出可能行なし"}
            continue
        clv = ((decision[mask] - final[mask]) / final[mask]).astype(float)
        valid_rows += int(mask.sum())
        by_preset[key] = {
            "available": True,
            "n_bets": int(mask.sum()),
            "mean_clv": float(clv.mean()),
            "median_clv": float(clv.median()),
            "positive_clv_rate": float((clv > 0.0).mean()),
        }
    available = valid_rows > 0
    return {
        "available": available,
        "n_valid_rows": valid_rows,
        "by_preset": by_preset,
        "note": "CLV = (odds_at_decision - final_odds) / final_odds。正値が望ましい。",
    }


def build_guide_comparison_statistics(
    purchased_by_key: dict[str, pd.DataFrame],
    *,
    slot_labels: dict[str, str],
    by_window: dict[str, list[dict[str, object]]] | None = None,
    sealed_window_keys: tuple[str, ...] | None = None,
    holdout_proxy_window: str = HOLDOUT_PROXY_WINDOW_DEFAULT,
    n_bootstrap: int = DEFAULT_N_BOOTSTRAP,
    random_seed: int = 42,
    alpha: float = DEFAULT_ALPHA,
) -> GuideComparisonStats:
    """5 系など複数 preset の §6 指標を一括構築."""
    keys = sorted(purchased_by_key.keys())
    n_systems = len(keys)
    roi_z: dict[str, dict[str, object]] = {}
    p_list: list[float | None] = []
    p_keys: list[str] = []
    for key in keys:
        block = roi_z_test_one_system(purchased_by_key[key])
        roi_z[key] = {**block, "label": slot_labels.get(key, key)}
        pv = block.get("p_value_two_sided")
        p_list.append(float(pv) if isinstance(pv, (int, float)) and math.isfinite(float(pv)) else None)
        p_keys.append(key)

    q_vals = benjamini_hochberg_q(p_list)
    bh_fdr: dict[str, dict[str, object]] = {}
    bonf: dict[str, dict[str, object]] = {}
    m = max(1, n_systems)
    for key, p_raw, q_raw in zip(p_keys, p_list, q_vals, strict=True):
        bh_fdr[key] = {
            "p_value_raw": p_raw,
            "q_value_bh_fdr": q_raw,
            "significant_at_alpha": q_raw is not None and q_raw <= alpha,
        }
        bonf[key] = {
            "p_value_raw": p_raw,
            "p_value_bonferroni": min(1.0, float(p_raw) * m) if p_raw is not None else None,
            "significant_at_alpha": p_raw is not None and float(p_raw) * m <= alpha,
        }

    bet_keys = {k: bet_selection_keys(purchased_by_key[k]) for k in keys}
    pairwise: list[dict[str, object]] = []
    block_bs: list[dict[str, object]] = []
    top5: list[dict[str, object]] = []
    for a, b in combinations(keys, 2):
        ta, tb = purchased_by_key[a], purchased_by_key[b]
        ov = bet_overlap_metrics(bet_keys[a], bet_keys[b])
        corr = pearson_return_correlation(ta, tb)
        pair_label = f"{slot_labels.get(a, a)} vs {slot_labels.get(b, b)}"
        pairwise.append(
            {
                "a": a,
                "b": b,
                "label": pair_label,
                "bet_overlap": ov,
                "return_correlation": corr,
                "interpretation_overlap": _overlap_hint(ov),
                "interpretation_correlation": _correlation_hint(corr),
            }
        )
        bs = block_bootstrap_roi_difference(
            ta, tb, n_bootstrap=n_bootstrap, random_seed=random_seed + hash((a, b)) % 10_000
        )
        block_bs.append({"a": a, "b": b, "label": pair_label, **bs})
        w = wilcoxon_race_profit_diff(ta, tb)
        pairwise[-1]["wilcoxon"] = w
        top5.append(
            {
                "a": a,
                "b": b,
                "label": pair_label,
                **profit_top5_percent_overlap(ta, tb),
            }
        )

    sealed, holdout = _build_sealed_and_holdout(
        by_window=by_window,
        sealed_window_keys=sealed_window_keys,
        holdout_proxy_window=holdout_proxy_window,
        slot_labels=slot_labels,
    )

    daily = _daily_profits_by_preset(purchased_by_key)
    selection_bias = dict(
        compute_selection_bias_metrics(
            daily,
            n_trials=n_systems,
        )
    )
    clv_summary = compute_clv_summary(purchased_by_key)

    return GuideComparisonStats(
        alpha=alpha,
        n_systems=n_systems,
        roi_z_tests=roi_z,
        bh_fdr=bh_fdr,
        bonferroni=bonf,
        diebold_mariano={
            "available": False,
            "reason": (f"{n_systems}系で L1-L2 は同一 OOF モデルを共有。DM は Log Loss 差向けのため本比較では N/A"),
        },
        pairwise=pairwise,
        block_bootstrap_roi_diff=block_bs,
        profit_top5_overlap=top5,
        sealed_test=sealed,
        holdout_proxy=holdout,
        selection_bias=selection_bias,
        clv_summary=clv_summary,
    )


def _overlap_hint(ov: dict[str, object]) -> str:
    pct_a = ov.get("overlap_pct_of_a")
    if not isinstance(pct_a, (int, float)):
        return "—"
    if pct_a >= 0.70:
        return "重複70%以上: 実質同一系"
    if pct_a < 0.40:
        return "重複40%未満: 補完的候補"
    return "中間帯: 目視で券種・帯を確認"


def _correlation_hint(corr: float | None) -> str:
    if corr is None:
        return "—"
    if corr >= 0.80:
        return "相関0.8以上: 同一戦略に近い"
    if corr < 0.40:
        return "相関0.4未満: 分散効果の余地"
    return "中間帯"


def format_pct_ratio(x: object) -> str:
    val = as_float(x) if x is not None else None
    if val is None:
        return "—"
    return f"{val * 100:.2f}%"


def pairwise_overlap_cell(ov: dict[str, object]) -> str:
    d = as_dict(ov)
    pct = d.get("overlap_pct_of_a")
    n_o = d.get("overlap_n")
    if not isinstance(pct, (int, float)):
        return "—"
    return f"{pct * 100:.1f}% (n={n_o})"
