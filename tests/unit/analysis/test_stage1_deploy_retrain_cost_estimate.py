"""stage1_deploy_retrain_cost_estimate の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_deploy_retrain_cost_estimate import (
    build_retrain_cost_scenarios,
    run_deploy_retrain_cost_estimate,
)


class TestRetrainCostEstimate:
    """コスト見積."""

    def test_scenarios_non_empty(self) -> None:
        """シナリオが返ること."""
        scenarios = build_retrain_cost_scenarios()
        assert len(scenarios) >= 3
        assert scenarios[0].wall_clock_hours > 0.0

    def test_writes_json(self, tmp_path) -> None:
        """JSON が書き出されること."""
        result = run_deploy_retrain_cost_estimate(output_root=tmp_path)
        assert "json_path" in result
        assert (tmp_path / "stage1_deploy_retrain_cost_estimate.json").is_file()
