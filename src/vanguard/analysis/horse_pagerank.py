"""競走馬対戦ネットワークの PageRank 特徴量生成.

AlphaImpact 型の「負けた馬 → 勝った馬」有向エッジから馬強度スコアを算出する。
発走前時点(当該レース成績を含まない)の as-of スナップショットのみを特徴に使う。
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import scipy.sparse as sp
import structlog

from vanguard.analysis.pandas_datetime import as_normalized_timestamp

logger = structlog.get_logger()

FINISH_HISTORY_COLUMNS: tuple[str, ...] = (
    "race_id",
    "race_date",
    "horse_cd",
    "post_final_position",
)

DEFAULT_DAMPING = 0.85
DEFAULT_MAX_ITER = 100
DEFAULT_TOL = 1e-6

HORSE_PAGERANK_RAW_COLUMN = "horse_pagerank_raw"
HORSE_PAGERANK_LOG1P_COLUMN = "horse_pagerank_log1p"
HORSE_PAGERANK_FEATURE_COLUMNS: tuple[str, ...] = (
    HORSE_PAGERANK_RAW_COLUMN,
    HORSE_PAGERANK_LOG1P_COLUMN,
)


def _validate_finish_history(df: pd.DataFrame) -> None:
    missing = [col for col in FINISH_HISTORY_COLUMNS if col not in df.columns]
    if missing:
        msg = f"finish history に必須列が無い: {missing}"
        raise ValueError(msg)


def build_loss_edges(
    finishes: pd.DataFrame,
    *,
    race_id_col: str = "race_id",
    horse_cd_col: str = "horse_cd",
    position_col: str = "post_final_position",
) -> list[tuple[str, str]]:
    """同レース着順から負けエッジ (loser -> winner) を列挙する.

    Args:
        finishes: 確定着順を含む DataFrame。
        race_id_col: レース ID 列名。
        horse_cd_col: 馬 ID 列名。
        position_col: 確定着順列名。

    Returns:
        (loser_horse_cd, winner_horse_cd) のリスト。
    """
    edges: list[tuple[str, str]] = []
    grouped = finishes.groupby(race_id_col, sort=False)
    for _, race_df in grouped:
        valid = race_df[[horse_cd_col, position_col]].dropna(subset=[position_col]).copy()
        valid[position_col] = pd.to_numeric(valid[position_col], errors="coerce")
        valid = valid[valid[position_col] > 0]
        if len(valid) < 2:
            continue
        horses = valid[horse_cd_col].astype(str).tolist()
        positions = valid[position_col].astype(int).tolist()
        for idx_i, pos_i in enumerate(positions):
            for idx_j, pos_j in enumerate(positions):
                if idx_i == idx_j:
                    continue
                if pos_i > pos_j:
                    edges.append((horses[idx_i], horses[idx_j]))
    return edges


def compute_pagerank_scores(
    edges: Sequence[tuple[str, str]],
    *,
    horse_ids: Iterable[str] | None = None,
    damping: float = DEFAULT_DAMPING,
    max_iter: int = DEFAULT_MAX_ITER,
    tol: float = DEFAULT_TOL,
) -> dict[str, float]:
    """有向エッジから PageRank スコアを計算する.

    Args:
        edges: (loser, winner) の有向エッジ列。
        horse_ids: ノード集合。省略時は edges から推定する。
        damping: ダンピング係数 d。
        max_iter: 最大反復回数。
        tol: 収束判定閾値(L1 ノルム).

    Returns:
        horse_cd -> PageRank スコア(和 ≈ 1).
    """
    if not 0.0 < damping < 1.0:
        msg = f"damping は 0 より大きく 1 未満が必要: {damping}"
        raise ValueError(msg)

    node_set: set[str] = set(horse_ids) if horse_ids is not None else set()
    for loser, winner in edges:
        node_set.add(loser)
        node_set.add(winner)
    if not node_set:
        return {}

    ordered_nodes = sorted(node_set)
    index_of = {node: idx for idx, node in enumerate(ordered_nodes)}
    n_nodes = len(ordered_nodes)

    outdegree = np.zeros(n_nodes, dtype=np.float64)
    rows: list[int] = []
    cols: list[int] = []
    for loser, winner in edges:
        src = index_of[loser]
        dst = index_of[winner]
        rows.append(src)
        cols.append(dst)
        outdegree[src] += 1.0

    if rows:
        data = np.ones(len(rows), dtype=np.float64)
        transition = sp.csr_matrix((data, (rows, cols)), shape=(n_nodes, n_nodes))
        for src in range(n_nodes):
            deg = outdegree[src]
            if deg > 0:
                start = transition.indptr[src]
                end = transition.indptr[src + 1]
                transition.data[start:end] /= deg
    else:
        transition = sp.csr_matrix((n_nodes, n_nodes), dtype=np.float64)

    rank = np.full(n_nodes, 1.0 / n_nodes, dtype=np.float64)
    teleport = (1.0 - damping) / n_nodes
    dangling_mask = outdegree == 0.0

    for _ in range(max_iter):
        dangling_mass = float(rank[dangling_mask].sum()) if dangling_mask.any() else 0.0
        incoming = transition.T @ rank
        new_rank = teleport + damping * incoming + damping * dangling_mass / n_nodes
        delta = float(np.abs(new_rank - rank).sum())
        rank = new_rank
        if delta < tol:
            break

    return {ordered_nodes[i]: float(rank[i]) for i in range(n_nodes)}


def filter_finishes_before(
    finishes: pd.DataFrame,
    as_of_date: date | pd.Timestamp | str,
    *,
    race_date_col: str = "race_date",
) -> pd.DataFrame:
    """as_of_date より前の確定レース行のみを返す."""
    as_of_ts = as_normalized_timestamp(as_of_date)
    dates = pd.to_datetime(finishes[race_date_col], errors="coerce").dt.normalize()
    return finishes.loc[dates < as_of_ts].copy()


def build_pagerank_snapshot(
    finishes: pd.DataFrame,
    as_of_date: date | pd.Timestamp | str,
    *,
    race_date_col: str = "race_date",
    damping: float = DEFAULT_DAMPING,
    max_iter: int = DEFAULT_MAX_ITER,
    tol: float = DEFAULT_TOL,
) -> pd.Series:
    """as_of_date より前の成績のみで PageRank スナップショットを構築する.

    Returns:
        index=horse_cd, values=PageRank(未接続ノードはスナップショット平均).
    """
    _validate_finish_history(finishes)
    hist = filter_finishes_before(finishes, as_of_date, race_date_col=race_date_col)
    if hist.empty:
        return pd.Series(dtype=float, name="horse_pagerank_raw")

    horse_ids = hist["horse_cd"].astype(str).unique().tolist()
    edges = build_loss_edges(hist)
    scores = compute_pagerank_scores(
        edges,
        horse_ids=horse_ids,
        damping=damping,
        max_iter=max_iter,
        tol=tol,
    )
    if not scores:
        return pd.Series(dtype=float, name="horse_pagerank_raw")

    series = pd.Series(scores, dtype=float, name="horse_pagerank_raw")
    fill_value = float(series.mean()) if len(series) else 0.0
    for horse_cd in horse_ids:
        if horse_cd not in series.index:
            series.loc[horse_cd] = fill_value
    return series.sort_index()


def attach_horse_pagerank_features(
    df: pd.DataFrame,
    history_df: pd.DataFrame,
    *,
    race_date_col: str = "race_date",
    horse_cd_col: str = "horse_cd",
    raw_col: str = HORSE_PAGERANK_RAW_COLUMN,
    log_col: str = HORSE_PAGERANK_LOG1P_COLUMN,
    damping: float = DEFAULT_DAMPING,
    max_iter: int = DEFAULT_MAX_ITER,
    tol: float = DEFAULT_TOL,
) -> pd.DataFrame:
    """各行に as-of PageRank 特徴(生値 · log1p)を付与する.

    各行の race_date より前の history_df のみで日次スナップショットを構築する(T-1).
    """
    if horse_cd_col not in df.columns or race_date_col not in df.columns:
        msg = f"df に {horse_cd_col} / {race_date_col} が必要"
        raise ValueError(msg)
    _validate_finish_history(history_df)

    out = df.copy()
    unique_dates = sorted(pd.to_datetime(out[race_date_col], errors="coerce").dt.normalize().unique())
    snapshot_by_date: dict[pd.Timestamp, pd.Series] = {}
    for as_of in unique_dates:
        if pd.isna(as_of):
            continue
        snapshot_by_date[as_of] = build_pagerank_snapshot(
            history_df,
            as_of,
            race_date_col=race_date_col,
            damping=damping,
            max_iter=max_iter,
            tol=tol,
        )

    raw_values: list[float] = []
    log_values: list[float] = []
    row_dates = pd.to_datetime(out[race_date_col], errors="coerce").dt.normalize()
    for row_date, horse_cd in zip(row_dates, out[horse_cd_col].astype(str), strict=True):
        snapshot = snapshot_by_date.get(row_date, pd.Series(dtype=float))
        raw = 0.0 if snapshot.empty else float(snapshot.get(horse_cd, float(snapshot.mean())))
        raw_values.append(raw)
        log_values.append(float(np.log1p(raw)))

    out[raw_col] = raw_values
    out[log_col] = log_values
    logger.info(
        "PageRank 特徴を付与",
        n_rows=len(out),
        n_snapshots=len(snapshot_by_date),
        damping=damping,
    )
    return out


def pagerank_snapshot_to_dict(snapshot: pd.Series) -> Mapping[str, Any]:
    """スナップショット Series を JSON 化可能 dict に変換する(テスト・artifact 用)."""
    return {str(k): float(v) for k, v in snapshot.items()}
