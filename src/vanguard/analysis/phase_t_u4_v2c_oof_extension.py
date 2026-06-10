"""Phase T U4 — v2c 正本 OOF を 2026-06-07 まで延伸する."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.features import build_features, compute_target_encoding
from vanguard.analysis.layer1_pure_guard import assert_layer1_training_columns_pure
from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.object_coercion import as_dict, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_t5_dual_metric import UNDERPRICED_R_THRESHOLD, _resolve_feature_columns
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    ALPHA_DEFAULT,
    FOCAL_GAMMA_DEFAULT,
    TARGET_COL,
    LossMode,
    _fit_positive_residual_scores,
    _v2a_sample_weights,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import CALIBRATED_SCORE_COL, DETECTION_SCORE_COL
from vanguard.analysis.phase_t_t6_odds_trajectory_features_t30_ablation import (
    BASELINE_ABLATION_CALIBRATED_OOF_ROOT,
    BASELINE_ABLATION_OOF_ROOT,
)
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_v2c_oof_extension"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_oof_extension_v1"

EXTENSION_START = "2026-03-01"
EXTENSION_END = "2026-06-07"
PRIOR_OOF_END = "2026-02-28"

DEFAULT_TOML = Path("configs/backtest/phase_t_u4_v2c_oof_extension.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_v2c_oof_extension_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_v2c_oof_extension_20260610.md")
DEFAULT_SETTLEMENT_DIR_U4 = Path("artifacts/monitoring/phase_t_u4_v2c_oof_extension_settlement")

U4_OOF_WINDOWS: tuple[tuple[str, str, str], ...] = (
    ("u4_validation_202603_20260430", "2026-03-01", "2026-04-30"),
    ("u4_sealed_202605_20260607", "2026-05-01", "2026-06-07"),
    ("u4_extension_202603_20260607", "2026-03-01", "2026-06-07"),
)

U4Mode = Literal["preflight", "extend", "finalize", "full"]


class U4ExtensionArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    extension_start: str
    extension_end: str
    prior_oof_end: str
    coverage: dict[str, object]
    oof_paths: dict[str, str]
    settlement_supplements: dict[str, str]
    notes: list[str]
    json_path: str
    extension_raw_path: str
    new_fold_ids: list[int]
    backup_paths: dict[str, str]


def _parse_race_dates(series: pd.Series) -> pd.Series:
    """混在フォーマットの race_date を Timestamp へ変換する."""
    return pd.to_datetime(series, errors="coerce", format="mixed")


def _normalize_race_date_column(frame: pd.DataFrame) -> pd.DataFrame:
    """race_date を YYYY-MM-DD 文字列に正規化する."""
    out = frame.copy()
    out["race_date"] = _parse_race_dates(out["race_date"]).dt.strftime("%Y-%m-%d")
    return out


def _to_json_safe(value: object) -> object:
    """JSON 直列化可能な型へ再帰的に変換する."""
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json_safe(v) for v in value]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def _write_u4_extension_artifact(
    artifact: U4ExtensionArtifact,
    *,
    json_path: Path,
    md_path: Path,
) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_u4_extension_markdown(cast(dict[str, object], artifact)), encoding="utf-8")


def _date_mask(frame: pd.DataFrame, start: str, end: str) -> pd.Series:
    dates = _parse_race_dates(frame["race_date"])
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))


def run_walk_forward_positive_residual_extension(
    df: pd.DataFrame,
    *,
    cfg: ProfitabilityConfig,
    extension_start: str,
    start_fold_id: int,
    threshold: float = UNDERPRICED_R_THRESHOLD,
    alpha: float = ALPHA_DEFAULT,
    loss_mode: LossMode = "weighted_bce",
    focal_gamma: float = FOCAL_GAMMA_DEFAULT,
) -> pd.DataFrame:
    """既存 OOF 終端以降のみ Walk-Forward 予測を生成する."""
    if not cfg.model.layer1_pure:
        msg = "layer1_pure=true が必須"
        raise ValueError(msg)
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        msg = "layer1_banned_features_json が未設定"
        raise ValueError(msg)
    ban_path = Path(ban_json)
    work = attach_positive_residual_flag(df, threshold=threshold)
    work = work.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)
    all_feature_cols = _resolve_feature_columns(cfg=cfg, sample_df=work)
    assert_layer1_training_columns_pure(all_feature_cols, banned_path=ban_path)

    unique_dates = sorted(work["race_date"].unique())
    n_dates = len(unique_dates)
    fold_size = cfg.period.fold_size_days
    extension_ts = pd.Timestamp(extension_start)
    test_start_idx = next((i for i, d in enumerate(unique_dates) if d >= extension_ts), n_dates)
    test_start_idx = max(test_start_idx, MIN_TRAIN_DAYS)
    if test_start_idx >= n_dates:
        msg = f"延伸開始日以降のレースが無い: {extension_start}"
        raise ValueError(msg)

    all_preds: list[pd.DataFrame] = []
    fold_id = start_fold_id

    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size, n_dates)
        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]
        train_mask = work["race_date"].isin(train_dates)
        test_mask = work["race_date"].isin(test_dates)
        train_df = work[train_mask]
        test_df = work[test_mask]
        if len(train_df) < 100 or test_df.empty:
            test_start_idx = test_end_idx
            continue

        train_df = compute_target_encoding(train_df, train_df, "target_win")
        test_df = compute_target_encoding(train_df, test_df, "target_win")

        x_train = train_df[all_feature_cols]
        y_train = train_df[TARGET_COL]
        x_test = test_df[all_feature_cols]
        pop_train = pd.to_numeric(train_df["popularity"], errors="coerce")
        sample_weight = _v2a_sample_weights(y_train, pop_train)

        pred_score = _fit_positive_residual_scores(
            x_train,
            y_train,
            x_test,
            seed=cfg.run.seed,
            params=cfg.model.lgbm_params,
            sample_weight=sample_weight,
            loss_mode=loss_mode,
            focal_gamma=focal_gamma,
        )
        base_rate = float(y_train.mean())
        p_mkt = test_df["implied_prob_norm"].to_numpy(dtype=float)
        p_hat = np.clip(p_mkt + alpha * (pred_score - base_rate), 1e-6, 1.0 - 1e-6)

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                "target_win",
                "win_payout",
                "place_payout",
                "implied_prob_norm",
                "residual_win",
                "residual_top3",
                TARGET_COL,
            ]
        ].copy()
        if "target_show" in test_df.columns:
            pred_df["target_show"] = test_df["target_show"]
        pred_df["pred_score"] = pred_score
        pred_df["pred_proba"] = p_hat
        pred_df["pred_proba_raw"] = p_hat
        pred_df["pred_r_lift"] = alpha * (pred_score - base_rate)
        pred_df["fold_id"] = fold_id
        pred_df["fold_positive_rate"] = base_rate
        pred_df = _normalize_race_date_column(pred_df)
        all_preds.append(pred_df)
        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "延伸 Walk-Forward が 0 fold"
        raise RuntimeError(msg)
    return pd.concat(all_preds, ignore_index=True)


def calibrate_new_folds_only(
    merged_raw: pd.DataFrame,
    existing_calibrated: pd.DataFrame,
    *,
    new_fold_ids: set[int],
    method: Literal["platt", "isotonic"] = "platt",
) -> pd.DataFrame:
    """既存校正済み行は保持し、新 fold のみ校正する."""
    from vanguard.analysis.phase_t_t5_v2c_calibration import _apply_isotonic, _apply_platt, _fit_isotonic, _fit_platt

    work = merged_raw.copy()
    work[DETECTION_SCORE_COL] = pd.to_numeric(work["pred_score"], errors="coerce").fillna(0.0)
    calibrated = np.full(len(work), np.nan, dtype=float)

    prior = existing_calibrated.copy()
    prior_key = prior["race_id"].astype(str) + "_" + prior["horse_number"].astype(str)
    work_key = work["race_id"].astype(str) + "_" + work["horse_number"].astype(str)
    prior_map = dict(
        zip(
            prior_key,
            pd.to_numeric(prior[CALIBRATED_SCORE_COL], errors="coerce"),
            strict=False,
        )
    )
    for i, key in enumerate(work_key):
        if key in prior_map:
            calibrated[i] = prior_map[key]

    input_col = "pred_proba"
    target_col = "target_win"
    for fold_id in sorted(new_fold_ids):
        train_mask = work["fold_id"] != fold_id
        test_mask = work["fold_id"] == fold_id
        x_train = pd.to_numeric(work.loc[train_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        y_train = pd.to_numeric(work.loc[train_mask, target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        x_test = pd.to_numeric(work.loc[test_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        if len(x_train) < 50 or len(x_test) == 0:
            continue
        if method == "platt":
            model = _fit_platt(x_train, y_train)
            calibrated[test_mask.to_numpy()] = _apply_platt(model, x_test)
        else:
            model = _fit_isotonic(x_train, y_train)
            calibrated[test_mask.to_numpy()] = _apply_isotonic(model, x_test)

    work[CALIBRATED_SCORE_COL] = np.where(np.isnan(calibrated), work[input_col], calibrated)
    work["pred_proba_calibrated"] = work[CALIBRATED_SCORE_COL]
    return work


def _build_baseline_feature_frame(cfg: ProfitabilityConfig) -> pd.DataFrame:
    base_df = _build_base_dataframe_with_retry(cfg)
    scoped = _filter_period(
        build_features(
            base_df,
            layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
            layer1_pure=cfg.model.layer1_pure,
        ),
        cfg.period,
    )
    return scoped


def merge_raw_oof_extension(
    existing_raw: pd.DataFrame,
    extension_raw: pd.DataFrame,
) -> pd.DataFrame:
    """既存 raw と延伸 raw をマージする (重複キーは延伸側を優先)."""
    ext = extension_raw.drop_duplicates(subset=["race_id", "horse_number"], keep="last")
    ext_keys = set(ext["race_id"].astype(str) + "_" + ext["horse_number"].astype(str))
    base_keys = existing_raw["race_id"].astype(str) + "_" + existing_raw["horse_number"].astype(str)
    base = existing_raw.loc[~base_keys.isin(ext_keys)]
    return pd.concat([base, ext], ignore_index=True)


def write_u4_extension_oof_windows(
    oof: pd.DataFrame,
    *,
    output_root: Path = BASELINE_ABLATION_CALIBRATED_OOF_ROOT,
) -> dict[str, Path]:
    """U4 用窓スライスと full を書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    normalized = _normalize_race_date_column(oof)
    full_path = output_root / "oof_predictions_full.csv"
    normalized.to_csv(full_path, index=False)
    paths: dict[str, Path] = {"full": full_path}
    dates = _parse_race_dates(normalized["race_date"])
    for window_key, start, end in U4_OOF_WINDOWS:
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        path = output_root / f"oof_predictions_{window_key}.csv"
        normalized.loc[mask].to_csv(path, index=False)
        paths[window_key] = path
    return paths


