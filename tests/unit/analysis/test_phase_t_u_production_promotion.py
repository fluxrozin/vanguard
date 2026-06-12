"""Phase T U 本番昇格の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u_production_promotion import (
    V2C_OOF_FULL,
    build_production_promotion_artifact,
    run_phase_t_u_production_promotion,
    slice_u0_oof_for_reopt,
    verify_adoption_gate,
    verify_tactic_v1_code,
    write_adoption_gate_late_window_summary,
)


def _write_min_reopt(reopt_root: Path, *, summary: dict[str, object] | None = None) -> None:
    reopt_root.mkdir(parents=True, exist_ok=True)
    (reopt_root / "best_portfolio_config.toml").write_text("w_win = 0.1\n", encoding="utf-8")
    if summary is not None:
        (reopt_root / "adoption_gate_late_window_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False),
            encoding="utf-8",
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


def test_verify_adoption_gate_pass_and_fail(tmp_path: Path) -> None:
    """§G-4: adoption_gate_pass 連動 (composite DD -0.30)."""
    reopt = tmp_path / "reopt"
    _write_min_reopt(
        reopt,
        summary={"roi_proxy_corrected": 1.05, "max_drawdown": -0.25, "n_bets": 200},
    )
    violations, state = verify_adoption_gate(reopt)
    assert violations == []
    assert state.get("passed") is True

    no_p20 = tmp_path / "reopt_no_p20"
    _write_min_reopt(
        no_p20,
        summary={"roi_proxy_corrected": 1.05, "max_drawdown": -0.25, "n_bets": 200},
    )
    no_p20_violations, no_p20_state = verify_adoption_gate(no_p20)
    assert no_p20_violations == []
    assert no_p20_state.get("passed") is True

    fail_root = tmp_path / "reopt_fail"
    _write_min_reopt(
        fail_root,
        summary={"roi_proxy_corrected": 0.95, "max_drawdown": -0.01, "n_bets": 200},
    )
    fail_violations, fail_state = verify_adoption_gate(fail_root)
    assert "adoption_gate_failed" in fail_violations
    assert fail_state.get("passed") is False


def test_g3_promote_blocked_when_adoption_gate_fails(tmp_path: Path) -> None:
    """§G-3: gate FAIL 時 promote=True が TOML を書かず blocked."""
    reopt = tmp_path / "reopt"
    _write_min_reopt(
        reopt,
        summary={"roi_proxy_corrected": 0.80, "max_drawdown": -0.01, "n_bets": 200},
    )
    prod = tmp_path / "prod.toml"
    prod.write_text("original\n", encoding="utf-8")
    artifact = run_phase_t_u_production_promotion(
        json_path=tmp_path / "out.json",
        md_path=tmp_path / "out.md",
        reopt_root=reopt,
        production_toml=prod,
        promote=True,
    )
    assert artifact.get("status") == "blocked"
    assert "adoption_gate_failed" in artifact.get("violations", [])
    assert prod.read_text(encoding="utf-8") == "original\n"


def test_promote_succeeds_when_adoption_gate_passes(tmp_path: Path) -> None:
    """gate PASS + reopt ありで promote=True が TOML を昇格する."""
    reopt = tmp_path / "reopt"
    _write_min_reopt(
        reopt,
        summary={"roi_proxy_corrected": 1.05, "max_drawdown": -0.25, "n_bets": 200},
    )
    prod = tmp_path / "prod.toml"
    artifact = run_phase_t_u_production_promotion(
        json_path=tmp_path / "out.json",
        md_path=tmp_path / "out.md",
        reopt_root=reopt,
        production_toml=prod,
        promote=True,
    )
    assert artifact.get("status") == "promoted"
    assert "promoted by phase_t_u_production_promotion" in prod.read_text(encoding="utf-8")


def test_write_adoption_gate_late_window_summary_from_metrics(tmp_path: Path) -> None:
    """portfolio_metrics.csv から summary JSON を生成できること."""
    reopt = tmp_path / "reopt"
    reopt.mkdir()
    (reopt / "portfolio_metrics.csv").write_text(
        "window,roi_slippage_3pct,max_drawdown,sharpe_ratio,n_bets\n"
        "2024_2025,1.10,-0.05,1.0,180\n"
        "2023_2024,1.20,-0.10,1.0,500\n",
        encoding="utf-8",
    )
    (reopt / "daily_summary_2024_2025.csv").write_text(
        "race_date,n_bets\n2025-08-02,3\n2025-08-03,4\n",
        encoding="utf-8",
    )
    path = write_adoption_gate_late_window_summary(reopt)
    assert path is not None
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["roi_proxy_corrected"] == 1.10
    assert payload["n_bets"] == 180
    assert payload.get("p20_weekly_bets") is not None
