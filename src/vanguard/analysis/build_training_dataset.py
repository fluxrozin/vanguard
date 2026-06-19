"""長期学習向け v0 データセット構築 CLI.

2000年以降の長期データを学習母集団として活用しつつ、
採用判定用の近年窓を分離した2レーンデータセットを生成する。
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import structlog
from pydantic import BaseModel, Field, field_validator

from vanguard.analysis.data_loader import build_backtest_dataframe, load_odds_t30_snapshot
from vanguard.analysis.pandas_datetime import as_normalized_timestamp

logger = structlog.get_logger()

_CONTRACT_COLUMNS = [
    "race_id",
    "horse_number",
    "race_date",
    "target_win",
    "course_cd",
    "track_cd",
    "distance",
    "starter_count",
    "month",
    "odds_t30",
    "implied_prob",
    "odds_rank_t30",
    "pred_proba",
    "pred_rank",
    "base_pred_proba_rank",
    "confidence_gap",
    "base_ev",
    "race_confidence_gap_max",
    "race_implied_prob_std",
    "race_odds_cv",
    "is_t30_proxy",
]

_PLACEHOLDER_COLUMNS = [
    "pred_proba",
    "pred_rank",
    "base_pred_proba_rank",
    "confidence_gap",
    "base_ev",
    "race_confidence_gap_max",
    "race_implied_prob_std",
    "race_odds_cv",
]


class RunConfig(BaseModel):
    output_dir: str = "artifacts/training_dataset_v0"
    chunk_months: int = Field(default=12, ge=1, le=120)
    statement_timeout_ms: int = 300000
    assertion_mode: str = Field(default="warn", pattern="^(warn|raise)$")
    parquet_engine: Literal["auto", "pyarrow", "fastparquet"] = "pyarrow"
    exclude_t30_proxy_rows: bool = Field(
        default=True,
        description="T-30 欠損を確定オッズで補完した行 (is_t30_proxy=True) を feature_v0 / train_long から除外する",
    )

    @field_validator("exclude_t30_proxy_rows")
    @classmethod
    def _reject_confirmed_odds_proxy_inclusion(cls, value: bool) -> bool:
        if not value:
            msg = (
                "exclude_t30_proxy_rows=False は確定オッズ proxy 混入リスクがあるため禁止である。"
                "研究用途でも別経路を用いること"
            )
            raise ValueError(msg)
        return value


class PeriodConfig(BaseModel):
    data_start: str
    data_end: str
    train_long_start: str
    train_long_end: str
    gate_recent_start: str
    gate_recent_end: str


class AssertionConfig(BaseModel):
    min_train_rows: int = 10000
    min_gate_rows: int = 1000
    min_t30_coverage_rate: float = 0.15
    max_feature_missing_rate: float = 0.20


class BuildDatasetConfig(BaseModel):
    run: RunConfig = Field(default_factory=RunConfig)
    period: PeriodConfig
    assertions: AssertionConfig = Field(default_factory=AssertionConfig)


@dataclass
class BuildMeta:
    rows_raw: int
    rows_validated: int
    rows_with_t30: int
    rows_with_proxy_odds: int
    rows_feature_v0: int
    rows_train_long: int
    rows_gate_recent: int
    t30_coverage_rate_raw: float
    effective_odds_coverage_rate: float
    feature_missing_rate: float
    assertion_mode: str
    assertion_violations: list[str]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="長期学習向け v0 データセットを構築する")
    parser.add_argument("--config", required=True, help="設定TOMLパス")
    return parser.parse_args()


def _load_config(path: Path) -> BuildDatasetConfig:
    import tomllib

    cfg = tomllib.loads(path.read_text(encoding="utf-8"))
    return BuildDatasetConfig.model_validate(cfg)


def _iter_month_chunks(start_s: str, end_s: str, chunk_months: int) -> list[tuple[str, str]]:
    start = as_normalized_timestamp(start_s)
    end = as_normalized_timestamp(end_s)
    if end < start:
        raise ValueError("period.data_end は period.data_start 以降であること")

    chunks: list[tuple[str, str]] = []
    cur = start
    while cur <= end:
        chunk_end = (cur + pd.offsets.DateOffset(months=chunk_months)) - pd.Timedelta(days=1)
        if chunk_end > end:
            chunk_end = end
        chunks.append((str(cur.date()), str(chunk_end.date())))
        cur = chunk_end + pd.Timedelta(days=1)
    return chunks


def _load_chunk(start_date: str, end_date: str, *, statement_timeout_ms: int) -> pd.DataFrame:
    base_df = build_backtest_dataframe(
        start_date=start_date,
        end_date=end_date,
        include_previous_features=False,
        include_optional_joins=False,
        include_discourse_features=False,
        include_structured_comment_features=False,
        include_expanded_stats=False,
        include_bloodline_features=False,
        include_course_features=False,
        statement_timeout_ms=statement_timeout_ms,
    )
    keep_cols = [
        "race_id",
        "horse_number",
        "race_date",
        "course_cd",
        "track_cd",
        "distance",
        "starter_count",
        "odds",
        "post_final_position",
    ]
    out = base_df[keep_cols].copy()

    t30_df = load_odds_t30_snapshot(
        start_date=start_date,
        end_date=end_date,
        statement_timeout_ms=statement_timeout_ms,
    )[["race_id", "horse_number", "odds_t30"]].copy()
    t30_df["race_id"] = t30_df["race_id"].astype(str)
    t30_df["horse_number"] = pd.to_numeric(t30_df["horse_number"], errors="coerce").astype("Int64")
    t30_df = t30_df.dropna(subset=["horse_number"]).copy()
    t30_df["horse_number"] = t30_df["horse_number"].astype(int)
    t30_df["odds_t30"] = pd.to_numeric(t30_df["odds_t30"], errors="coerce")

    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)

    return out.merge(t30_df, on=["race_id", "horse_number"], how="left")


def _downcast_frame(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_integer_dtype(out[col]):
            out[col] = pd.to_numeric(out[col], downcast="integer")
        elif pd.api.types.is_float_dtype(out[col]):
            out[col] = pd.to_numeric(out[col], downcast="float")
        elif pd.api.types.is_object_dtype(out[col]):
            nunique = out[col].nunique(dropna=True)
            if 0 < nunique <= 100:
                out[col] = out[col].astype("category")
    return out


def _apply_assertions(
    *,
    cfg: BuildDatasetConfig,
    rows_train_long: int,
    rows_gate_recent: int,
    t30_coverage_rate_raw: float,
    feature_missing_rate: float,
) -> list[str]:
    violations: list[str] = []
    a = cfg.assertions
    if rows_train_long < a.min_train_rows:
        violations.append(f"train_long rows不足: {rows_train_long} < {a.min_train_rows}")
    if rows_gate_recent < a.min_gate_rows:
        violations.append(f"gate_recent rows不足: {rows_gate_recent} < {a.min_gate_rows}")
    if t30_coverage_rate_raw < a.min_t30_coverage_rate:
        violations.append(f"T-30 カバレッジ不足: {t30_coverage_rate_raw:.3f} < {a.min_t30_coverage_rate:.3f}")
    if feature_missing_rate > a.max_feature_missing_rate:
        violations.append(f"特徴量欠損率過大: {feature_missing_rate:.3f} > {a.max_feature_missing_rate:.3f}")

    if violations and cfg.run.assertion_mode == "raise":
        msg = " / ".join(violations)
        raise ValueError(msg)
    for v in violations:
        logger.warning("データ契約アサーション警告", violation=v)
    return violations


def _between(df: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    s = as_normalized_timestamp(start)
    e = as_normalized_timestamp(end)
    race_date = pd.to_datetime(df["race_date"], errors="coerce").dt.normalize()
    return df[(race_date >= s) & (race_date <= e)].copy()


def build_dataset(cfg: BuildDatasetConfig, *, output_root: Path) -> BuildMeta:
    chunks = _iter_month_chunks(cfg.period.data_start, cfg.period.data_end, cfg.run.chunk_months)
    chunk_frames: list[pd.DataFrame] = []
    for start, end in chunks:
        logger.info("チャンク抽出を開始", start_date=start, end_date=end)
        chunk = _load_chunk(start, end, statement_timeout_ms=cfg.run.statement_timeout_ms)
        chunk_frames.append(chunk)

    raw_df = pd.concat(chunk_frames, ignore_index=True) if chunk_frames else pd.DataFrame()
    raw_df = raw_df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    rows_raw = len(raw_df)
    t30_coverage_rate_raw = float((raw_df["odds_t30"] > 0).mean()) if rows_raw > 0 else 0.0

    raw_path = output_root / "raw_extract.parquet"
    raw_df.to_parquet(raw_path, index=False, engine=cfg.run.parquet_engine)

    validated = raw_df.copy()
    validated["race_date"] = pd.to_datetime(validated["race_date"], errors="coerce").dt.normalize()
    validated["odds_t30"] = pd.to_numeric(validated["odds_t30"], errors="coerce")
    validated["odds"] = pd.to_numeric(validated["odds"], errors="coerce")
    validated = validated.dropna(subset=["race_id", "horse_number", "race_date"]).copy()
    validated["odds_t30_actual"] = validated["odds_t30"].where(validated["odds_t30"] > 0)
    validated["odds_proxy_confirmed"] = validated["odds"].where(validated["odds"] > 0)
    validated["odds_t30"] = validated["odds_t30_actual"].fillna(validated["odds_proxy_confirmed"])
    validated["is_t30_proxy"] = validated["odds_t30_actual"].isna() & validated["odds_proxy_confirmed"].notna()
    validated = validated[validated["odds_t30"] > 0].copy()
    target_position = pd.to_numeric(validated["post_final_position"], errors="coerce").fillna(999).astype(int)
    validated["target_win"] = (target_position == 1).astype(int)
    validated_path = output_root / "validated.parquet"
    validated.to_parquet(validated_path, index=False, engine=cfg.run.parquet_engine)

    feat = validated.copy()
    feat["month"] = pd.to_datetime(feat["race_date"]).dt.month.astype(int)
    feat["implied_prob"] = 1.0 / feat["odds_t30"].clip(lower=1e-9)
    feat["odds_rank_t30"] = feat.groupby("race_id")["odds_t30"].rank(method="min", ascending=True)
    for col in _PLACEHOLDER_COLUMNS:
        feat[col] = np.nan
    feature_v0 = feat[_CONTRACT_COLUMNS].copy()
    if cfg.run.exclude_t30_proxy_rows:
        proxy_mask = feature_v0["is_t30_proxy"].fillna(False)
        n_proxy_excluded = int(proxy_mask.sum())
        if n_proxy_excluded > 0:
            logger.info(
                "T-30 proxy 行を学習データから除外",
                excluded_rows=n_proxy_excluded,
                rows_before=len(feature_v0),
            )
            feature_v0 = feature_v0.loc[~proxy_mask].copy()
    feature_v0 = _downcast_frame(feature_v0)
    feature_v0_path = output_root / "feature_v0.parquet"
    feature_v0.to_parquet(feature_v0_path, index=False, engine=cfg.run.parquet_engine)

    train_long = _between(feature_v0, cfg.period.train_long_start, cfg.period.train_long_end)
    gate_recent = _between(feature_v0, cfg.period.gate_recent_start, cfg.period.gate_recent_end)
    train_long_path = output_root / "train_long.parquet"
    gate_recent_path = output_root / "gate_recent.parquet"
    train_long.to_parquet(train_long_path, index=False, engine=cfg.run.parquet_engine)
    gate_recent.to_parquet(gate_recent_path, index=False, engine=cfg.run.parquet_engine)

    numeric_cols = [
        c
        for c in _CONTRACT_COLUMNS
        if c not in {"race_id", "race_date", "course_cd", "track_cd", "is_t30_proxy", *set(_PLACEHOLDER_COLUMNS)}
    ]
    feature_missing_rate = float(feature_v0[numeric_cols].isna().mean().mean()) if len(feature_v0) > 0 else 0.0
    rows_with_t30 = int(validated["odds_t30_actual"].notna().sum()) if len(validated) > 0 else 0
    rows_with_proxy_odds = int(validated["is_t30_proxy"].sum()) if len(validated) > 0 else 0
    effective_odds_coverage_rate = float((validated["odds_t30"] > 0).mean()) if len(validated) > 0 else 0.0

    violations = _apply_assertions(
        cfg=cfg,
        rows_train_long=len(train_long),
        rows_gate_recent=len(gate_recent),
        t30_coverage_rate_raw=t30_coverage_rate_raw,
        feature_missing_rate=feature_missing_rate,
    )

    meta = BuildMeta(
        rows_raw=rows_raw,
        rows_validated=len(validated),
        rows_with_t30=rows_with_t30,
        rows_with_proxy_odds=rows_with_proxy_odds,
        rows_feature_v0=len(feature_v0),
        rows_train_long=len(train_long),
        rows_gate_recent=len(gate_recent),
        t30_coverage_rate_raw=t30_coverage_rate_raw,
        effective_odds_coverage_rate=effective_odds_coverage_rate,
        feature_missing_rate=feature_missing_rate,
        assertion_mode=cfg.run.assertion_mode,
        assertion_violations=violations,
    )

    dataset_meta = {
        "generated_at": datetime.now().isoformat(),
        "config": cfg.model_dump(),
        "contract_columns": _CONTRACT_COLUMNS,
        "placeholder_columns": _PLACEHOLDER_COLUMNS,
        "artifacts": {
            "raw_extract": str(raw_path),
            "validated": str(validated_path),
            "feature_v0": str(feature_v0_path),
            "train_long": str(train_long_path),
            "gate_recent": str(gate_recent_path),
        },
        "meta": asdict(meta),
        "dtypes": {c: str(feature_v0[c].dtype) for c in feature_v0.columns},
        "race_date_range": {
            "all": {
                "min": str(pd.to_datetime(feature_v0["race_date"]).min().date()) if len(feature_v0) > 0 else None,
                "max": str(pd.to_datetime(feature_v0["race_date"]).max().date()) if len(feature_v0) > 0 else None,
            },
            "train_long": {
                "min": str(pd.to_datetime(train_long["race_date"]).min().date()) if len(train_long) > 0 else None,
                "max": str(pd.to_datetime(train_long["race_date"]).max().date()) if len(train_long) > 0 else None,
            },
            "gate_recent": {
                "min": str(pd.to_datetime(gate_recent["race_date"]).min().date()) if len(gate_recent) > 0 else None,
                "max": str(pd.to_datetime(gate_recent["race_date"]).max().date()) if len(gate_recent) > 0 else None,
            },
        },
    }
    meta_path = output_root / "dataset_meta.json"
    meta_path.write_text(json.dumps(dataset_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info(
        "v0データセット構築が完了",
        output_root=str(output_root),
        rows_raw=meta.rows_raw,
        rows_train_long=meta.rows_train_long,
        rows_gate_recent=meta.rows_gate_recent,
        t30_coverage_rate_raw=meta.t30_coverage_rate_raw,
        assertion_violations=len(meta.assertion_violations),
    )
    return meta


def main() -> None:
    args = _parse_args()
    config_path = Path(args.config)
    cfg = _load_config(config_path)
    output_root = Path(cfg.run.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)
    build_dataset(cfg, output_root=output_root)


if __name__ == "__main__":
    main()