def _coverage_summary(oof: pd.DataFrame, *, requested_end: str) -> dict[str, object]:
    dates = _parse_race_dates(oof["race_date"])
    max_date = dates.max()
    max_str = max_date.date().isoformat() if pd.notna(max_date) else None
    ext_mask = _date_mask(oof, EXTENSION_START, EXTENSION_END)
    ext = oof.loc[ext_mask]
    return {
        "requested_extension_start": EXTENSION_START,
        "requested_extension_end": requested_end,
        "actual_data_end": max_str,
        "extension_race_count": int(ext["race_id"].nunique()),
        "extension_row_count": len(ext),
        "full_race_count": int(oof["race_id"].nunique()),
        "validation_race_count": int(oof.loc[_date_mask(oof, "2026-03-01", "2026-04-30"), "race_id"].nunique()),
        "sealed_race_count": int(oof.loc[_date_mask(oof, "2026-05-01", EXTENSION_END), "race_id"].nunique()),
        "data_gap_after": None if max_str and max_str >= requested_end else f"{max_str}--{requested_end}",
    }


def render_u4_extension_markdown(artifact: dict[str, object]) -> str:
    coverage = as_dict(artifact.get("coverage"))
    oof_paths = as_dict(artifact.get("oof_paths"))
    settlements = as_dict(artifact.get("settlement_supplements"))
    notes = as_list(artifact.get("notes"))
    note_lines = "\n".join(f"- {n}" for n in notes)
    return f"""# Phase T U4 — v2c OOF 延伸

## 要点

- **この文書の目的**: v2c 正本 OOF を 2026-06-07 まで延伸した証跡である。
- **読者が取る判断**: 延伸成功なら U4 ステップ 1（標準失敗解剖）へ進む。
- **結論**: status = **{artifact.get("status", "PENDING")}**

- generated_at: `{str(artifact.get("generated_at", ""))[:10]}`
- extension: `{artifact.get("extension_start")}` 〜 `{artifact.get("extension_end")}`
- prior_oof_end: `{artifact.get("prior_oof_end")}`

## 1. カバレッジ

| 項目 | 値 |
| --- | --- |
| 延伸レース数 | {coverage.get("extension_race_count")} |
| 検証窓レース数 (3〜4月) | {coverage.get("validation_race_count")} |
| 封印窓レース数 (5/1〜6/7) | {coverage.get("sealed_race_count")} |
| 実データ終端 | {coverage.get("actual_data_end")} |
| ギャップ | {coverage.get("data_gap_after")} |

## 2. 出力パス

| キー | パス |
| --- | --- |
| full | `{oof_paths.get("full", "")}` |
| validation | `{oof_paths.get("u4_validation_202603_20260430", "")}` |
| sealed | `{oof_paths.get("u4_sealed_202605_20260607", "")}` |

## 3. 決済サプリ

| 窓 | パス |
| --- | --- |
| validation | `{settlements.get("u4_validation_202603_20260430", "")}` |
| sealed | `{settlements.get("u4_sealed_202605_20260607", "")}` |

## 4. 注記

{note_lines}

JSON 正本: `{artifact.get("json_path", DEFAULT_JSON)}`
"""


