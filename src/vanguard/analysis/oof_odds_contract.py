"""OOF baseline の odds データ契約 (Phase E).

購入判断用 ``pre_race_odds_t6`` と決済参照用 ``settlement_odds`` を分離する。
レガシー ``odds`` 列は購入判断経路では使用禁止とする。
"""

from __future__ import annotations

from typing import Literal, TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.decision_dataset import load_pre_race_odds_snapshot_for_predictions

logger = structlog.get_logger()

SETTLEMENT_ODDS_COLUMN = "settlement_odds"
PRE_RACE_ODDS_T6_COLUMN = "pre_race_odds_t6"
PRE_RACE_POPULARITY_T6_COLUMN = "pre_race_popularity_t6"
ODDS_SNAPSHOT_KEY_COLUMN = "odds_snapshot_key"
LEGACY_ODDS_COLUMN = "odds"
LEGACY_POPULARITY_COLUMN = "popularity"

DEFAULT_T6_SNAPSHOT_KEY = "t6"
OofOddsContractMode = Literal["legacy", "t6"]

T6_OOF_REQUIRED_COLUMNS: tuple[str, ...] = (
    "race_id",
    "horse_number",
    "race_date",
    "pred_proba",
    "target_win",
    "target_show",
    PRE_RACE_ODDS_T6_COLUMN,
    PRE_RACE_POPULARITY_T6_COLUMN,
    ODDS_SNAPSHOT_KEY_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
    LEGACY_POPULARITY_COLUMN,
    "post_final_position",
    "win_payout",
    "place_payout",
)


class T6OofCoverageSummary(TypedDict):
    input_rows: int
    output_rows: int
    t6_joined_rows: int
    t6_coverage_rate: float
    dropped_missing_t6_rows: int
    snapshot_key: str


def derive_popularity_from_odds(
    df: pd.DataFrame,
    *,
    odds_column: str,
    out_column: str,
    group_column: str = "race_id",
) -> pd.DataFrame:
    """レース内でオッズ昇順の人気順 (1=本命) を付与する."""
    out = df.copy()
    odds = pd.to_numeric(out[odds_column], errors="coerce")
    ranked = odds.groupby(out[group_column], sort=False).rank(method="min", ascending=True)
    out[out_column] = ranked
    invalid = ~np.isfinite(odds) | (odds <= 0.0)
    out.loc[invalid, out_column] = np.nan
    return out


