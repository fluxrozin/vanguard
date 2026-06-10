"""Phase T U 本番昇格の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u_production_promotion import (
    V2C_OOF_FULL,
    build_production_promotion_artifact,
    slice_u0_oof_for_reopt,
    verify_tactic_v1_code,
)


def test_tactic_v1_code_verification_passes() -> None:
    """戦術 v1 コード検証が通ること."""
    violations, state = verify_tactic_v1_code()
    assert violations == []
    assert as_dict(state.get("diversified_v1_base")).get("min_odds_wide") == 2.5


def test_slice_u0_oof_for_reopt() -> None:
    """U0 full OOF を 2 窓に分割できること."""
    if not V2C_OOF_FULL.is_file():
        pytest.skip("v2c full OOF not found")
    early, late = slice_u0_oof_for_reopt(
        full_oof=V2C_OOF_FULL,
        output_root=Path("artifacts/portfolio_opt/_test_u0_slice"),
        split_date="2025-08-01",
    )
    assert early.is_file()
    assert late.is_file()


def test_build_promotion_artifact_blocked_without_reopt() -> None:
    """再最適化未実施なら blocked になること."""
    artifact = build_production_promotion_artifact(
        reopt_root=Path("artifacts/portfolio_opt/_nonexistent_reopt_test"),
        promoted=False,
    )
    assert artifact.get("status") == "blocked"
    checks = artifact.get("checks")
    assert isinstance(checks, dict)
    assert checks.get("tactic_v1_in_code") is True