def run_phase_t_u4_v2c_oof_extension(
    *,
    mode: U4Mode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    raw_oof_root: Path = BASELINE_ABLATION_OOF_ROOT,
    calibrated_oof_root: Path = BASELINE_ABLATION_CALIBRATED_OOF_ROOT,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR_U4,
    backup: bool = True,
) -> U4ExtensionArtifact:
    """v2c baseline OOF を延伸し、校正済み full と U4 窓 CSV を更新する."""
    cfg = load_config(toml_path)
    if str(cfg.period.test_end) < EXTENSION_END:
        msg = f"test_end が延伸終端より前: {cfg.period.test_end} < {EXTENSION_END}"
        raise ValueError(msg)

    raw_full_path = raw_oof_root / "oof_predictions_full.csv"
    cal_full_path = calibrated_oof_root / "oof_predictions_full.csv"
    if not raw_full_path.is_file() or not cal_full_path.is_file():
        msg = f"既存 v2c OOF が無い: {raw_oof_root}"
        raise FileNotFoundError(msg)

    existing_raw = pd.read_csv(raw_full_path)
    existing_cal = pd.read_csv(cal_full_path)
    prior_max = _parse_race_dates(existing_raw["race_date"]).max()
    start_fold_id = as_int(pd.to_numeric(existing_raw["fold_id"], errors="coerce").max()) + 1

    artifact: U4ExtensionArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "pending",
        "extension_start": EXTENSION_START,
        "extension_end": EXTENSION_END,
        "prior_oof_end": PRIOR_OOF_END,
        "json_path": str(json_path),
        "notes": [
            "DB 実データは 2026-06-07 まで到着済み。延伸対象は v2c OOF アーティファクトのみ。",
            "既存 2026-02-28 以前の校正済み行は変更しない。",
        ],
    }

    if mode == "preflight":
        artifact["status"] = "preflight_ok"
        _write_u4_extension_artifact(artifact, json_path=json_path, md_path=md_path)
        return artifact

    cal_max = _parse_race_dates(existing_cal["race_date"]).max()
    already_extended = pd.notna(cal_max) and cal_max >= pd.Timestamp(EXTENSION_END)
    if mode == "finalize" or (mode == "full" and already_extended):
        merged_cal = existing_cal
        oof_paths = write_u4_extension_oof_windows(merged_cal, output_root=calibrated_oof_root)
        window_paths = {k: v for k, v in oof_paths.items() if k != "full"}
        supplements = resolve_settlement_supplements(
            window_to_path=window_paths,
            settlement_dir=settlement_dir,
            export_missing=True,
        )
        ext_fold_ids = sorted(
            int(x)
            for x in pd.to_numeric(
                existing_raw.loc[_date_mask(existing_raw, EXTENSION_START, EXTENSION_END), "fold_id"],
                errors="coerce",
            )
            .dropna()
            .unique()
        )
        coverage = _coverage_summary(merged_cal, requested_end=EXTENSION_END)
        artifact["coverage"] = coverage
        artifact["oof_paths"] = {k: str(v) for k, v in oof_paths.items()}
        artifact["settlement_supplements"] = {k: str(v) for k, v in supplements.items()}
        artifact["extension_raw_path"] = str(raw_oof_root / "oof_predictions_u4_extension_202603_20260607.csv")
        artifact["new_fold_ids"] = ext_fold_ids
        artifact["status"] = "extension_complete"
        _write_u4_extension_artifact(artifact, json_path=json_path, md_path=md_path)
        logger.info(
            "phase_t_u4_v2c_oof_extension_finalize_complete",
            extension_races=coverage.get("extension_race_count"),
            actual_end=coverage.get("actual_data_end"),
        )
        return artifact

    if backup:
        ts = datetime.now(tz=UTC).strftime("%Y%m%d")
        backup_raw = raw_oof_root / f"oof_predictions_full_pre_u4_{ts}.csv"
        backup_cal = calibrated_oof_root / f"oof_predictions_full_pre_u4_{ts}.csv"
        shutil.copy2(raw_full_path, backup_raw)
        shutil.copy2(cal_full_path, backup_cal)
        artifact["backup_paths"] = {"raw": str(backup_raw), "calibrated": str(backup_cal)}

    logger.info(
        "u4_oof_extension_train_start",
        extension_start=EXTENSION_START,
        start_fold_id=start_fold_id,
        prior_max_date=str(prior_max),
    )
    scoped = _build_baseline_feature_frame(cfg)
    extension_raw = run_walk_forward_positive_residual_extension(
        scoped,
        cfg=cfg,
        extension_start=EXTENSION_START,
        start_fold_id=start_fold_id,
    )
    ext_only = extension_raw.loc[_date_mask(extension_raw, EXTENSION_START, EXTENSION_END)].copy()
    if ext_only.empty:
        msg = f"延伸期間に行が無い: {EXTENSION_START}〜{EXTENSION_END}"
        raise ValueError(msg)

    merged_raw = merge_raw_oof_extension(existing_raw, extension_raw)
    new_fold_ids = set(pd.to_numeric(ext_only["fold_id"], errors="coerce").dropna().astype(int).unique())
    merged_cal = calibrate_new_folds_only(merged_raw, existing_cal, new_fold_ids=new_fold_ids)

    raw_oof_root.mkdir(parents=True, exist_ok=True)
    merged_raw = _normalize_race_date_column(merged_raw)
    merged_raw.to_csv(raw_full_path, index=False)
    extension_raw_path = raw_oof_root / "oof_predictions_u4_extension_202603_20260607.csv"
    _normalize_race_date_column(ext_only).to_csv(extension_raw_path, index=False)

    oof_paths = write_u4_extension_oof_windows(merged_cal, output_root=calibrated_oof_root)

    window_paths = {k: v for k, v in oof_paths.items() if k != "full"}
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=settlement_dir,
        export_missing=True,
    )

    coverage = _coverage_summary(merged_cal, requested_end=EXTENSION_END)
    artifact["coverage"] = coverage
    artifact["oof_paths"] = {k: str(v) for k, v in oof_paths.items()}
    artifact["settlement_supplements"] = {k: str(v) for k, v in supplements.items()}
    artifact["extension_raw_path"] = str(extension_raw_path)
    artifact["new_fold_ids"] = [int(x) for x in sorted(new_fold_ids)]
    artifact["status"] = "extension_complete"

    _write_u4_extension_artifact(artifact, json_path=json_path, md_path=md_path)

    logger.info(
        "phase_t_u4_v2c_oof_extension_complete",
        extension_races=coverage.get("extension_race_count"),
        actual_end=coverage.get("actual_data_end"),
    )
    return artifact