def _ensure_settlement_odds_column(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if SETTLEMENT_ODDS_COLUMN not in out.columns:
        if LEGACY_ODDS_COLUMN not in out.columns:
            msg = f"決済参照オッズ列が無い: {SETTLEMENT_ODDS_COLUMN} / {LEGACY_ODDS_COLUMN}"
            raise ValueError(msg)
        out[SETTLEMENT_ODDS_COLUMN] = pd.to_numeric(out[LEGACY_ODDS_COLUMN], errors="coerce")
    return out


def apply_t6_snapshot_to_predictions(
    predictions: pd.DataFrame,
    *,
    snapshot_df: pd.DataFrame | None = None,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    strict: bool = True,
    min_t6_coverage: float = 0.95,
) -> tuple[pd.DataFrame, T6OofCoverageSummary]:
    """predictions に t6 契約列を付与する.

    ``settlement_odds`` は元 ``odds`` (確定寄り) を保持する。
    ``pre_race_odds_t6`` は ``odds_anomaly.snapshots.t6`` 由来。
    """
    base = _ensure_settlement_odds_column(predictions)
    base["race_id"] = base["race_id"].astype(str)
    base["horse_number"] = pd.to_numeric(base["horse_number"], errors="coerce")
    base = base.dropna(subset=["horse_number"]).copy()
    base["horse_number"] = base["horse_number"].astype(int)

    if snapshot_df is None:
        snap = load_pre_race_odds_snapshot_for_predictions(
            base,
            snapshot_key=snapshot_key,
            statement_timeout_ms=statement_timeout_ms,
        )
    else:
        snap = snapshot_df.copy()
        snap["race_id"] = snap["race_id"].astype(str)
        snap["horse_number"] = pd.to_numeric(snap["horse_number"], errors="coerce").astype(int)
        if "odds_snapshot" not in snap.columns:
            msg = "snapshot_df に odds_snapshot 列が必要"
            raise ValueError(msg)

    snap = snap.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    merged = base.merge(
        snap[["race_id", "horse_number", "odds_snapshot"]],
        on=["race_id", "horse_number"],
        how="left",
    )
    t6 = pd.to_numeric(merged["odds_snapshot"], errors="coerce")
    merged[PRE_RACE_ODDS_T6_COLUMN] = t6
    merged[ODDS_SNAPSHOT_KEY_COLUMN] = snapshot_key
    merged = merged.drop(columns=["odds_snapshot"], errors="ignore")

    input_rows = len(merged)
    joined = int(np.sum(np.isfinite(t6.to_numpy(dtype=np.float64, copy=False)) & (t6 > 0.0)))
    coverage = joined / input_rows if input_rows else 0.0

    if strict and coverage < min_t6_coverage:
        msg = f"t6 カバレッジ不足: {coverage:.3f} < {min_t6_coverage:.3f} (snapshot_key={snapshot_key})"
        raise ValueError(msg)

    valid = np.isfinite(t6.to_numpy(dtype=np.float64, copy=False)) & (t6 > 0.0)
    out = merged.loc[valid].copy()
    out = derive_popularity_from_odds(
        out,
        odds_column=PRE_RACE_ODDS_T6_COLUMN,
        out_column=PRE_RACE_POPULARITY_T6_COLUMN,
    )

    if LEGACY_ODDS_COLUMN in out.columns:
        out = out.drop(columns=[LEGACY_ODDS_COLUMN])

    summary: T6OofCoverageSummary = {
        "input_rows": input_rows,
        "output_rows": len(out),
        "t6_joined_rows": joined,
        "t6_coverage_rate": coverage,
        "dropped_missing_t6_rows": input_rows - len(out),
        "snapshot_key": snapshot_key,
    }
    logger.info("t6 OOF 契約列を付与", **summary)
    return out, summary


def apply_pre_race_odds_t6_to_backtest_dataframe(
    df: pd.DataFrame,
    *,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    strict: bool = True,
    min_t6_coverage: float = 0.95,
) -> tuple[pd.DataFrame, T6OofCoverageSummary]:
    """Walk-Forward 用 base DataFrame の ``odds`` を t6 に差し替える.

    元の ``odds`` は ``settlement_odds`` に退避し、Layer1 特徴量 ``odds`` は t6 を指す。
    """
    from vanguard.analysis.data_loader import load_odds_snapshot

    if LEGACY_ODDS_COLUMN not in df.columns:
        msg = f"backtest DataFrame に {LEGACY_ODDS_COLUMN} 列が無い"
        raise ValueError(msg)
    if "race_date" not in df.columns:
        msg = "backtest DataFrame に race_date 列が必要"
        raise ValueError(msg)

    work = df.copy()
    work[SETTLEMENT_ODDS_COLUMN] = pd.to_numeric(work[LEGACY_ODDS_COLUMN], errors="coerce")
    work["race_id"] = work["race_id"].astype(str)
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce")
    work = work.dropna(subset=["horse_number"]).copy()
    work["horse_number"] = work["horse_number"].astype(int)

    race_dates = pd.to_datetime(work["race_date"], errors="coerce")
    if bool(race_dates.isna().all()):
        msg = "race_date がすべて欠損"
        raise ValueError(msg)
    start_date = str(race_dates.min().date())
    end_date = str(race_dates.max().date())

    snap = load_odds_snapshot(
        start_date=start_date,
        end_date=end_date,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
    )
    snap = snap.copy()
    snap["race_id"] = snap["race_id"].astype(str)
    snap["horse_number"] = pd.to_numeric(snap["horse_number"], errors="coerce").astype(int)
    snap = snap.drop_duplicates(subset=["race_id", "horse_number"], keep="first")

    merged = work.merge(
        snap[["race_id", "horse_number", "odds_snapshot"]],
        on=["race_id", "horse_number"],
        how="left",
    )
    t6 = pd.to_numeric(merged["odds_snapshot"], errors="coerce")
    input_rows = len(merged)
    joined = int(np.sum(np.isfinite(t6.to_numpy(dtype=np.float64, copy=False)) & (t6 > 0.0)))
    coverage = joined / input_rows if input_rows else 0.0
    if strict and coverage < min_t6_coverage:
        msg = f"t6 カバレッジ不足: {coverage:.3f} < {min_t6_coverage:.3f} (snapshot_key={snapshot_key})"
        raise ValueError(msg)

    valid = np.isfinite(t6.to_numpy(dtype=np.float64, copy=False)) & (t6 > 0.0)
    out = merged.loc[valid].copy()
    out[PRE_RACE_ODDS_T6_COLUMN] = t6.loc[valid]
    out[ODDS_SNAPSHOT_KEY_COLUMN] = snapshot_key
    out[LEGACY_ODDS_COLUMN] = out[PRE_RACE_ODDS_T6_COLUMN]
    out = derive_popularity_from_odds(
        out,
        odds_column=LEGACY_ODDS_COLUMN,
        out_column=LEGACY_POPULARITY_COLUMN,
    )
    out = out.drop(columns=["odds_snapshot"], errors="ignore")

    summary: T6OofCoverageSummary = {
        "input_rows": input_rows,
        "output_rows": len(out),
        "t6_joined_rows": joined,
        "t6_coverage_rate": coverage,
        "dropped_missing_t6_rows": input_rows - len(out),
        "snapshot_key": snapshot_key,
    }
    logger.info("Layer1 用 backtest odds を t6 に差し替え", **summary)
    return out, summary


def finalize_layer1_t6_oof_predictions(
    predictions: pd.DataFrame,
    *,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    strict: bool = True,
    min_t6_coverage: float = 0.95,
) -> tuple[pd.DataFrame, T6OofCoverageSummary]:
    """Layer1 t6 WF 出力 (``odds``=発走前 t6) を t6 OOF 契約形式に変換する.

    ``apply_t6_snapshot_to_predictions`` とは異なり、入力 ``odds`` を
    ``pre_race_odds_t6`` として扱い、決済参照は DB から取得する。
    """
    from vanguard.analysis.data_loader import load_settlement_odds_for_race_ids

    if LEGACY_ODDS_COLUMN not in predictions.columns:
        msg = f"Layer1 t6 OOF に {LEGACY_ODDS_COLUMN} 列が必要"
        raise ValueError(msg)

    work = predictions.copy()
    work["race_id"] = work["race_id"].astype(str)
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce")
    work = work.dropna(subset=["horse_number"]).copy()
    work["horse_number"] = work["horse_number"].astype(int)

    pre = pd.to_numeric(work[LEGACY_ODDS_COLUMN], errors="coerce")
    input_rows = len(work)
    pre_vals = pre.to_numpy(dtype=np.float64, copy=False)
    joined = int(np.sum(np.isfinite(pre_vals) & (pre_vals > 0.0)))
    coverage = joined / input_rows if input_rows else 0.0
    if strict and coverage < min_t6_coverage:
        msg = f"t6 pred カバレッジ不足: {coverage:.3f} < {min_t6_coverage:.3f}"
        raise ValueError(msg)

    race_ids = sorted(work["race_id"].unique().tolist())
    settlement_df = load_settlement_odds_for_race_ids(
        race_ids,
        statement_timeout_ms=statement_timeout_ms,
    )
    if settlement_df.empty:
        msg = "決済参照 odds が DB から取得できない"
        raise ValueError(msg)

    merged = work.merge(settlement_df, on=["race_id", "horse_number"], how="left")
    pre_merged = pd.to_numeric(merged[LEGACY_ODDS_COLUMN], errors="coerce")
    valid_pre = np.isfinite(pre_merged.to_numpy(dtype=np.float64, copy=False)) & (
        pre_merged.to_numpy(dtype=np.float64, copy=False) > 0.0
    )
    merged[PRE_RACE_ODDS_T6_COLUMN] = pre_merged
    merged[ODDS_SNAPSHOT_KEY_COLUMN] = snapshot_key
    merged = derive_popularity_from_odds(
        merged,
        odds_column=PRE_RACE_ODDS_T6_COLUMN,
        out_column=PRE_RACE_POPULARITY_T6_COLUMN,
    )
    merged[LEGACY_POPULARITY_COLUMN] = merged[PRE_RACE_POPULARITY_T6_COLUMN]

    out = merged.loc[valid_pre].copy()
    out = out.drop(columns=[LEGACY_ODDS_COLUMN])
    dropped = input_rows - len(out)

    summary: T6OofCoverageSummary = {
        "input_rows": input_rows,
        "output_rows": len(out),
        "t6_joined_rows": joined,
        "t6_coverage_rate": coverage,
        "dropped_missing_t6_rows": dropped,
        "snapshot_key": snapshot_key,
    }
    logger.info("Layer1 t6 OOF 契約列を確定", **summary)
    validate_t6_oof_contract(out)
    return out, summary


def validate_t6_oof_contract(df: pd.DataFrame, *, path_label: str = "") -> None:
    """t6 OOF CSV が購入判断契約を満たすか検証する."""
    missing = [col for col in T6_OOF_REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        msg = f"t6 OOF 必須列が不足{path_label}: {missing}"
        raise ValueError(msg)
    if LEGACY_ODDS_COLUMN in df.columns:
        msg = f"レガシー {LEGACY_ODDS_COLUMN} 列は t6 OOF に含めないこと{path_label}"
        raise ValueError(msg)

    pre = pd.to_numeric(df[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    settle = pd.to_numeric(df[SETTLEMENT_ODDS_COLUMN], errors="coerce")
    if not bool((pre > 0).all()):
        msg = f"{PRE_RACE_ODDS_T6_COLUMN} に非正値または欠損がある{path_label}"
        raise ValueError(msg)

    # 購入判断列が決済列と完全一致している場合は確定オッズ誤用の疑い
    aligned = np.isclose(pre.to_numpy(dtype=np.float64), settle.to_numpy(dtype=np.float64), rtol=0.0, atol=1e-9)
    match_rate = float(np.mean(aligned)) if len(aligned) else 0.0
    if match_rate >= 0.999:
        msg = (
            f"{PRE_RACE_ODDS_T6_COLUMN} が {SETTLEMENT_ODDS_COLUMN} と完全一致"
            f" (rate={match_rate:.4f}) — t6 差し替え未実施の疑い{path_label}"
        )
        raise ValueError(msg)


def resolve_purchase_odds_column(columns: pd.Index, *, contract: OofOddsContractMode) -> str:
    """購入判断に使うオッズ列名を返す."""
    if contract == "t6":
        if PRE_RACE_ODDS_T6_COLUMN not in columns:
            msg = f"t6 契約では {PRE_RACE_ODDS_T6_COLUMN} が必須"
            raise ValueError(msg)
        return PRE_RACE_ODDS_T6_COLUMN
    if LEGACY_ODDS_COLUMN not in columns:
        msg = f"legacy 契約では {LEGACY_ODDS_COLUMN} が必須"
        raise ValueError(msg)
    return LEGACY_ODDS_COLUMN


def resolve_purchase_popularity_column(columns: pd.Index, *, contract: OofOddsContractMode) -> str | None:
    if contract == "t6" and PRE_RACE_POPULARITY_T6_COLUMN in columns:
        return PRE_RACE_POPULARITY_T6_COLUMN
    if LEGACY_POPULARITY_COLUMN in columns:
        return LEGACY_POPULARITY_COLUMN
    return None


def select_t6_oof_output_columns(df: pd.DataFrame) -> pd.DataFrame:
    """凍結 CSV 用に列順を固定する."""
    validate_t6_oof_contract(df)
    return df[list(T6_OOF_REQUIRED_COLUMNS)].copy()


class T6OddsSourceManifest(TypedDict):
    """t6 契約 BT パイプラインが参照する odds 列の宣言的メタデータ."""

    purchase_odds_source: str
    settlement_odds_source: str
    legacy_odds_fallback_used: bool
    filter_odds_source: str
    ev_band_filter_source: str
    eri_source: str
    purchase_odds_column: str
    settlement_odds_column: str
    purchase_odds_loader: str
    settlement_path: str
    v31_filter_implied_odds_source: str


def build_t6_odds_source_manifest(*, legacy_odds_fallback_used: bool = False) -> T6OddsSourceManifest:
    """Phase E t6 経路の odds 参照宣言を返す (監査証跡用)."""
    purchase = PRE_RACE_ODDS_T6_COLUMN
    return {
        "purchase_odds_source": purchase,
        "settlement_odds_source": SETTLEMENT_ODDS_COLUMN,
        "legacy_odds_fallback_used": legacy_odds_fallback_used,
        "filter_odds_source": purchase,
        "ev_band_filter_source": purchase,
        "eri_source": purchase,
        "purchase_odds_column": purchase,
        "settlement_odds_column": SETTLEMENT_ODDS_COLUMN,
        "purchase_odds_loader": ("vanguard.analysis.performance_dashboard_preset_backtest_milp._load_oof_predictions"),
        "settlement_path": (
            "vanguard.analysis.single_race_backtest_settlement (win_payout / place_payout / payout supplement)"
        ),
        "v31_filter_implied_odds_source": (
            "vanguard.analysis.standard_v3_ablation._implied_odds (ticket.confidence / ERI from _purchase_odds runners)"
        ),
    }
