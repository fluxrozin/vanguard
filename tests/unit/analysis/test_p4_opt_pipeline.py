"""p4_opt_pipeline の単体テスト."""

from __future__ import annotations

from vanguard.analysis.p4_opt_pipeline import default_pipeline_config


def test_default_pipeline_config_priority_order() -> None:
    config = default_pipeline_config(replay_id="test")
    assert config.replay_id == "test"
    assert config.top_k == 5
    assert 1 in config.audit_trial_numbers
