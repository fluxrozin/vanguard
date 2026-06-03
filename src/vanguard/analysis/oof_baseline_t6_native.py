"""Phase G: t6-native OOF baseline (G1-short / G2-full)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, NotRequired, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.baseline_freezer import (
    _latest_run_dir,
    _load_run_name,
    _prepare_oof,
    _run_once_with_template,
)
from vanguard.analysis.oof_odds_contract import (
    DEFAULT_T6_SNAPSHOT_KEY,
    apply_t6_snapshot_to_predictions,
    finalize_layer1_t6_oof_predictions,
    select_t6_oof_output_columns,
)
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.t6_native_window import (
    DEFAULT_EVALUATION_WINDOWS,
    DEFAULT_MIN_T6_COVERAGE,
    DEFAULT_T6_NATIVE_BASELINE_ROOT,
    DEFAULT_T6_NATIVE_WINDOWS,
    T6NativeDateWindow,
    build_t6_native_window_artifact,
)

logger = structlog.get_logger()

T6NativeOofMode = Literal["short", "full"]

APPROACH = "oof_baseline_t6_native"
APPROACH_VERSION = "oof_baseline_t6_native_v1"

DEFAULT_LEGACY_PRED_PROBA_PATHS: tuple[Path, ...] = (
    Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
    Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
    Path(
        "artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/"
        "20260601-184216/predictions.csv"
    ),
)

DEFAULT_T6_NATIVE_WF_CONFIGS: dict[str, Path] = {
    "eval_2025H2": Path("configs/backtest/profitability_t6_native_wf_eval_2025H2_v52.toml"),
    "eval_2026H1": Path("configs/backtest/profitability_t6_native_wf_eval_2026H1_v52.toml"),
}

DEFAULT_T6_NATIVE_LEGACY_ODDS_WF_CONFIGS: dict[str, Path] = {
    "eval_2025H2": Path("configs/backtest/profitability_t6_native_wf_eval_2025H2_v52_legacy_odds.toml"),
    "eval_2026H1": Path("configs/backtest/profitability_t6_native_wf_eval_2026H1_v52_legacy_odds.toml"),
}

DEFAULT_T6_NATIVE_I2_1_WF_CONFIGS: dict[str, Path] = {
    "eval_2025H2": Path("configs/backtest/profitability_t6_native_wf_eval_2025H2_v52_i2_1.toml"),
    "eval_2026H1": Path("configs/backtest/profitability_t6_native_wf_eval_2026H1_v52_i2_1.toml"),
}

DEFAULT_T6_NATIVE_I2_2_WF_CONFIGS: dict[str, Path] = {
    "eval_2025H2": Path("configs/backtest/profitability_t6_native_wf_eval_2025H2_v52_i2_2.toml"),
    "eval_2026H1": Path("configs/backtest/profitability_t6_native_wf_eval_2026H1_v52_i2_2.toml"),
}

DEFAULT_MANIFEST_PATH = DEFAULT_T6_NATIVE_BASELINE_ROOT / "short" / "baseline_t6_native_short_metrics.json"
DEFAULT_MANIFEST_PATH_FULL = DEFAULT_T6_NATIVE_BASELINE_ROOT / "full" / "baseline_t6_native_full_metrics.json"
DEFAULT_MANIFEST_PATH_LEGACY_ODDS = (
    DEFAULT_T6_NATIVE_BASELINE_ROOT / "legacy_odds" / "baseline_t6_native_legacy_odds_metrics.json"
)
DEFAULT_MANIFEST_PATH_I2_1 = DEFAULT_T6_NATIVE_BASELINE_ROOT / "i2_1" / "baseline_t6_native_i2_1_metrics.json"
DEFAULT_MANIFEST_PATH_I2_2 = DEFAULT_T6_NATIVE_BASELINE_ROOT / "i2_2" / "baseline_t6_native_i2_2_metrics.json"
DEFAULT_BACKTEST_ROOT = Path("artifacts/backtest")


class T6NativeFreezeWindowResult(TypedDict):
    window_key: str
    output_path: str
    rows: int
    t6_coverage_rate: float
    wf_config_path: NotRequired[str]
    wf_run_dir: NotRequired[str]
    layer1_odds_source: NotRequired[str]
    purchase_odds_source: NotRequired[str]


class T6NativeFreezeArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    mode: T6NativeOofMode
    series_id: str
    legacy_pred_proba_paths: list[str]
    wf_config_paths: NotRequired[dict[str, str]]
    output_root: str
    windows: list[T6NativeFreezeWindowResult]
    window_definition: dict[str, object]
    legacy_odds_layer1: NotRequired[bool]
    use_pre_race_odds_t6_for_layer1: NotRequired[bool]
    layer1_t6_market_stage: NotRequired[str]


def _load_legacy_pred_row(path: Path) -> pd.DataFrame:
    if not path.is_file():
        msg = f"legacy pred ソースが存在しない: {path}"
        raise FileNotFoundError(msg)
    raw = pd.read_csv(path)
    if "predictions" in path.name:
        return _prepare_oof(raw)
    required = {"race_id", "horse_number", "race_date", "pred_proba", "odds"}
    missing = required - set(raw.columns)
    if missing:
        msg = f"OOF 必須列が不足 ({path}): {sorted(missing)}"
        raise ValueError(msg)
    return raw


def load_legacy_pred_proba_pool(
    paths: tuple[Path, ...] | list[Path] | None = None,
) -> pd.DataFrame:
    """複数 legacy pred ソースを結合し (race_id, horse_number) で最新 race_date を残す."""
    source_paths = list(paths or DEFAULT_LEGACY_PRED_PROBA_PATHS)
    frames: list[pd.DataFrame] = []
    for path in source_paths:
        frames.append(_load_legacy_pred_row(path))
    merged = pd.concat(frames, ignore_index=True)
    merged["race_date"] = pd.to_datetime(merged["race_date"], errors="coerce")
    merged = merged.dropna(subset=["race_id", "horse_number", "race_date", "pred_proba"])
    merged["race_id"] = merged["race_id"].astype(str)
    merged["horse_number"] = pd.to_numeric(merged["horse_number"], errors="coerce").astype(int)
    merged = merged.sort_values(["race_id", "horse_number", "race_date"], kind="mergesort")
    merged = merged.drop_duplicates(subset=["race_id", "horse_number"], keep="last")
    return merged.reset_index(drop=True)


def resolve_or_run_t6_native_wf(
    config_path: Path,
    *,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    force_rerun: bool = False,
) -> Path:
    """Layer1 walk-forward を実行し run_dir を返す (既存 run があれば再利用)."""
    if not config_path.is_file():
        msg = f"WF 設定が存在しない: {config_path}"
        raise FileNotFoundError(msg)
    run_name = _load_run_name(config_path)
    latest = None if force_rerun else _latest_run_dir(backtest_root, run_name)
    if latest is None:
        logger.info("Layer1 t6-native WF を新規実行", config=str(config_path), run_name=run_name)
        latest = _run_once_with_template(config_path, backtest_root)
    else:
        logger.info("Layer1 t6-native WF run を再利用", run_dir=str(latest))
    return latest


def freeze_t6_native_evaluation_window(
    *,
    legacy_pool: pd.DataFrame | None,
    window: T6NativeDateWindow,
    output_path: Path,
    mode: T6NativeOofMode,
    wf_config_path: Path | None = None,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    force_wf_rerun: bool = False,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
) -> T6NativeFreezeWindowResult:
    """評価窓 OOF を t6 契約で凍結する (G1-short / G2-full)."""
    result: T6NativeFreezeWindowResult
    if mode == "short":
        if legacy_pool is None:
            msg = "G1-short には legacy_pool が必要"
            raise ValueError(msg)
        scoped = window.filter_dataframe(legacy_pool)
        if scoped.empty:
            msg = f"評価窓 {window.key} に legacy pred 行が無い"
            raise ValueError(msg)
        remapped, coverage = apply_t6_snapshot_to_predictions(
            scoped,
            snapshot_key=snapshot_key,
            statement_timeout_ms=statement_timeout_ms,
            strict=True,
            min_t6_coverage=min_t6_coverage,
        )
        result = {
            "window_key": window.key,
            "output_path": str(output_path),
            "rows": 0,
            "t6_coverage_rate": float(coverage["t6_coverage_rate"]),
        }
    else:
        config = wf_config_path or DEFAULT_T6_NATIVE_WF_CONFIGS.get(window.key)
        if config is None:
            msg = f"G2-full WF 設定が未定義: window={window.key}"
            raise KeyError(msg)
        run_dir = resolve_or_run_t6_native_wf(
            config,
            backtest_root=backtest_root,
            force_rerun=force_wf_rerun,
        )
        predictions_path = run_dir / "predictions.csv"
        if not predictions_path.is_file():
            msg = f"predictions.csv が無い: {predictions_path}"
            raise FileNotFoundError(msg)
        prepared = _prepare_oof(pd.read_csv(predictions_path))
        scoped = window.filter_dataframe(prepared)
        if scoped.empty:
            msg = f"WF 予測が評価窓 {window.key} に無い"
            raise ValueError(msg)
        wf_cfg = load_config(config)
        if wf_cfg.model.use_pre_race_odds_t6_for_layer1:
            remapped, coverage = finalize_layer1_t6_oof_predictions(
                scoped,
                snapshot_key=snapshot_key,
                statement_timeout_ms=statement_timeout_ms,
                strict=True,
                min_t6_coverage=min_t6_coverage,
            )
        else:
            remapped, coverage = apply_t6_snapshot_to_predictions(
                scoped,
                snapshot_key=snapshot_key,
                statement_timeout_ms=statement_timeout_ms,
                strict=True,
                min_t6_coverage=min_t6_coverage,
            )
        result = {
            "window_key": window.key,
            "output_path": str(output_path),
            "rows": 0,
            "t6_coverage_rate": float(coverage["t6_coverage_rate"]),
            "wf_config_path": str(config),
            "wf_run_dir": str(run_dir),
            "layer1_odds_source": "t6" if wf_cfg.model.use_pre_race_odds_t6_for_layer1 else "legacy_race_entries_odds",
            "purchase_odds_source": "pre_race_odds_t6",
        }

    frozen = select_t6_oof_output_columns(remapped)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frozen.to_csv(output_path, index=False)
    result["rows"] = len(frozen)
    logger.info(
        "t6-native OOF を凍結",
        mode=mode,
        window=window.key,
        rows=result["rows"],
        coverage=result["t6_coverage_rate"],
        output=str(output_path),
    )
    return result


def freeze_t6_native_baseline_short(
    *,
    legacy_pred_paths: tuple[Path, ...] | list[Path] | None = None,
    output_root: Path = DEFAULT_T6_NATIVE_BASELINE_ROOT / "short",
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    manifest_path: Path | None = None,
) -> T6NativeFreezeArtifact:
    """G1-short: legacy pred_proba + pre_race_odds_t6 で評価窓 OOF を凍結."""
    pool = load_legacy_pred_proba_pool(legacy_pred_paths)
    build_t6_native_window_artifact(
        pool,
        min_t6_coverage=min_t6_coverage,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
    )

    resolved_paths = [str(p) for p in (legacy_pred_paths or DEFAULT_LEGACY_PRED_PROBA_PATHS)]
    window_results: list[T6NativeFreezeWindowResult] = []
    for window in DEFAULT_EVALUATION_WINDOWS:
        out_path = output_root / f"oof_predictions_{window.key}.csv"
        window_results.append(
            freeze_t6_native_evaluation_window(
                legacy_pool=pool,
                window=window,
                output_path=out_path,
                mode="short",
                snapshot_key=snapshot_key,
                statement_timeout_ms=statement_timeout_ms,
                min_t6_coverage=min_t6_coverage,
            )
        )

    artifact: T6NativeFreezeArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "mode": "short",
        "series_id": "t6_native_v1",
        "legacy_pred_proba_paths": resolved_paths,
        "output_root": str(output_root),
        "windows": window_results,
        "window_definition": {
            "windows": [
                {"key": w.key, "start": w.start, "end": w.end, "role": w.role, "label": w.label}
                for w in DEFAULT_T6_NATIVE_WINDOWS
            ],
        },
    }
    manifest = manifest_path or (output_root / "baseline_t6_native_short_metrics.json")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def freeze_t6_native_baseline_full(
    *,
    output_root: Path = DEFAULT_T6_NATIVE_BASELINE_ROOT / "full",
    wf_config_by_window: dict[str, Path] | None = None,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    force_wf_rerun: bool = False,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    manifest_path: Path | None = None,
) -> T6NativeFreezeArtifact:
    """G2-full: Layer1 t6 WF 再生成 + t6 契約 OOF 凍結."""
    configs = wf_config_by_window or DEFAULT_T6_NATIVE_WF_CONFIGS
    window_results: list[T6NativeFreezeWindowResult] = []
    pool_frames: list[pd.DataFrame] = []

    for window in DEFAULT_EVALUATION_WINDOWS:
        config = configs[window.key]
        out_path = output_root / f"oof_predictions_{window.key}.csv"
        window_results.append(
            freeze_t6_native_evaluation_window(
                legacy_pool=None,
                window=window,
                output_path=out_path,
                mode="full",
                wf_config_path=config,
                backtest_root=backtest_root,
                force_wf_rerun=force_wf_rerun,
                snapshot_key=snapshot_key,
                statement_timeout_ms=statement_timeout_ms,
                min_t6_coverage=min_t6_coverage,
            )
        )
        pool_frames.append(pd.read_csv(out_path))

    pool = pd.concat(pool_frames, ignore_index=True)
    build_t6_native_window_artifact(
        pool,
        min_t6_coverage=min_t6_coverage,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
    )

    artifact: T6NativeFreezeArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "mode": "full",
        "series_id": "t6_native_v1",
        "legacy_pred_proba_paths": [],
        "wf_config_paths": {k: str(v) for k, v in configs.items()},
        "output_root": str(output_root),
        "windows": window_results,
        "window_definition": {
            "windows": [
                {"key": w.key, "start": w.start, "end": w.end, "role": w.role, "label": w.label}
                for w in DEFAULT_T6_NATIVE_WINDOWS
            ],
        },
    }
    manifest = manifest_path or (output_root / "baseline_t6_native_full_metrics.json")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def freeze_t6_native_baseline_legacy_odds(
    *,
    output_root: Path = DEFAULT_T6_NATIVE_BASELINE_ROOT / "legacy_odds",
    wf_config_by_window: dict[str, Path] | None = None,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    force_wf_rerun: bool = False,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    manifest_path: Path | None = None,
) -> T6NativeFreezeArtifact:
    """Phase I1b: 同一 t6-native eval 窓で legacy_odds Layer1 WF + t6 契約 OOF 凍結."""
    artifact = freeze_t6_native_baseline_full(
        output_root=output_root,
        wf_config_by_window=wf_config_by_window or DEFAULT_T6_NATIVE_LEGACY_ODDS_WF_CONFIGS,
        backtest_root=backtest_root,
        force_wf_rerun=force_wf_rerun,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
        min_t6_coverage=min_t6_coverage,
        manifest_path=manifest_path or DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
    )
    artifact["legacy_odds_layer1"] = True
    artifact["use_pre_race_odds_t6_for_layer1"] = False
    resolved_manifest = manifest_path or DEFAULT_MANIFEST_PATH_LEGACY_ODDS
    resolved_manifest.parent.mkdir(parents=True, exist_ok=True)
    resolved_manifest.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def freeze_t6_native_baseline_i2_1(
    *,
    output_root: Path = DEFAULT_T6_NATIVE_BASELINE_ROOT / "i2_1",
    wf_config_by_window: dict[str, Path] | None = None,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    force_wf_rerun: bool = False,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    manifest_path: Path | None = None,
) -> T6NativeFreezeArtifact:
    """Phase I2-1: race-relative t6 market features 付き Layer1 WF + OOF 凍結."""
    configs = wf_config_by_window or DEFAULT_T6_NATIVE_I2_1_WF_CONFIGS
    artifact = freeze_t6_native_baseline_full(
        output_root=output_root,
        wf_config_by_window=configs,
        backtest_root=backtest_root,
        force_wf_rerun=force_wf_rerun,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
        min_t6_coverage=min_t6_coverage,
        manifest_path=manifest_path or DEFAULT_MANIFEST_PATH_I2_1,
    )
    artifact["layer1_t6_market_stage"] = "i2_1"
    resolved = manifest_path or DEFAULT_MANIFEST_PATH_I2_1
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def freeze_t6_native_baseline_i2_2(
    *,
    output_root: Path = DEFAULT_T6_NATIVE_BASELINE_ROOT / "i2_2",
    wf_config_by_window: dict[str, Path] | None = None,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    force_wf_rerun: bool = False,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = DEFAULT_MIN_T6_COVERAGE,
    manifest_path: Path | None = None,
) -> T6NativeFreezeArtifact:
    """Phase I2-2: I2-1 + rank/popularity t6 market features 付き Layer1 WF + OOF 凍結."""
    configs = wf_config_by_window or DEFAULT_T6_NATIVE_I2_2_WF_CONFIGS
    artifact = freeze_t6_native_baseline_full(
        output_root=output_root,
        wf_config_by_window=configs,
        backtest_root=backtest_root,
        force_wf_rerun=force_wf_rerun,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
        min_t6_coverage=min_t6_coverage,
        manifest_path=manifest_path or DEFAULT_MANIFEST_PATH_I2_2,
    )
    artifact["layer1_t6_market_stage"] = "i2_2"
    resolved = manifest_path or DEFAULT_MANIFEST_PATH_I2_2
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def default_t6_native_oof_window_paths(*, mode: str = "short") -> dict[str, Path]:
    root = DEFAULT_T6_NATIVE_BASELINE_ROOT / mode
    return {window.key: root / f"oof_predictions_{window.key}.csv" for window in DEFAULT_EVALUATION_WINDOWS}
