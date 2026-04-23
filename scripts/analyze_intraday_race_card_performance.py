#!/usr/bin/env python3
"""Intra-day race card slices: logloss, favorite-line ROI proxy, odds entropy.

Plan: docs/analysis/evidence/race_number_intraday_performance_verification_plan_20260422.md
Covers M1 (row logloss), M0-like (one favorite win bet per race), C3-like (race-level odds entropy).
Optional --with-grade-from-db: join races.grade_cd for C1/C2 (requires PostgreSQL DSN).
Optional M2: --m2-bets-detail or --include-m2-from-run-dir loads profitability_runner ``bets_detail.csv``
for ROI / hit-rate by ``race_half`` (bet rows, same EV caps as the source run).
With ``--with-grade-from-db``, also writes **grade-primary** tables (``grade_m1_*``, ``grade_m0_*``):
row logloss and favorite proxy **pooled by ``grade_label``** (no ``race_half`` split).
With DB strata on M2 rows, also writes **``m2_by_grade_label.csv``** (M2 pooled by grade) and
**``m2_by_grade_and_{surface,quarter,course_cd}.csv``** (plan §0: grade-fixed venue / surface / quarter).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import log_loss

EPS = 1e-6

_GRADE_CD_TO_LABEL: dict[str, str] = {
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


def _grade_label_from_cd(series: pd.Series) -> pd.Series:
    """Map races.grade_cd first letter to label; NULL/blank -> grade_unknown (not merged with mapped classes)."""
    raw = series.copy()
    is_blank = raw.isna() | (raw.astype(str).str.strip() == "") | (raw.astype(str).str.strip().str.lower() == "nan")
    s = raw.astype(str).str.strip().str.upper().str[:1]
    mapped = s.map(_GRADE_CD_TO_LABEL)
    out = pd.Series(index=series.index, dtype=object)
    out.loc[is_blank] = "grade_unknown"
    ok = ~is_blank & mapped.notna()
    out.loc[ok] = mapped.loc[ok]
    bad = ~is_blank & mapped.isna()
    out.loc[bad] = "grade_other_code"
    return out


def _fetch_race_grade_rows(
    race_ids: list[str],
    *,
    statement_timeout_ms: int,
    chunk_size: int = 600,
) -> pd.DataFrame:
    """races から race_id, grade_cd, race_number, netkeiba 名, 層別用メタをバッチ取得する."""
    from vanguard.db.connection import get_connection
    from vanguard.exceptions import DbConnectionError

    uniq = sorted(set(race_ids))
    if not uniq:
        return pd.DataFrame(
            columns=[
                "race_id",
                "grade_cd",
                "race_number_db",
                "race_name_netkeiba",
                "course_cd",
                "race_date_db",
                "track_cd",
            ]
        )

    parts: list[pd.DataFrame] = []
    try:
        with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
            for i in range(0, len(uniq), chunk_size):
                chunk = uniq[i : i + chunk_size]
                placeholders = ",".join(["%s"] * len(chunk))
                q = (
                    f"SELECT race_id, grade_cd, race_number AS race_number_db, race_name_netkeiba, "
                    f"course_cd, race_date AS race_date_db, track_cd "
                    f"FROM races WHERE race_id IN ({placeholders})"
                )
                parts.append(pd.read_sql_query(q, conn, params=chunk))
    except DbConnectionError:
        raise

    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    out = out.drop_duplicates(subset=["race_id"], keep="first")
    out["race_id"] = out["race_id"].astype(str)
    return out


def _race_number_from_race_id(race_id: pd.Series) -> pd.Series:
    return pd.to_numeric(race_id.astype(str).str[-2:], errors="coerce").fillna(-1).astype(int)


def _race_half(rn: pd.Series) -> pd.Series:
    return pd.Series(np.where(rn <= 6, "early_1_6", "late_7_12"), index=rn.index)


def _race_bin(rn: pd.Series) -> pd.Series:
    out = pd.Series("OTHER", index=rn.index, dtype=object)
    out = out.mask((rn >= 1) & (rn <= 3), "R1_3")
    out = out.mask((rn >= 4) & (rn <= 6), "R4_6")
    out = out.mask((rn >= 7) & (rn <= 9), "R7_9")
    out = out.mask((rn >= 10) & (rn <= 12), "R10_12")
    return out


def _clip_proba(p: np.ndarray) -> np.ndarray:
    x = np.asarray(p, dtype=float)
    return np.clip(x, EPS, 1.0 - EPS)


def _segment_logloss(df: pd.DataFrame, segment_col: str) -> pd.DataFrame:
    y = pd.to_numeric(df["target_win"], errors="coerce")
    p = pd.to_numeric(df["pred_proba"], errors="coerce")
    mask = y.isin([0, 1]) & p.notna()
    rows = []
    for seg, g in df.loc[mask].groupby(segment_col, sort=False):
        yy = y.loc[g.index].astype(int).values
        pp = _clip_proba(p.loc[g.index].values)
        rows.append(
            {
                segment_col: seg,
                "n_rows": len(g),
                "logloss": float(log_loss(yy, pp, labels=[0, 1])),
            }
        )
    return pd.DataFrame(rows)


def _favorite_one_row_per_race(df: pd.DataFrame) -> pd.DataFrame:
    """One row per race_id: popularity==1 if present else min odds."""
    need = {"race_id", "horse_number", "odds", "popularity", "post_final_position", "win_payout", "race_number"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"predictions に不足列: {sorted(missing)}")
    pieces: list[pd.Series] = []
    for _, g in df.groupby("race_id", sort=False):
        pop = pd.to_numeric(g["popularity"], errors="coerce")
        one_mask = pop == 1
        if one_mask.any():
            sub = g.loc[one_mask]
            row = sub.sort_values("odds").iloc[0]
        else:
            odds = pd.to_numeric(g["odds"], errors="coerce")
            row = g.loc[odds.idxmin()]
        pieces.append(row)
    return pd.DataFrame(pieces).reset_index(drop=True)


def _favorite_metrics(fav: pd.DataFrame, segment_col: str) -> pd.DataFrame:
    fav = fav.copy()
    fav["hit"] = (pd.to_numeric(fav["post_final_position"], errors="coerce") == 1).astype(int)
    fav["n_bets"] = 1
    rows = []
    for seg, g in fav.groupby(segment_col, sort=False):
        n = len(g)
        hits = int(g["hit"].sum())
        roi_raw = float(pd.to_numeric(g["win_payout"], errors="coerce").fillna(0).sum() / (n * 100.0))
        rows.append(
            {
                segment_col: seg,
                "n_races": n,
                "n_hits": hits,
                "hit_rate": hits / n if n else float("nan"),
                "ROI_raw_payout_sum_over_n100": roi_raw,
            }
        )
    return pd.DataFrame(rows)


def _chi2_early_late_hit(fav: pd.DataFrame) -> dict[str, float | int]:
    """2x2 contingency: early vs late x hit vs miss (favorite proxy)."""
    fav = fav.copy()
    fav["half"] = _race_half(pd.to_numeric(fav["race_number"], errors="coerce").fillna(-1).astype(int))
    fav["hit"] = (pd.to_numeric(fav["post_final_position"], errors="coerce") == 1).astype(int)
    early = fav[fav["half"] == "early_1_6"]
    late = fav[fav["half"] == "late_7_12"]
    a, b = int(early["hit"].sum()), int((1 - early["hit"]).sum())
    c, d = int(late["hit"].sum()), int((1 - late["hit"]).sum())
    tab = np.array([[a, b], [c, d]])
    chi2, p, _, _ = stats.chi2_contingency(tab)
    return {"early_hits": a, "early_miss": b, "late_hits": c, "late_miss": d, "chi2": float(chi2), "p_value": float(p)}


def _logloss_by_two_keys(df: pd.DataFrame, key_a: str, key_b: str, *, min_rows: int = 1) -> pd.DataFrame:
    y = pd.to_numeric(df["target_win"], errors="coerce")
    p = pd.to_numeric(df["pred_proba"], errors="coerce")
    mask = y.isin([0, 1]) & p.notna() & df[key_a].notna() & df[key_b].notna()
    rows = []
    for key, g in df.loc[mask].groupby([key_a, key_b], sort=False):
        va, vb = cast(tuple[Any, Any], key)
        yy = y.loc[g.index].astype(int).values
        pp = _clip_proba(p.loc[g.index].values)
        n = len(g)
        if n < min_rows:
            continue
        rows.append(
            {
                key_a: va,
                key_b: vb,
                "n_rows": n,
                "logloss": float(log_loss(yy, pp, labels=[0, 1])),
            }
        )
    return pd.DataFrame(rows)


def _favorite_metrics_two_keys(fav: pd.DataFrame, key_a: str, key_b: str) -> pd.DataFrame:
    fav = fav.copy()
    fav["hit"] = (pd.to_numeric(fav["post_final_position"], errors="coerce") == 1).astype(int)
    rows = []
    for key, g in fav.groupby([key_a, key_b], sort=False):
        va, vb = cast(tuple[Any, Any], key)
        n = len(g)
        hits = int(g["hit"].sum())
        roi_raw = float(pd.to_numeric(g["win_payout"], errors="coerce").fillna(0).sum() / (n * 100.0))
        rows.append(
            {
                key_a: va,
                key_b: vb,
                "n_races": n,
                "n_hits": hits,
                "hit_rate": hits / n if n else float("nan"),
                "ROI_raw_payout_sum_over_n100": roi_raw,
            }
        )
    return pd.DataFrame(rows)


def _chi2_early_late_hit_subset(fav: pd.DataFrame) -> dict[str, float | int | None]:
    """favorite 1 行/レースに限定。件数不足なら p_value は None。"""
    fav = fav.copy()
    fav["half"] = _race_half(pd.to_numeric(fav["race_number"], errors="coerce").fillna(-1).astype(int))
    fav["hit"] = (pd.to_numeric(fav["post_final_position"], errors="coerce") == 1).astype(int)
    early = fav[fav["half"] == "early_1_6"]
    late = fav[fav["half"] == "late_7_12"]
    a, b = int(early["hit"].sum()), int((1 - early["hit"]).sum())
    c, d = int(late["hit"].sum()), int((1 - late["hit"]).sum())
    if min(a, b, c, d) < 1 or (a + b + c + d) < 30:
        return {"early_hits": a, "early_miss": b, "late_hits": c, "late_miss": d, "chi2": None, "p_value": None}
    tab = np.array([[a, b], [c, d]])
    chi2, p, _, _ = stats.chi2_contingency(tab)
    return {"early_hits": a, "early_miss": b, "late_hits": c, "late_miss": d, "chi2": float(chi2), "p_value": float(p)}


def _surface_bucket_series(track_cd: pd.Series) -> pd.Series:
    """JV track_cd: <30 芝, 30-49 障害, >=50 ダート (features._encode_track_type と同型の粗分類)."""
    v = pd.to_numeric(track_cd, errors="coerce")
    out = pd.Series("不明", index=track_cd.index, dtype=object)
    out = out.mask(v < 30, "芝")
    out = out.mask((v >= 30) & (v < 50), "障害")
    out = out.mask(v >= 50, "ダート")
    return out


def _calendar_quarter_label_series(dates: pd.Series) -> pd.Series:
    """暦年に依存しない Q1-Q4 (フェーズ S の季節層)."""
    rd = pd.to_datetime(dates, errors="coerce")
    m = rd.dt.month
    q = ((m.astype("float64") - 1) // 3 + 1).astype("Int64")
    out = pd.Series("不明", index=dates.index, dtype=object)
    ok = q.notna() & (q >= 1) & (q <= 4)
    out.loc[ok] = "Q" + q.loc[ok].astype(int).astype(str)
    return out


def _benjamini_hochberg_q(p_values: list[float | None]) -> list[float | None]:
    """BH FDR (層別の複数 course_cd 等). None / 範囲外は調整対象外."""
    n = len(p_values)
    entries = [
        (i, float(p)) for i, p in enumerate(p_values) if p is not None and np.isfinite(p) and 0.0 <= float(p) <= 1.0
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


def _stratified_early_late_chi2_rows(
    fav: pd.DataFrame,
    stratum_col: str,
    *,
    grade_label: str | None,
    min_total_races: int = 30,
) -> pd.DataFrame:
    """層別の 2x2 chi2 (1 番人気代理). grade_label が None なら全級."""
    base = fav.copy()
    if grade_label is not None:
        base = base[base["grade_label"] == grade_label]
    rows: list[dict[str, object]] = []
    if stratum_col not in base.columns or base.empty:
        return pd.DataFrame()
    for val in sorted(base[stratum_col].dropna().astype(str).unique()):
        sub = base[base[stratum_col].astype(str) == val]
        if len(sub) < min_total_races:
            continue
        st = _chi2_early_late_hit_subset(sub)
        if st.get("p_value") is None and st.get("chi2") is None:
            continue
        rows.append(
            {
                "stratum_col": stratum_col,
                "stratum": val,
                "grade_filter": grade_label if grade_label is not None else "ALL",
                **st,
            }
        )
    out = pd.DataFrame(rows)
    if out.empty or "p_value" not in out.columns:
        return out
    qvals = _benjamini_hochberg_q([float(x) if x is not None and np.isfinite(x) else None for x in out["p_value"]])
    out["p_value_bh_fdr"] = qvals
    return out


def _chi2_early_late_bet_hit_subset(bets: pd.DataFrame) -> dict[str, float | int | None]:
    """前半 vs 後半 x 的中 (bet 行単位). 件数不足なら p_value は None."""
    b = bets.copy()
    b["race_number"] = _race_number_from_race_id(b["race_id"])
    b["half"] = _race_half(b["race_number"])
    b["hit"] = pd.to_numeric(b["is_hit"], errors="coerce").fillna(0).astype(int)
    early = b[b["half"] == "early_1_6"]
    late = b[b["half"] == "late_7_12"]
    a, b_miss = int(early["hit"].sum()), int((1 - early["hit"]).sum())
    c, d_miss = int(late["hit"].sum()), int((1 - late["hit"]).sum())
    if min(a, b_miss, c, d_miss) < 1 or (a + b_miss + c + d_miss) < 30:
        return {
            "early_hits": a,
            "early_miss": b_miss,
            "late_hits": c,
            "late_miss": d_miss,
            "chi2": None,
            "p_value": None,
        }
    tab = np.array([[a, b_miss], [c, d_miss]])
    chi2, p, _, _ = stats.chi2_contingency(tab)
    return {
        "early_hits": a,
        "early_miss": b_miss,
        "late_hits": c,
        "late_miss": d_miss,
        "chi2": float(chi2),
        "p_value": float(p),
    }


def _chi2_early_late_bet_hit_global(bets: pd.DataFrame) -> dict[str, float | int | None]:
    """M2 全体の 2x2 (最小セル 0 なら検定なし)."""
    b = bets.copy()
    b["race_number"] = _race_number_from_race_id(b["race_id"])
    b["half"] = _race_half(b["race_number"])
    b["hit"] = pd.to_numeric(b["is_hit"], errors="coerce").fillna(0).astype(int)
    early = b[b["half"] == "early_1_6"]
    late = b[b["half"] == "late_7_12"]
    a, b_miss = int(early["hit"].sum()), int((1 - early["hit"]).sum())
    c, d_miss = int(late["hit"].sum()), int((1 - late["hit"]).sum())
    if min(a, b_miss, c, d_miss) < 1:
        return {
            "early_hits": a,
            "early_miss": b_miss,
            "late_hits": c,
            "late_miss": d_miss,
            "chi2": None,
            "p_value": None,
        }
    tab = np.array([[a, b_miss], [c, d_miss]])
    chi2, p, _, _ = stats.chi2_contingency(tab)
    return {
        "early_hits": a,
        "early_miss": b_miss,
        "late_hits": c,
        "late_miss": d_miss,
        "chi2": float(chi2),
        "p_value": float(p),
    }


def _stratified_early_late_chi2_bets_rows(
    bets: pd.DataFrame,
    stratum_col: str,
    *,
    grade_label: str | None,
    min_total_bets: int = 25,
) -> pd.DataFrame:
    """層別 2x2 chi2 (M2 bet 行)."""
    base = bets.copy()
    if grade_label is not None:
        base = base[base["grade_label"] == grade_label]
    rows: list[dict[str, object]] = []
    if stratum_col not in base.columns or base.empty:
        return pd.DataFrame()
    for val in sorted(base[stratum_col].dropna().astype(str).unique()):
        sub = base[base[stratum_col].astype(str) == val]
        if len(sub) < min_total_bets:
            continue
        st = _chi2_early_late_bet_hit_subset(sub)
        if st.get("p_value") is None and st.get("chi2") is None:
            continue
        rows.append(
            {
                "stratum_col": stratum_col,
                "stratum": val,
                "grade_filter": grade_label if grade_label is not None else "ALL",
                **st,
            }
        )
    out = pd.DataFrame(rows)
    if out.empty or "p_value" not in out.columns:
        return out
    qvals = _benjamini_hochberg_q([float(x) if x is not None and np.isfinite(x) else None for x in out["p_value"]])
    out["p_value_bh_fdr"] = qvals
    return out


def _m2_aggregate_by_half(bets: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for half, g in bets.groupby("race_half", sort=False):
        stake = float(pd.to_numeric(g["bet_amount"], errors="coerce").fillna(0).sum())
        prof = float(pd.to_numeric(g["profit"], errors="coerce").fillna(0).sum())
        nh = int(pd.to_numeric(g["is_hit"], errors="coerce").fillna(0).sum())
        n = len(g)
        rows.append(
            {
                "race_half": half,
                "n_bets": n,
                "total_bet_amount": stake,
                "total_profit": prof,
                "roi_on_stake": prof / stake if stake > 0 else float("nan"),
                "hit_rate": nh / n if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def _build_grade_primary_contrasts(
    fav_ok: pd.DataFrame,
    ll_grade_only: pd.DataFrame,
) -> dict[str, object]:
    """Pre-registered grade contrasts: logloss deltas + 2x2 favorite hit homogeneity tests."""
    ll_idx = ll_grade_only.set_index("grade_label")
    log_pairs = [("新馬", "未勝利"), ("1勝", "未勝利"), ("OP", "未勝利")]
    log_rows: list[dict[str, object]] = []
    for ga, gb in log_pairs:
        if ga not in ll_idx.index or gb not in ll_idx.index:
            log_rows.append({"pair": [ga, gb], "skipped": True, "reason": "missing_grade_in_m1_table"})
            continue
        la = float(ll_idx.loc[ga, "logloss"])
        lb = float(ll_idx.loc[gb, "logloss"])
        na = int(ll_idx.loc[ga, "n_rows"])
        nb = int(ll_idx.loc[gb, "n_rows"])
        log_rows.append(
            {
                "pair": [ga, gb],
                "logloss_first": la,
                "logloss_second": lb,
                "delta_first_minus_second": la - lb,
                "n_rows_first": na,
                "n_rows_second": nb,
                "note": "positive delta => first grade higher logloss (worse calibration fit on average)",
            }
        )

    fav_x = fav_ok.copy()
    fav_x["hit"] = (pd.to_numeric(fav_x["post_final_position"], errors="coerce") == 1).astype(int)
    fav_pairs = [("新馬", "未勝利"), ("1勝", "未勝利")]
    fav_tests: list[dict[str, object]] = []
    for ga, gb in fav_pairs:
        a = fav_x[fav_x["grade_label"] == ga]
        b = fav_x[fav_x["grade_label"] == gb]
        if len(a) < 40 or len(b) < 40:
            fav_tests.append({"pair": [ga, gb], "skipped": True, "reason": "n_races<40"})
            continue
        h1, miss1 = int(a["hit"].sum()), int((1 - a["hit"]).sum())
        h2, miss2 = int(b["hit"].sum()), int((1 - b["hit"]).sum())
        if min(h1, miss1, h2, miss2) < 1:
            fav_tests.append({"pair": [ga, gb], "skipped": True, "reason": "degenerate_2x2"})
            continue
        chi2, p, _, _ = stats.chi2_contingency(np.array([[h1, miss1], [h2, miss2]]))
        r1 = h1 / (h1 + miss1) if (h1 + miss1) else float("nan")
        r2 = h2 / (h2 + miss2) if (h2 + miss2) else float("nan")
        fav_tests.append(
            {
                "pair": [ga, gb],
                "n_races_first": len(a),
                "n_races_second": len(b),
                "hit_rate_first": r1,
                "hit_rate_second": r2,
                "diff_hit_rate_pp": (r1 - r2) * 100.0,
                "chi2": float(chi2),
                "p_value": float(p),
            }
        )

    pvals = [float(cast(Any, x["p_value"])) for x in fav_tests if x.get("p_value") is not None]
    k = len(pvals)
    bonf = 0.05 / k if k else None
    return {
        "pre_registered_note": (
            "Contrasts fixed in code (2026-04-23): logloss pairs (新馬,未勝利),(1勝,未勝利),(OP,未勝利); "
            "favorite 2x2 homogeneity (新馬,未勝利),(1勝,未勝利). Bonferroni alpha=0.05/k on favorite p-values only."
        ),
        "logloss_contrasts": log_rows,
        "favorite_proxy_chi2_homogeneity": fav_tests,
        "favorite_bonferroni": {"k_tests": k, "alpha_per_test": bonf},
    }


def _parse_m2_bet_type_filter(s: str | None) -> frozenset[str] | None:
    if s is None or not str(s).strip():
        return None
    parts = [x.strip() for x in str(s).split(",") if x.strip()]
    return frozenset(parts) if parts else None


def _load_m2_ticket_csv(path: Path, *, bet_type_filter: frozenset[str] | None) -> pd.DataFrame:
    """``bets_detail.csv`` / ``portfolio_bets.csv`` 等: 必須列 ``race_id,bet_amount,profit,is_hit``."""
    raw = pd.read_csv(path)
    required = {"race_id", "bet_amount", "profit", "is_hit"}
    missing = required - set(raw.columns)
    if missing:
        msg = f"M2 ticket CSV missing columns: {sorted(missing)}"
        raise ValueError(msg)
    optional = ("race_date", "bet_type", "grade_cd", "window")
    use_cols = list(required | {c for c in optional if c in raw.columns})
    out = raw[use_cols].copy()
    out["race_id"] = out["race_id"].astype(str)
    out["bet_amount"] = pd.to_numeric(out["bet_amount"], errors="coerce").fillna(0)
    out["profit"] = pd.to_numeric(out["profit"], errors="coerce").fillna(0.0)
    out["is_hit"] = pd.to_numeric(out["is_hit"], errors="coerce").fillna(0).astype(int)
    if bet_type_filter and "bet_type" in out.columns:
        out = out.loc[out["bet_type"].astype(str).isin(bet_type_filter)].copy()
    return out


def _m2_aggregate_by_half_and_grade(bets: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for key, g in bets.groupby(["race_half", "grade_label"], sort=False):
        half, gl = cast(tuple[Any, Any], key)
        if pd.isna(gl) or str(gl).strip() == "":
            continue
        stake = float(pd.to_numeric(g["bet_amount"], errors="coerce").fillna(0).sum())
        prof = float(pd.to_numeric(g["profit"], errors="coerce").fillna(0).sum())
        nh = int(pd.to_numeric(g["is_hit"], errors="coerce").fillna(0).sum())
        n = len(g)
        if n < 5:
            continue
        rows.append(
            {
                "race_half": half,
                "grade_label": gl,
                "n_bets": n,
                "total_bet_amount": stake,
                "total_profit": prof,
                "roi_on_stake": prof / stake if stake > 0 else float("nan"),
                "hit_rate": nh / n if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def _m2_aggregate_by_grade_only(bets: pd.DataFrame) -> pd.DataFrame:
    """M2 bet rows pooled over ``race_half`` (plan: grade-level M2 breakdown)."""
    rows: list[dict[str, object]] = []
    for gl, g in bets.groupby("grade_label", sort=False):
        if pd.isna(gl) or str(gl).strip() == "":
            continue
        stake = float(pd.to_numeric(g["bet_amount"], errors="coerce").fillna(0).sum())
        prof = float(pd.to_numeric(g["profit"], errors="coerce").fillna(0).sum())
        nh = int(pd.to_numeric(g["is_hit"], errors="coerce").fillna(0).sum())
        n = len(g)
        rows.append(
            {
                "grade_label": gl,
                "n_bets": n,
                "total_bet_amount": stake,
                "total_profit": prof,
                "roi_on_stake": prof / stake if stake > 0 else float("nan"),
                "hit_rate": nh / n if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def _m2_aggregate_by_grade_and_stratum(
    bets: pd.DataFrame,
    stratum_col: str,
    *,
    min_n_bets: int = 15,
) -> pd.DataFrame:
    """Within each ``grade_label``, aggregate M2 metrics per stratum (course / surface / quarter)."""
    if stratum_col not in bets.columns:
        return pd.DataFrame()
    rows: list[dict[str, object]] = []
    for key, g in bets.groupby(["grade_label", stratum_col], sort=False):
        gl, st = cast(tuple[Any, Any], key)
        if pd.isna(gl) or str(gl).strip() == "":
            continue
        if pd.isna(st) or str(st).strip() == "":
            continue
        n = len(g)
        if n < min_n_bets:
            continue
        stake = float(pd.to_numeric(g["bet_amount"], errors="coerce").fillna(0).sum())
        prof = float(pd.to_numeric(g["profit"], errors="coerce").fillna(0).sum())
        nh = int(pd.to_numeric(g["is_hit"], errors="coerce").fillna(0).sum())
        rows.append(
            {
                "grade_label": gl,
                stratum_col: st,
                "n_bets": n,
                "total_bet_amount": stake,
                "total_profit": prof,
                "roi_on_stake": prof / stake if stake > 0 else float("nan"),
                "hit_rate": nh / n if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def _entropy_by_half(ent: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for seg, g in ent.groupby("race_half", sort=False):
        rows.append(
            {
                "race_half": seg,
                "n_races": len(g),
                "mean_odds_entropy": float(g["odds_entropy"].mean()),
                "std_odds_entropy": float(g["odds_entropy"].std(ddof=1)) if len(g) > 1 else 0.0,
            }
        )
    return pd.DataFrame(rows)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--predictions",
        type=Path,
        default=None,
        help="profitability_runner の predictions.csv (M1/C1/C2 に使用)",
    )
    p.add_argument(
        "--m2-bets-detail",
        type=Path,
        default=None,
        dest="m2_bets_detail",
        help="M2: 同一ランの bets_detail.csv (運用ポリシー一致のベット行)",
    )
    p.add_argument(
        "--include-m2-from-run-dir",
        action="store_true",
        help="M2: --predictions と同じ親ディレクトリの bets_detail.csv を自動読込",
    )
    p.add_argument(
        "--m2-bet-type-filter",
        type=str,
        default=None,
        help='M2: 残す bet_type をカンマ区切り (例: "win" または portfolio の複合券を除外)',
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory (default: artifacts/analysis/race_card_intraday/<parent dirname>/)",
    )
    p.add_argument(
        "--with-grade-from-db",
        action="store_true",
        help="Join races.grade_cd from DB (C1/C2). Requires DB; see --db-statement-timeout-ms.",
    )
    p.add_argument(
        "--db-statement-timeout-ms",
        type=int,
        default=120_000,
        help="Statement timeout when querying races (default 120000).",
    )
    p.add_argument(
        "--fill-grade-from-netkeiba-name",
        action="store_true",
        help="When used with --with-grade-from-db, fill NULL grade_cd using race_name_netkeiba heuristics.",
    )
    args = p.parse_args()

    if args.predictions is None and args.m2_bets_detail is None and not args.include_m2_from_run_dir:
        p.error("Provide --predictions and/or --m2-bets-detail or --include-m2-from-run-dir")

    pred_path = args.predictions.expanduser().resolve() if args.predictions else None
    if pred_path is not None and not pred_path.is_file():
        print(f"not found: {pred_path}", file=sys.stderr)  # noqa: T201
        return 1

    m2_path: Path | None = None
    if args.m2_bets_detail is not None:
        m2_path = args.m2_bets_detail.expanduser().resolve()
    elif args.include_m2_from_run_dir:
        if pred_path is None:
            print("--include-m2-from-run-dir requires --predictions", file=sys.stderr)  # noqa: T201
            return 2
        m2_path = pred_path.parent / "bets_detail.csv"
    if m2_path is not None and not m2_path.is_file():
        print(f"m2 bets_detail not found: {m2_path}", file=sys.stderr)  # noqa: T201
        return 1

    if args.fill_grade_from_netkeiba_name and not args.with_grade_from_db:
        print("--fill-grade-from-netkeiba-name requires --with-grade-from-db", file=sys.stderr)  # noqa: T201
        return 2

    out_dir_arg = args.output_dir
    if out_dir_arg is None:
        if pred_path is not None:
            stem = pred_path.parent.name
        elif m2_path is not None:
            stem = f"{m2_path.parent.name}_m2_bets_only"
        else:
            stem = "race_card_intraday"
        if args.fill_grade_from_netkeiba_name:
            stem = f"{stem}_nk_grade_fill"
        out_dir = Path("artifacts/analysis/race_card_intraday") / stem
    else:
        out_dir = out_dir_arg
    out_dir = out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    df: pd.DataFrame | None = None
    fav: pd.DataFrame | None = None
    ll_half = ll_bin = fav_half = fav_bin = ent_half = None
    chi: dict[str, float | int] | None = None

    if pred_path is not None:
        usecols = [
            "race_id",
            "horse_number",
            "race_date",
            "odds",
            "popularity",
            "post_final_position",
            "target_win",
            "pred_proba",
            "win_payout",
        ]
        df = pd.read_csv(pred_path, usecols=lambda c: c in usecols)
        df["race_id"] = df["race_id"].astype(str)
        df["race_number"] = _race_number_from_race_id(df["race_id"])
        invalid = (df["race_number"] < 1) | (df["race_number"] > 18)
        if invalid.any():
            df = df.loc[~invalid].copy()
        df["race_half"] = _race_half(df["race_number"])
        df["race_bin"] = _race_bin(df["race_number"])

        ll_half = _segment_logloss(df, "race_half")
        ll_bin = _segment_logloss(df, "race_bin")
        fav = _favorite_one_row_per_race(df)
        fav["race_half"] = _race_half(fav["race_number"])
        fav["race_bin"] = _race_bin(fav["race_number"])
        fav_half = _favorite_metrics(fav, "race_half")
        fav_bin = _favorite_metrics(fav, "race_bin")
        ent = _market_entropy_per_race(df)
        ent_half = _entropy_by_half(ent)
        chi = _chi2_early_late_hit(fav)

    bets_df: pd.DataFrame | None = None
    m2_bet_type_filter = _parse_m2_bet_type_filter(args.m2_bet_type_filter)
    if m2_path is not None:
        try:
            bets_df = _load_m2_ticket_csv(m2_path, bet_type_filter=m2_bet_type_filter)
        except ValueError as e:
            print(str(e), file=sys.stderr)  # noqa: T201
            return 1
        if bets_df.empty:
            print("M2: no ticket rows after bet_type filter", file=sys.stderr)  # noqa: T201
            return 1
        bets_df["race_number"] = _race_number_from_race_id(bets_df["race_id"])
        inv_b = (bets_df["race_number"] < 1) | (bets_df["race_number"] > 18)
        if inv_b.any():
            bets_df = bets_df.loc[~inv_b].copy()
        bets_df["race_half"] = _race_half(bets_df["race_number"])
        if not args.with_grade_from_db and "grade_cd" in bets_df.columns:
            bets_df["grade_label"] = _grade_label_from_cd(bets_df["grade_cd"].astype(str))
        if "race_date" in bets_df.columns:
            bets_df["stratum_quarter"] = _calendar_quarter_label_series(bets_df["race_date"])

    grade_block: dict[str, object] = {"enabled": False}
    nk_fill_n = 0
    phase_s_artifacts: list[str] = []
    m2_phase_s_artifacts: list[str] = []

    if args.with_grade_from_db:
        id_list: list[str] = []
        if df is not None:
            id_list.extend(df["race_id"].astype(str).unique().tolist())
        if bets_df is not None:
            id_list.extend(bets_df["race_id"].astype(str).unique().tolist())
        uniq = sorted(set(id_list))
        if not uniq:
            print("no race_ids for grade fetch", file=sys.stderr)  # noqa: T201
            return 2
        try:
            rmeta = _fetch_race_grade_rows(uniq, statement_timeout_ms=args.db_statement_timeout_ms)
        except Exception as e:
            print(f"grade DB fetch failed: {e}", file=sys.stderr)  # noqa: T201
            return 2
        if rmeta.empty:
            print("grade DB fetch returned no rows", file=sys.stderr)  # noqa: T201
            return 2
        if args.fill_grade_from_netkeiba_name:
            from vanguard.analysis.netkeiba_grade_infer import (
                db_grade_letter_or_none,
                grade_ja_label_from_resolved_letter,
                resolve_grade_cd,
            )

            resolved: list[str | None] = []
            for gc, nk in zip(rmeta["grade_cd"], rmeta["race_name_netkeiba"], strict=True):
                resolved.append(resolve_grade_cd(gc, nk))
            rmeta["grade_cd_resolved"] = resolved
            rmeta["grade_label"] = [grade_ja_label_from_resolved_letter(x) for x in resolved]
            nk_fill_n = sum(
                1
                for gc, r in zip(rmeta["grade_cd"], resolved, strict=True)
                if db_grade_letter_or_none(gc) is None and r is not None
            )
        else:
            rmeta["grade_label"] = _grade_label_from_cd(rmeta["grade_cd"].fillna(""))
        keep = [
            "race_id",
            "grade_cd",
            "grade_label",
            "race_number_db",
            "course_cd",
            "race_date_db",
            "track_cd",
        ]
        if args.fill_grade_from_netkeiba_name:
            keep.append("grade_cd_resolved")
        rmeta = rmeta[[c for c in keep if c in rmeta.columns]]
        if df is not None:
            df = df.merge(rmeta, on="race_id", how="left")
        if fav is not None:
            fav = fav.merge(rmeta, on="race_id", how="left")
        if bets_df is not None:
            drop_before_m2_merge = [
                c
                for c in (
                    "grade_cd",
                    "grade_label",
                    "course_cd",
                    "race_date_db",
                    "track_cd",
                    "stratum_course_cd",
                    "stratum_quarter",
                    "stratum_surface",
                )
                if c in bets_df.columns
            ]
            if drop_before_m2_merge:
                bets_df = bets_df.drop(columns=drop_before_m2_merge)
            bets_df = bets_df.merge(rmeta, on="race_id", how="left")
            bets_df["stratum_course_cd"] = np.where(
                bets_df["course_cd"].isna(),
                "不明",
                bets_df["course_cd"].astype(str).str.strip(),
            )
            bets_df["stratum_quarter"] = _calendar_quarter_label_series(bets_df["race_date_db"])
            bets_df["stratum_surface"] = _surface_bucket_series(bets_df["track_cd"])

        if fav is not None:
            fav["stratum_course_cd"] = np.where(
                fav["course_cd"].isna(),
                "不明",
                fav["course_cd"].astype(str).str.strip(),
            )
            fav["stratum_quarter"] = _calendar_quarter_label_series(fav["race_date_db"])
            fav["stratum_surface"] = _surface_bucket_series(fav["track_cd"])

            s1_frames = [
                _stratified_early_late_chi2_rows(fav, "stratum_course_cd", grade_label="新馬"),
                _stratified_early_late_chi2_rows(fav, "stratum_quarter", grade_label="新馬"),
                _stratified_early_late_chi2_rows(fav, "stratum_surface", grade_label="新馬"),
                _stratified_early_late_chi2_rows(fav, "stratum_course_cd", grade_label=None),
                _stratified_early_late_chi2_rows(fav, "stratum_quarter", grade_label=None),
            ]
            nonempty_s1 = [x for x in s1_frames if not x.empty]
            if nonempty_s1:
                pd.concat(nonempty_s1, ignore_index=True).to_csv(
                    out_dir / "s1_favorite_chi2_stratified.csv",
                    index=False,
                )
                phase_s_artifacts.append("s1_favorite_chi2_stratified.csv")

            ct = pd.crosstab(fav["race_half"], fav["grade_label"], margins=True)
            ct.to_csv(out_dir / "c1_race_half_x_grade_n_races.csv")
            if df is not None:
                ll_g = _logloss_by_two_keys(df, "race_half", "grade_label", min_rows=200)
                ll_g.to_csv(out_dir / "c1_logloss_by_race_half_and_grade.csv", index=False)
            fav_g = _favorite_metrics_two_keys(fav, "race_half", "grade_label")
            fav_g.to_csv(out_dir / "c1_favorite_win_by_race_half_and_grade.csv", index=False)

            c2_rows = []
            for gl in sorted(fav["grade_label"].dropna().unique()):
                sub_f = fav[fav["grade_label"] == gl]
                if len(sub_f) < 80:
                    continue
                c2_rows.append({"grade_label": gl, **_chi2_early_late_hit_subset(sub_f)})
            pd.DataFrame(c2_rows).to_csv(out_dir / "c2_favorite_early_late_chi2_by_grade.csv", index=False)

            if df is not None:
                ll_c2 = []
                for gl in sorted(df["grade_label"].dropna().unique()):
                    sub = df[df["grade_label"] == gl]
                    if len(sub) < 400:
                        continue
                    for half, g in sub.groupby("race_half", sort=False):
                        y = pd.to_numeric(g["target_win"], errors="coerce")
                        pr = pd.to_numeric(g["pred_proba"], errors="coerce")
                        m = y.isin([0, 1]) & pr.notna()
                        if m.sum() < 200:
                            continue
                        yy = y.loc[m].astype(int).values
                        pp = _clip_proba(pr.loc[m].values)
                        ll_c2.append(
                            {
                                "grade_label": gl,
                                "race_half": half,
                                "n_rows": int(m.sum()),
                                "logloss": float(log_loss(yy, pp, labels=[0, 1])),
                            }
                        )
                pd.DataFrame(ll_c2).to_csv(out_dir / "c2_logloss_by_race_half_within_grade.csv", index=False)

                df_ok = df[df["grade_label"].notna()].copy()
                ll_grade_only = _segment_logloss(df_ok, "grade_label")
                ll_grade_only = ll_grade_only[ll_grade_only["n_rows"] >= 200].sort_values("logloss")
                ll_grade_only.to_csv(out_dir / "grade_m1_logloss_by_grade_label.csv", index=False)
                fav_ok = fav[fav["grade_label"].notna()].copy()
                fav_grade_only = _favorite_metrics(fav_ok, "grade_label")
                fav_grade_only = fav_grade_only[fav_grade_only["n_races"] >= 40].sort_values(
                    "hit_rate", ascending=False
                )
                fav_grade_only.to_csv(out_dir / "grade_m0_favorite_proxy_by_grade_label.csv", index=False)
                gcon = _build_grade_primary_contrasts(fav_ok, ll_grade_only)
                gpath = out_dir / "grade_primary_contrasts.json"
                gpath.write_text(json.dumps(gcon, indent=2, ensure_ascii=False), encoding="utf-8")

        label_src = df if df is not None else fav if fav is not None else bets_df
        grade_labels_present: list[str] = []
        if label_src is not None and "grade_label" in label_src.columns:
            grade_labels_present = sorted(label_src["grade_label"].dropna().unique().tolist())

        if bets_df is not None and "grade_label" in bets_df.columns:
            m2_s1_frames: list[pd.DataFrame] = []
            for col, gls in (
                ("stratum_course_cd", ("新馬", None)),
                ("stratum_quarter", ("新馬", None)),
                ("stratum_surface", ("新馬", None)),
            ):
                if col not in bets_df.columns:
                    continue
                for gl in gls:
                    m2_s1_frames.append(_stratified_early_late_chi2_bets_rows(bets_df, col, grade_label=gl))
            nonempty_m2s1 = [x for x in m2_s1_frames if not x.empty]
            if nonempty_m2s1:
                pd.concat(nonempty_m2s1, ignore_index=True).to_csv(
                    out_dir / "m2_s1_bet_hit_chi2_stratified.csv",
                    index=False,
                )
                m2_phase_s_artifacts.append("m2_s1_bet_hit_chi2_stratified.csv")

        grade_primary_artifacts: list[str] = []
        if fav is not None and df is not None:
            grade_primary_artifacts = [
                "grade_m1_logloss_by_grade_label.csv",
                "grade_m0_favorite_proxy_by_grade_label.csv",
                "grade_primary_contrasts.json",
            ]
        grade_block = {
            "enabled": True,
            "n_race_meta_rows": len(rmeta),
            "grade_labels_present": grade_labels_present,
            "fill_grade_from_netkeiba_name": bool(args.fill_grade_from_netkeiba_name),
            "netkeiba_fill_n_races": int(nk_fill_n),
            "grade_primary_lens": {
                "note": "race_half pooled; use for grade-focused questions",
                "artifacts": grade_primary_artifacts,
            },
            "phase_s_stratification": {
                "artifacts": phase_s_artifacts,
                "strata": ["stratum_course_cd", "stratum_quarter", "stratum_surface"],
                "favorite_chi2_grade_filters": ["新馬", "ALL"],
                "m2_bet_hit_chi2_artifacts": m2_phase_s_artifacts,
            },
        }
        (out_dir / "grade_block_meta.json").write_text(json.dumps(grade_block, indent=2), encoding="utf-8")

    m2_chi_global: dict[str, float | int | None] | None = None
    m2_grade_breakdown_artifacts: list[str] = []
    if bets_df is not None:
        _m2_aggregate_by_half(bets_df).to_csv(out_dir / "m2_by_race_half.csv", index=False)
        m2_chi_global = _chi2_early_late_bet_hit_global(bets_df)
        (out_dir / "m2_early_late_bet_hit_chi2.json").write_text(json.dumps(m2_chi_global, indent=2), encoding="utf-8")
        if "grade_label" in bets_df.columns:
            _m2_aggregate_by_half_and_grade(bets_df).to_csv(out_dir / "m2_by_race_half_and_grade.csv", index=False)
            gonly = _m2_aggregate_by_grade_only(bets_df)
            if not gonly.empty:
                gonly.sort_values("n_bets", ascending=False).to_csv(out_dir / "m2_by_grade_label.csv", index=False)
                m2_grade_breakdown_artifacts.append("m2_by_grade_label.csv")
            for fname, col, min_n in (
                ("m2_by_grade_and_surface.csv", "stratum_surface", 15),
                ("m2_by_grade_and_quarter.csv", "stratum_quarter", 15),
                ("m2_by_grade_and_course_cd.csv", "stratum_course_cd", 15),
            ):
                if col not in bets_df.columns:
                    continue
                gstr = _m2_aggregate_by_grade_and_stratum(bets_df, col, min_n_bets=min_n)
                if not gstr.empty:
                    gstr.sort_values(["grade_label", "n_bets"], ascending=[True, False]).to_csv(
                        out_dir / fname,
                        index=False,
                    )
                    m2_grade_breakdown_artifacts.append(fname)

    if df is not None:
        if ll_half is None or ll_bin is None or fav_half is None or fav_bin is None or ent_half is None or chi is None:
            raise RuntimeError("internal: predictions branch left M1 aggregates unset")
        ll_half.to_csv(out_dir / "logloss_by_race_half.csv", index=False)
        ll_bin.to_csv(out_dir / "logloss_by_race_bin.csv", index=False)
        fav_half.to_csv(out_dir / "favorite_win_by_race_half.csv", index=False)
        fav_bin.to_csv(out_dir / "favorite_win_by_race_bin.csv", index=False)
        ent_half.to_csv(out_dir / "mean_odds_entropy_by_race_half.csv", index=False)
        (out_dir / "favorite_early_late_chi2.json").write_text(json.dumps(chi, indent=2), encoding="utf-8")

    meta: dict[str, object] = {
        "predictions_csv": str(pred_path) if pred_path else None,
        "m2_tickets_csv": str(m2_path) if m2_path else None,
        "m2_bets_detail_csv": str(m2_path) if m2_path else None,
        "m2_bet_type_filter": sorted(m2_bet_type_filter) if m2_bet_type_filter else None,
        "n_rows": len(df) if df is not None else 0,
        "n_races": int(df["race_id"].nunique()) if df is not None else 0,
        "n_m2_bets": len(bets_df) if bets_df is not None else 0,
        "grade_from_db": grade_block,
        "m2_grade_breakdown_artifacts": m2_grade_breakdown_artifacts,
    }
    (out_dir / "run_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    out_print: dict[str, object] = {"output_dir": str(out_dir), **meta}
    if chi is not None:
        out_print["chi2_early_late_favorite"] = chi
    if m2_chi_global is not None:
        out_print["m2_early_late_bet_hit_chi2"] = m2_chi_global
    print(json.dumps(out_print, indent=2))  # noqa: T201
    return 0


def _market_entropy_per_race(df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for rid, g in df.groupby("race_id", sort=False):
        odds = pd.to_numeric(g["odds"], errors="coerce").clip(lower=0.01)
        inv = 1.0 / odds.to_numpy(dtype=float)
        s = float(inv.sum())
        if s <= 0 or not np.isfinite(s):
            continue
        p = inv / s
        p = np.clip(p, EPS, 1.0)
        h = float(-(p * np.log(p)).sum())
        rn = int(pd.to_numeric(g["race_number"], errors="coerce").iloc[0])
        rows.append({"race_id": rid, "race_number": rn, "odds_entropy": h})
    er = pd.DataFrame(rows)
    er["race_half"] = _race_half(er["race_number"])
    er["race_bin"] = _race_bin(er["race_number"])
    return er


if __name__ == "__main__":
    raise SystemExit(main())
