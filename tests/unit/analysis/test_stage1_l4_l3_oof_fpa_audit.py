"""L4-L3-4 OOF/FPA 監査の単体テスト."""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from vanguard.analysis.stage1_l4_l3_oof_fpa_audit import (
    DEFAULT_FPA019_AUDIT_JSON,
    FPA019_REVIEW_ID,
    INTEGRATED_RUN_ID,
    build_l4_l3_integrated_lane_paths,
    format_l4_l3_oof_fpa_audit_command,
    run_l4_l3_oof_fpa_audit_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import run_l4_wf_wf4_pipeline


def test_format_l4_l3_oof_fpa_audit_command() -> None:
    """L4-L3-4 コマンドに task 名が含まれること."""
    assert "analysis:stage1-l4-l3-oof-fpa-audit" in format_l4_l3_oof_fpa_audit_command()


def test_build_l4_l3_integrated_lane_paths() -> None:
    """統合 run が L4-WF paths にマップされること."""
    paths = build_l4_l3_integrated_lane_paths()
    assert paths.work_root.name == INTEGRATED_RUN_ID
    assert paths.predictions_csv.name == "oof_predictions_wf1.csv"


def test_run_l4_wf_wf4_pipeline_accepts_fpa_review_id() -> None:
    """wf4 が FPA review_id を上書きできること."""
    sig = inspect.signature(run_l4_wf_wf4_pipeline)
    assert "fpa_review_id" in sig.parameters


def test_fpa019_paths_under_l3_work_root() -> None:
    """FPA019 成果物パスが L4-L3 work_root 配下であること."""
    assert FPA019_REVIEW_ID.endswith("l4_l3_integrated")
    assert DEFAULT_FPA019_AUDIT_JSON.name == "fpa019_l4_l3_integrated_audit.json"


def test_run_l4_l3_oof_fpa_audit_requires_integrated_manifest(tmp_path: Path) -> None:
    """L4-L3-3 未完了時は manifest 不足で失敗すること."""
    with pytest.raises(FileNotFoundError, match="manifest"):
        run_l4_l3_oof_fpa_audit_pipeline(work_root=tmp_path)
