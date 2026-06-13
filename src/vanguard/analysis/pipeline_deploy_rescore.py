"""predictions_meta.csv にデプロイ済み Stage1 再スコア列を付与する (DL-C1)."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd
import structlog

from vanguard.services.inference_engine import RealtimeMlEngineResult, predict_race

logger = structlog.get_logger()

DEPLOY_PROBA_COLUMN = "pred_proba_deploy"
_DEPLOY_META_FILENAME = "predictions_meta_deploy.csv"
_WEEKLY_USE_DEPLOY_PROBA_ENV_KEY = "VANGUARD_WEEKLY_USE_DEPLOY_PROBA"
_MERGE_KEYS = ("race_id", "horse_number")

Stage1RacePredictor = Callable[[str], RealtimeMlEngineResult]


@dataclass(frozen=True, slots=True)
class RescoreFailureRow:
    """再スコア失敗レース."""

    race_id: str
    failure_code: str | None
    failure_message: str | None


@dataclass(frozen=True, slots=True)
class RescoreSummary:
    """再スコア実行サマリ."""

    input_rows: int
    n_races_requested: int
    n_races_scored: int
    n_races_skipped_resume: int
    n_races_failed: int
    n_rows_with_deploy: int
    failures: tuple[RescoreFailureRow, ...]


def _normalize_input_frame(df: pd.DataFrame) -> pd.DataFrame:
    missing = [col for col in _MERGE_KEYS if col not in df.columns]
    if missing:
        msg = f"入力 CSV に必須列が不足: {missing}"
        raise ValueError(msg)
    out = df.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce")
    if out["horse_number"].isna().any():
        msg = "horse_number に数値化できない行がある"
        raise ValueError(msg)
    out["horse_number"] = out["horse_number"].astype(int)
    return out


def _race_ids_to_score(
    df: pd.DataFrame,
    *,
    max_races: int | None,
    resume: bool,
    existing_deploy: pd.Series | None,
) -> tuple[list[str], int]:
    race_ids = df["race_id"].drop_duplicates().tolist()
    if max_races is not None:
        race_ids = race_ids[: max(0, max_races)]

    if not resume or existing_deploy is None:
        return race_ids, 0

    skipped = 0
    remaining: list[str] = []
    for race_id in race_ids:
        mask = df["race_id"] == race_id
        deploy_slice = existing_deploy.loc[mask]
        if len(deploy_slice) > 0 and deploy_slice.notna().all():
            skipped += 1
            continue
        remaining.append(race_id)
    return remaining, skipped


def _predictions_to_frame(
    race_id: str,
    predictions: list[tuple[int, float]],
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": [race_id] * len(predictions),
            "horse_number": [int(hn) for hn, _ in predictions],
            DEPLOY_PROBA_COLUMN: [float(p) for _, p in predictions],
        }
    )


def rescore_predictions_meta_dataframe(
    df: pd.DataFrame,
    *,
    predict_fn: Stage1RacePredictor = predict_race,
    max_races: int | None = None,
    resume: bool = False,
    existing_deploy: pd.Series | None = None,
) -> tuple[pd.DataFrame, RescoreSummary]:
    """入力 DataFrame に ``pred_proba_deploy`` 列を付与する.

    Args:
        df: ``predictions_meta.csv`` 相当の DataFrame。
        predict_fn: 1 レース Stage1 推論. 既定は ``inference_engine.predict_race``.
        max_races: 再スコアする最大レース数, 先頭順. None で全件.
        resume: True のとき既存 deploy 列が全馬埋まっているレースはスキップする.
        existing_deploy: resume 時の既存 deploy 列. 出力 CSV 読込用.

    Returns:
        deploy 列付き DataFrame と実行サマリ。
    """
    normalized = _normalize_input_frame(df)
    race_ids, skipped_resume = _race_ids_to_score(
        normalized,
        max_races=max_races,
        resume=resume,
        existing_deploy=existing_deploy,
    )

    if DEPLOY_PROBA_COLUMN in normalized.columns:
        out = normalized.copy()
    elif existing_deploy is not None and len(existing_deploy) == len(normalized):
        out = normalized.copy()
        out[DEPLOY_PROBA_COLUMN] = existing_deploy.to_numpy()
    else:
        out = normalized.copy()
        out[DEPLOY_PROBA_COLUMN] = pd.NA

    failures: list[RescoreFailureRow] = []
    scored_races = 0
    deploy_frames: list[pd.DataFrame] = []

    for race_id in race_ids:
        outcome = predict_fn(race_id)
        if outcome.predictions is None or not outcome.predictions:
            failures.append(
                RescoreFailureRow(
                    race_id=race_id,
                    failure_code=outcome.failure_code,
                    failure_message=outcome.failure_message,
                )
            )
            logger.warning(
                "デプロイ再スコア失敗",
                race_id=race_id,
                failure_code=outcome.failure_code,
                failure_message=outcome.failure_message,
            )
            continue

        deploy_frames.append(_predictions_to_frame(race_id, outcome.predictions))
        scored_races += 1

    if deploy_frames:
        deploy_df = pd.concat(deploy_frames, ignore_index=True)
        merged = out.drop(columns=[DEPLOY_PROBA_COLUMN], errors="ignore").merge(
            deploy_df,
            on=list(_MERGE_KEYS),
            how="left",
            suffixes=("", "_new"),
        )
        if f"{DEPLOY_PROBA_COLUMN}_new" in merged.columns:
            if DEPLOY_PROBA_COLUMN in merged.columns:
                merged[DEPLOY_PROBA_COLUMN] = merged[f"{DEPLOY_PROBA_COLUMN}_new"].combine_first(
                    merged[DEPLOY_PROBA_COLUMN]
                )
            else:
                merged[DEPLOY_PROBA_COLUMN] = merged[f"{DEPLOY_PROBA_COLUMN}_new"]
            merged = merged.drop(columns=[f"{DEPLOY_PROBA_COLUMN}_new"])
        out = merged

    n_rows_with_deploy = int(out[DEPLOY_PROBA_COLUMN].notna().sum()) if DEPLOY_PROBA_COLUMN in out.columns else 0
    summary = RescoreSummary(
        input_rows=len(out),
        n_races_requested=len(race_ids),
        n_races_scored=scored_races,
        n_races_skipped_resume=skipped_resume,
        n_races_failed=len(failures),
        n_rows_with_deploy=n_rows_with_deploy,
        failures=tuple(failures),
    )
    logger.info(
        "デプロイ再スコア完了",
        input_rows=summary.input_rows,
        n_races_requested=summary.n_races_requested,
        n_races_scored=summary.n_races_scored,
        n_races_skipped_resume=summary.n_races_skipped_resume,
        n_races_failed=summary.n_races_failed,
        n_rows_with_deploy=summary.n_rows_with_deploy,
    )
    return out, summary


def weekly_use_deploy_proba_enabled() -> bool:
    """DL-C1 Phase 5: 週次 sim / live gate の Stage1 正本に deploy 列を使うか."""
    raw = os.getenv(_WEEKLY_USE_DEPLOY_PROBA_ENV_KEY, "1")
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def attach_deploy_column_from_sibling(loaded: pd.DataFrame, csv_path: Path) -> pd.DataFrame:
    """同一 Run 配下の ``predictions_meta_deploy.csv`` から deploy 列を left merge する."""
    if DEPLOY_PROBA_COLUMN in loaded.columns:
        return loaded

    deploy_path = csv_path.parent / _DEPLOY_META_FILENAME
    if deploy_path == csv_path or not deploy_path.is_file():
        return loaded

    header_cols = pd.read_csv(deploy_path, nrows=0).columns.tolist()
    if DEPLOY_PROBA_COLUMN not in header_cols:
        return loaded

    base = loaded.copy()
    base["race_id"] = base["race_id"].astype(str)
    deploy_slice = pd.read_csv(
        deploy_path,
        usecols=["race_id", "horse_number", DEPLOY_PROBA_COLUMN],
    )
    deploy_slice["race_id"] = deploy_slice["race_id"].astype(str)
    deploy_slice["horse_number"] = pd.to_numeric(deploy_slice["horse_number"], errors="coerce")
    merged = base.merge(
        deploy_slice,
        on=list(_MERGE_KEYS),
        how="left",
    )
    logger.info(
        "deploy 列を sibling CSV からマージ",
        base_path=str(csv_path),
        deploy_path=str(deploy_path),
    )
    return merged


def pipeline_stage1_scores_for_race_rows(
    race_rows: pd.DataFrame,
    *,
    prefer_deploy: bool,
) -> pd.Series:
    """レース行から Stage1 生スコア列を返す. deploy 欠損時は ``pred_proba`` にフォールバック."""
    oof = race_rows["pred_proba"].astype(float)
    if not prefer_deploy or DEPLOY_PROBA_COLUMN not in race_rows.columns:
        return oof

    deploy = pd.to_numeric(race_rows[DEPLOY_PROBA_COLUMN], errors="coerce")
    fallback_mask = deploy.isna()
    if fallback_mask.any():
        logger.warning(
            "pred_proba_deploy 欠損行を pred_proba にフォールバック",
            n_rows=int(fallback_mask.sum()),
        )
    return deploy.where(deploy.notna(), oof).astype(float)


def apply_weekly_stage1_proba_to_dataframe(df: pd.DataFrame, *, meta_csv_path: Path) -> pd.DataFrame:
    """週次 sim 入力向けに ``pred_proba`` を deploy 優先の effective Stage1 に置換する."""
    if not weekly_use_deploy_proba_enabled():
        return df
    if "pred_proba" not in df.columns:
        return df

    enriched = attach_deploy_column_from_sibling(df, meta_csv_path)
    if DEPLOY_PROBA_COLUMN not in enriched.columns:
        logger.warning(
            "週次 deploy 正本が有効だが deploy 列が無い",
            path=str(meta_csv_path),
        )
        return df

    out = enriched.copy()
    out["pred_proba"] = pipeline_stage1_scores_for_race_rows(out, prefer_deploy=True)
    return out


def failures_to_jsonable(failures: tuple[RescoreFailureRow, ...]) -> list[dict[str, object]]:
    """失敗行を JSON シリアライズ可能な dict リストに変換する."""
    return [asdict(row) for row in failures]
