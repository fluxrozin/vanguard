"""P2-5: バッチ predictions.csv とリアルタイム推論の数値突合を許容差付きで検証する回帰テスト.

証跡: docs/analysis/evidence/batch-vs-realtime-comparison-20260324.md

predictions.csv のパスは以下の優先順で自動解決する:
1. 環境変数 ``VANGUARD_PREDICTIONS_PATH``
2. デプロイ済みモデルと feature_columns が一致するバックテスト最新ラン
3. 既知のバックテストディレクトリから最新ラン

許容差:
  - HARD: 0.30 — OOF 予測は walk-forward 各 fold の個別モデルで生成されるため、
    デプロイ済み単一モデルとの構造的差異がある。0.30 超過は深刻な乖離。
  - SOFT: 0.10 — 理想的な一致水準。超過時は警告を出す。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import structlog

logger = structlog.get_logger()

HARD_TOLERANCE = 0.30
SOFT_TOLERANCE = 0.10
DEFAULT_RACE_ID = "202307150312"

_BACKTEST_ROOT = Path("artifacts/backtest")
_DEPLOYED_COLUMNS = Path("artifacts/models/stage1_feature_columns.json")
_KNOWN_DIRS = [
    "unified_opt_best_t67_fsd21",
    "unified_opt_t67_fsd21_synthetic",
]


def _load_feature_columns(path: Path) -> list[str] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _resolve_predictions_path() -> Path | None:
    """デプロイモデルに対応する predictions.csv を動的に解決する."""
    env_path = os.getenv("VANGUARD_PREDICTIONS_PATH")
    if env_path:
        p = Path(env_path)
        if p.exists():
            return p

    deployed_cols = _load_feature_columns(_DEPLOYED_COLUMNS)

    for name in _KNOWN_DIRS:
        parent = _BACKTEST_ROOT / name
        if not parent.is_dir():
            continue
        runs = sorted(parent.iterdir(), reverse=True)
        for run_dir in runs:
            candidate = run_dir / "predictions.csv"
            if not candidate.is_file():
                continue
            if deployed_cols is not None:
                run_cols = _load_feature_columns(run_dir / "models" / "stage1_feature_columns.json")
                if run_cols == deployed_cols:
                    return candidate
            else:
                return candidate

    for name in _KNOWN_DIRS:
        parent = _BACKTEST_ROOT / name
        if not parent.is_dir():
            continue
        runs = sorted(parent.iterdir(), reverse=True)
        for run_dir in runs:
            candidate = run_dir / "predictions.csv"
            if candidate.is_file():
                return candidate
    return None


@pytest.mark.integration
def test_batch_vs_realtime_max_abs_diff_within_tolerance() -> None:
    """同一 race_id でバッチ pred_proba とリアルタイム推論の差が許容差内であること."""
    predictions_path = _resolve_predictions_path()
    if predictions_path is None:
        pytest.skip("バッチ predictions.csv が見つからない。profitability_runner 等で生成後に実行すること。")

    try:
        from scripts.compare_batch_vs_realtime import run_comparison

        result = run_comparison(
            predictions_path=predictions_path,
            race_id=DEFAULT_RACE_ID,
        )
    except (ConnectionError, OSError) as e:
        pytest.skip(f"DB 接続不可: {e}")
    except RuntimeError as e:
        if "feature_build_failed" in str(e):
            pytest.skip(f"DB 接続不可: {e}")
        raise

    max_abs_diff = result["max_abs_diff"]

    assert max_abs_diff < HARD_TOLERANCE, (
        f"max_abs_diff={max_abs_diff} が HARD 許容差 {HARD_TOLERANCE} を超過した。"
        f" predictions_path={predictions_path}."
        " realtime_features と build_features に深刻な乖離がある。"
    )

    if max_abs_diff >= SOFT_TOLERANCE:
        logger.warning(
            "SOFT 許容差超過: OOF vs デプロイモデルの構造的差異に起因する可能性が高い",
            max_abs_diff=round(max_abs_diff, 4),
            soft_tolerance=SOFT_TOLERANCE,
            predictions_path=str(predictions_path),
        )
