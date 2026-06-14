"""PG-1.5: FPA009 パスで 3 系購入 CSV キャッシュを生成する."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    EVAL_WINDOW_KEY,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    AuditLineupSlot,
    _collect_u4_slot_frames,
)

logger = structlog.get_logger()

DEFAULT_OOF_PATH = DEFAULT_CALIBRATED_V3_OOF
DEFAULT_REMEDIATION_CONFIG = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"
DEFAULT_OUTPUT_ROOT = DEFAULT_REMEDIATION_ROOT

PresetKey = Literal["standard", "focus", "defensive"]

FPA009_EXPECTED_ROW_COUNTS: dict[PresetKey, int] = {
    "standard": 692,
    "focus": 2713,
    "defensive": 408,
}

PRESET_CACHE_FILENAMES: dict[PresetKey, str] = {
    "standard": "standard_purchased_v3_cache.csv",
    "focus": "focus_purchased_v3_cache.csv",
    "defensive": "defensive_purchased_v3_cache.csv",
}


@dataclass(frozen=True, slots=True)
class PresetPurchasedCache:
    """1 プリセット分の購入キャッシュ."""

    preset_key: PresetKey
    purchased: pd.DataFrame
    skipped: pd.DataFrame
    cache_path: Path


@dataclass(frozen=True, slots=True)
class RowCountVerification:
    """FPA009 期待行数との照合結果."""

    preset_key: PresetKey
    expected: int
    actual: int
    match: bool


def _slot_for_preset(preset_key: PresetKey) -> AuditLineupSlot:
    """プリセットキーに対応する U4 監査スロットを返す."""
    slot = next((s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == preset_key), None)
    if slot is None:
        msg = f"未知のプリセットキー: {preset_key}"
        raise ValueError(msg)
    return slot


def collect_preset_purchased_v3(
    preset_key: PresetKey,
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path = DEFAULT_OUTPUT_ROOT / "_work_triple_preset_cache",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """v3 OOF + v4 是正設定で 1 プリセットの購入済み行を再収集する.

    FPA009 性能監査と同一の remediation · MILP 再収集パスを使う。
    """
    remediation = load_deploy_remediation_config(remediation_config_path)
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    eval_paths = write_eval_set_oof_window(oof_df, output_root=work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=work_root / "settlement_supplements",
        export_missing=True,
    )
    slot = _slot_for_preset(preset_key)
    run_cfg = LongtermRunConfig(params_toml=params_toml)
    purchased, skipped, _, _ = _collect_u4_slot_frames(
        slot,
        window_to_path=eval_paths,
        base_params=load_params_from_toml(params_toml),
        settlement_supplements=supplements,
        cfg=run_cfg,
        remediation=remediation,
    )
    logger.info(
        "triple_preset_purchased_collected",
        preset_key=preset_key,
        n_bets=len(purchased),
        n_skipped=len(skipped),
    )
    return purchased, skipped


def collect_triple_preset_purchased_v3(
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path = DEFAULT_OUTPUT_ROOT / "_work_triple_preset_cache",
    preset_keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive"),
) -> dict[PresetKey, tuple[pd.DataFrame, pd.DataFrame]]:
    """3 系 (標準 · 集中 · 守備) の購入済み行を再収集する."""
    out: dict[PresetKey, tuple[pd.DataFrame, pd.DataFrame]] = {}
    for preset_key in preset_keys:
        purchased, skipped = collect_preset_purchased_v3(
            preset_key,
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            work_root=work_root / preset_key,
        )
        out[preset_key] = (purchased, skipped)
    return out


def verify_fpa009_row_counts(
    row_counts: dict[PresetKey, int],
    *,
    expected: dict[PresetKey, int] | None = None,
) -> list[RowCountVerification]:
    """FPA009 §3 購入買い目数と行数を照合する."""
    baseline = expected or FPA009_EXPECTED_ROW_COUNTS
    results: list[RowCountVerification] = []
    for preset_key, exp in baseline.items():
        actual = int(row_counts.get(preset_key, 0))
        results.append(
            RowCountVerification(
                preset_key=preset_key,
                expected=exp,
                actual=actual,
                match=actual == exp,
            )
        )
    return results


def write_triple_preset_purchased_cache(
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    preset_keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive"),
) -> dict[str, object]:
    """3 系購入 CSV キャッシュを生成し manifest JSON を保存する."""
    resolved_work = work_root or (output_root / "_work_triple_preset_cache")
    collected = collect_triple_preset_purchased_v3(
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        work_root=resolved_work,
        preset_keys=preset_keys,
    )

    output_root.mkdir(parents=True, exist_ok=True)
    caches: list[PresetPurchasedCache] = []
    row_counts: dict[PresetKey, int] = {}
    for preset_key in preset_keys:
        purchased, skipped = collected[preset_key]
        cache_path = output_root / PRESET_CACHE_FILENAMES[preset_key]
        purchased.to_csv(cache_path, index=False)
        skipped_path = output_root / f"{preset_key}_skipped_v3_cache.csv"
        skipped.to_csv(skipped_path, index=False)
        row_counts[preset_key] = len(purchased)
        caches.append(
            PresetPurchasedCache(
                preset_key=preset_key,
                purchased=purchased,
                skipped=skipped,
                cache_path=cache_path,
            )
        )
        logger.info(
            "triple_preset_cache_written",
            preset_key=preset_key,
            cache_path=str(cache_path),
            n_bets=len(purchased),
        )

    verifications = verify_fpa009_row_counts(row_counts)
    all_match = all(v.match for v in verifications)
    manifest: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "params_toml": str(params_toml),
        "output_root": str(output_root),
        "fpa009_expected_row_counts": dict(FPA009_EXPECTED_ROW_COUNTS),
        "row_counts": dict(row_counts),
        "verification": [
            {
                "preset_key": v.preset_key,
                "expected": v.expected,
                "actual": v.actual,
                "match": v.match,
            }
            for v in verifications
        ],
        "all_match": all_match,
        "cache_paths": {c.preset_key: str(c.cache_path) for c in caches},
    }
    manifest_path = output_root / "triple_preset_purchased_v3_cache_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    if not all_match:
        mismatches = [v for v in verifications if not v.match]
        logger.warning(
            "triple_preset_row_count_mismatch",
            mismatches=[{"preset": v.preset_key, "expected": v.expected, "actual": v.actual} for v in mismatches],
        )
    else:
        logger.info("triple_preset_row_counts_verified", row_counts=dict(row_counts))
    return manifest
