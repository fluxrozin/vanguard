"""OTP-E Sprint 3: 軌道特徴と runtime-profile-replay ストラットの突合."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd
import structlog
from scipy.stats import spearmanr

from vanguard.analysis.odds_trajectory_features import (
    DRIFT_60_30_COLUMN,
    LATE_DRIFT_COLUMN,
    ODDS_AT_TAU_NOW_COLUMN,
)

logger = structlog.get_logger()


def _applied_minutes_stratum(applied_minutes_before: float | None) -> str:
    if applied_minutes_before is None or not math.isfinite(applied_minutes_before):
        return "unknown"
    minutes = round(applied_minutes_before)
    if minutes <= 0:
        return "at_or_after_post"
    if minutes <= 15:
        return "le_15"
    if minutes <= 30:
        return "16_30"
    if minutes <= 45:
        return "31_45"
    return "gt_45"


def _expected_return_proxy(row: pd.Series) -> float:
    pred = float(row.get("pred_proba", 0.0) or 0.0)
    odds = float(row.get("odds_t30", 0.0) or 0.0)
    if odds <= 0:
        return 0.0
    return pred * odds - 1.0


def build_replay_residual_frame(joined: pd.DataFrame) -> pd.DataFrame:
    """期待リターン proxy と実現 ``raw_return`` の差 (EMR 成分) を行ごとに付与する."""
    frame = joined.copy()
    if "raw_return" not in frame.columns:
        msg = "raw_return 列が必要"
        raise ValueError(msg)
    frame["otp_e_expected_return_proxy"] = frame.apply(_expected_return_proxy, axis=1)
    frame["otp_e_realized_return"] = pd.to_numeric(frame["raw_return"], errors="coerce")
    frame["otp_e_emr_component"] = frame["otp_e_expected_return_proxy"] - frame["otp_e_realized_return"]
    applied = pd.to_numeric(frame.get("applied_minutes_before"), errors="coerce")
    frame["otp_e_tau_stratum"] = applied.map(
        lambda v: _applied_minutes_stratum(float(v) if pd.notna(v) else None),
    )
    return frame


def summarize_emr_by_tau_stratum(frame: pd.DataFrame) -> dict[str, dict[str, float]]:
    """τ ストラットごとの平均 EMR 成分."""
    if "otp_e_tau_stratum" not in frame.columns:
        return {}
    out: dict[str, dict[str, float]] = {}
    for label, group in frame.groupby("otp_e_tau_stratum", sort=True):
        emr = pd.to_numeric(group["otp_e_emr_component"], errors="coerce").dropna()
        if emr.empty:
            continue
        out[str(label)] = {
            "n_rows": float(len(emr)),
            "mean_emr_component": float(emr.mean()),
            "std_emr_component": float(emr.std()) if len(emr) > 1 else 0.0,
        }
    return out


def correlate_features_with_emr(frame: pd.DataFrame) -> dict[str, float | None]:
    """軌道特徴と EMR 成分の Spearman 相関 (プール)."""
    emr = pd.to_numeric(frame["otp_e_emr_component"], errors="coerce")
    result: dict[str, float | None] = {}
    for col in (ODDS_AT_TAU_NOW_COLUMN, DRIFT_60_30_COLUMN, LATE_DRIFT_COLUMN):
        feat = pd.to_numeric(frame[col], errors="coerce")
        mask = feat.notna() & emr.notna()
        if int(mask.sum()) < 10:
            result[col] = None
            continue
        corr, _ = spearmanr(feat[mask], emr[mask])
        result[col] = float(corr) if isinstance(corr, float) and math.isfinite(corr) else None
    return result


def load_runtime_replay_reference(
    path: Path = Path("artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json"),
) -> dict[str, Any] | None:
    """既存 D3 証跡 JSON を読み、Sprint 3 突合の参照として返す."""
    if not path.is_file():
        logger.warning("runtime replay 参照 JSON が無い", path=str(path))
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        return None
    return payload


def evaluate_replay_strata_alignment(
    joined: pd.DataFrame,
    *,
    replay_ref_path: Path = Path(
        "artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json",
    ),
) -> dict[str, Any]:
    """軌道特徴付きフレームと既存 τ replay 証跡を突合する."""
    residual = build_replay_residual_frame(joined)
    ref = load_runtime_replay_reference(replay_ref_path)
    return {
        "emr_by_tau_stratum": summarize_emr_by_tau_stratum(residual),
        "feature_vs_emr_spearman": correlate_features_with_emr(residual),
        "runtime_replay_reference_path": str(replay_ref_path) if ref else None,
        "runtime_replay_reference_present": ref is not None,
        "runtime_replay_pooled_roi_note": (
            "既存 replay JSON の pooled ROI は OTP-D3 証跡を参照。"
            "本関数は joined predictions 上の EMR 成分と τ ストラットを追加集計する。"
        ),
        "reference_keys": sorted(ref.keys())[:20] if ref else [],
    }
