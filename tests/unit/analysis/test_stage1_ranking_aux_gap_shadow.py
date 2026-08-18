"""stage1_ranking_aux_gap_shadow のユニットテスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.stage1_ranking_aux_gap_shadow import (
    find_run_models_dir,
    parse_run_name_from_toml,
    verdict_from_eval_stats,
)


def test_verdict_conditional_go_on_p50() -> None:
    verdict = verdict_from_eval_stats(
        {
            "gap_p50": 0.085,
            "gap_zero_rate": 0.0,
            "threshold_pass_rates": {"0.10": {"pass_rate": 0.40}},
        }
    )
    assert verdict["decision"] == "conditional_go"
    assert verdict["p50_go"] is True


def test_verdict_no_go() -> None:
    verdict = verdict_from_eval_stats(
        {
            "gap_p50": 0.06,
            "gap_zero_rate": 0.0,
            "threshold_pass_rates": {"0.10": {"pass_rate": 0.33}},
        }
    )
    assert verdict["decision"] == "no_go"


def test_parse_run_name(tmp_path: Path) -> None:
    path = tmp_path / "x.toml"
    path.write_text('[run]\nname = "hello_shadow"\n', encoding="utf-8")
    assert parse_run_name_from_toml(path) == "hello_shadow"


def test_find_run_models_dir_timestamped(tmp_path: Path) -> None:
    run = tmp_path / "my_run" / "20260815-120000" / "models"
    run.mkdir(parents=True)
    (run / "stage1_model.joblib").write_text("x", encoding="utf-8")
    found = find_run_models_dir(tmp_path, "my_run")
    assert found == run
