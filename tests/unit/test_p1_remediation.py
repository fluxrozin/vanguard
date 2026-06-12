"""P1 追加ユニットテスト (M-8/M-20/M-24/M-7/run_meta)."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
import pytest

from vanguard.analysis.meta_model_runner import _exclude_confirmed_odds_leak_rows
from vanguard.analysis.profitability_runner import ModelConfig, PeriodConfig, ProfitabilityConfig, RunConfig
from vanguard.analysis.run_reproducibility_meta import build_run_reproducibility_meta, git_metadata
from vanguard.services import prediction_service


def test_strict_odds_t30_source_raises_without_column() -> None:
    df = pd.DataFrame({"race_id": ["r1"], "pred_proba": [0.1]})
    with pytest.raises(ValueError, match="odds_t30_source"):
        _exclude_confirmed_odds_leak_rows(df, strict_odds_t30_source=True)


def test_strict_odds_t30_source_can_be_disabled() -> None:
    df = pd.DataFrame({"race_id": ["r1"], "pred_proba": [0.1]})
    filtered, n = _exclude_confirmed_odds_leak_rows(df, strict_odds_t30_source=False)
    assert n == 0
    assert len(filtered) == 1


def test_fallback_circuit_enabled_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VANGUARD_FALLBACK_CIRCUIT_ENABLED", raising=False)
    enabled, *_rest = prediction_service._fallback_circuit_config()
    assert enabled is True


def test_legacy_odds_lane_requires_opt_in() -> None:
    with pytest.raises(ValueError, match="allow_legacy_odds_lane"):
        ModelConfig(layer1_pure=False, include_odds=True, allow_legacy_odds_lane=False)


def test_legacy_odds_lane_appends_run_name_at_runtime() -> None:
    from vanguard.analysis.profitability_runner import ensure_legacy_odds_run_name

    cfg = ProfitabilityConfig(
        run=RunConfig(name="legacy_run", mode="odds_time_series_dependent"),
        period=PeriodConfig(
            train_start="2023-01-01",
            train_end="2023-12-31",
            test_start="2024-01-01",
            test_end="2024-06-30",
        ),
        model=ModelConfig(include_odds=True, allow_legacy_odds_lane=True),
    )
    out = ensure_legacy_odds_run_name(cfg)
    assert out.run.name == "legacy_run_LEGACY_ODDS"


def test_run_reproducibility_meta_contains_git_sha(tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.toml"
    cfg.write_text("[run]\nname='x'\n", encoding="utf-8")
    meta = build_run_reproducibility_meta(config_path=cfg, run_dir=tmp_path)
    repro_raw = cast("dict[str, object]", meta["reproducibility"])
    git = git_metadata()
    assert repro_raw.get("git_sha") == git.get("git_sha")
    assert (tmp_path / "config.toml.snapshot").is_file()


def test_pytest_skip_baseline_script() -> None:
    import subprocess

    repo = Path(__file__).resolve().parents[2]
    script = repo / "scripts/ci/check_pytest_skip_baseline.py"
    result = subprocess.run(["uv", "run", "python", str(script)], cwd=repo, check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout


def test_nas_scheduled_run_script_exists_and_syntax_ok() -> None:
    import subprocess

    repo = Path(__file__).resolve().parents[2]
    script = repo / "scripts/ci/nas_scheduled_run.sh"
    assert script.is_file()
    result = subprocess.run(["bash", "-n", str(script)], cwd=repo, check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout


def test_cd_workflow_ci_gate_script() -> None:
    import subprocess

    repo = Path(__file__).resolve().parents[2]
    script = repo / "scripts/ci/check_cd_workflow_ci_gate.py"
    result = subprocess.run(["uv", "run", "python", str(script)], cwd=repo, check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout
