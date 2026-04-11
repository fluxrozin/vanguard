"""resolve_pipeline_predictions_csv_path の解決規則."""

from __future__ import annotations

import os
from pathlib import Path

from vanguard.services.prediction_service import resolve_pipeline_predictions_csv_path


def _touch(path: Path, *, mtime_ns: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("race_id\n202601010101\n", encoding="utf-8")
    os.utime(path, ns=(mtime_ns, mtime_ns))


def test_scoped_latest_wins_over_newer_shadow(tmp_path: Path) -> None:
    """主レーン配下の最新を採り、別 run 名でより新しいファイルがあっても無視する."""
    root = tmp_path / "artifacts" / "meta_model"
    primary = root / "meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13"
    shadow = root / "meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13"
    _touch(primary / "old" / "predictions_meta.csv", mtime_ns=1_000_000_000)
    p_new = primary / "new" / "predictions_meta.csv"
    _touch(p_new, mtime_ns=2_000_000_000)
    _touch(shadow / "newest" / "predictions_meta.csv", mtime_ns=9_000_000_000_000)

    got = resolve_pipeline_predictions_csv_path(
        explicit_path=None,
        meta_run_name="meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13",
        meta_model_root=root,
    )
    assert got == p_new


def test_explicit_path_takes_precedence(tmp_path: Path) -> None:
    root = tmp_path / "artifacts" / "meta_model"
    primary = root / "meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13"
    _touch(primary / "a" / "predictions_meta.csv", mtime_ns=1)
    explicit = tmp_path / "custom" / "predictions_meta.csv"
    _touch(explicit, mtime_ns=0)

    got = resolve_pipeline_predictions_csv_path(
        explicit_path=explicit,
        meta_run_name="meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13",
        meta_model_root=root,
    )
    assert got == explicit


def test_empty_meta_run_name_falls_back_to_global_latest(tmp_path: Path) -> None:
    root = tmp_path / "artifacts" / "meta_model"
    _touch(root / "p" / "a" / "predictions_meta.csv", mtime_ns=1)
    newest = root / "s" / "b" / "predictions_meta.csv"
    _touch(newest, mtime_ns=5)

    got = resolve_pipeline_predictions_csv_path(
        explicit_path=None,
        meta_run_name="",
        meta_model_root=root,
    )
    assert got == newest


def test_missing_explicit_then_scoped_falls_back_to_global_latest(tmp_path: Path) -> None:
    """明示パス欠損後、スコープ内に無ければ全体探索で最新を採用する."""
    root = tmp_path / "artifacts" / "meta_model"
    primary = root / "meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13"
    primary.mkdir(parents=True)
    only = root / "other" / "x" / "predictions_meta.csv"
    _touch(only, mtime_ns=3)

    missing = tmp_path / "nope.csv"
    got = resolve_pipeline_predictions_csv_path(
        explicit_path=missing,
        meta_run_name="meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13",
        meta_model_root=root,
    )
    assert got == only
