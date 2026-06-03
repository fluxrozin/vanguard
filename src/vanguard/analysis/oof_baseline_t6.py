"""Phase E1: t6 ベース OOF baseline の再凍結."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd
import structlog

from vanguard.analysis.baseline_freezer import _prepare_oof
from vanguard.analysis.oof_odds_contract import (
    DEFAULT_T6_SNAPSHOT_KEY,
    T6OofCoverageSummary,
    apply_t6_snapshot_to_predictions,
    select_t6_oof_output_columns,
)

logger = structlog.get_logger()

DEFAULT_T6_BASELINE_ROOT = Path("artifacts/baseline_t6")


class T6BaselineFreezeArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    snapshot_key: str
    output_root: str
    windows: dict[str, object]


APPROACH = "oof_baseline_t6_freeze"
APPROACH_VERSION = "oof_baseline_t6_freeze_v1"


@dataclass(frozen=True)
class T6WindowFreezeResult:
    label: str
    source_path: str
    output_path: str
    coverage: T6OofCoverageSummary


def _load_legacy_oof_source(path: Path) -> pd.DataFrame:
    if not path.exists():
        msg = f"入力 OOF が存在しない: {path}"
        raise FileNotFoundError(msg)
    return pd.read_csv(path)


def _load_predictions_source(path: Path) -> pd.DataFrame:
    if not path.exists():
        msg = f"predictions.csv が存在しない: {path}"
        raise FileNotFoundError(msg)
    predictions = pd.read_csv(path)
    return _prepare_oof(predictions)


def freeze_legacy_oof_window_to_t6(
    *,
    source_path: Path,
    output_path: Path,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = 0.95,
) -> T6WindowFreezeResult:
    """レガシー OOF / predictions から t6 契約 OOF を生成する."""
    if source_path.name == "predictions.csv" or "predictions" in source_path.name:
        legacy = _load_predictions_source(source_path)
    else:
        legacy = _load_legacy_oof_source(source_path)

    remapped, coverage = apply_t6_snapshot_to_predictions(
        legacy,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
        strict=True,
        min_t6_coverage=min_t6_coverage,
    )
    frozen = select_t6_oof_output_columns(remapped)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frozen.to_csv(output_path, index=False)
    logger.info(
        "t6 OOF を凍結",
        window=output_path.stem,
        rows=len(frozen),
        coverage=coverage["t6_coverage_rate"],
        output=str(output_path),
    )
    return T6WindowFreezeResult(
        label=output_path.stem,
        source_path=str(source_path),
        output_path=str(output_path),
        coverage=coverage,
    )


def freeze_t6_baseline_windows(
    *,
    window_to_source: dict[str, Path],
    output_root: Path = DEFAULT_T6_BASELINE_ROOT,
    snapshot_key: str = DEFAULT_T6_SNAPSHOT_KEY,
    statement_timeout_ms: int | None = None,
    min_t6_coverage: float = 0.95,
    manifest_path: Path | None = None,
) -> T6BaselineFreezeArtifact:
    """複数窓の t6 OOF baseline を一括凍結する."""
    results: dict[str, object] = {}
    for label, source_path in window_to_source.items():
        out_name = f"oof_predictions_{label}.csv"
        result = freeze_legacy_oof_window_to_t6(
            source_path=source_path,
            output_path=output_root / out_name,
            snapshot_key=snapshot_key,
            statement_timeout_ms=statement_timeout_ms,
            min_t6_coverage=min_t6_coverage,
        )
        results[label] = {
            "source_path": result.source_path,
            "output_path": result.output_path,
            "coverage": result.coverage,
        }

    artifact: T6BaselineFreezeArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "snapshot_key": snapshot_key,
        "output_root": str(output_root),
        "windows": results,
    }
    manifest = manifest_path or (output_root / "baseline_t6_metrics.json")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact
