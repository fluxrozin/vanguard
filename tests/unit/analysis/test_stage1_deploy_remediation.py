"""stage1_deploy_remediation の単体テスト."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd

from vanguard.analysis.phase_t_u4_focus_design_v31 import FocusConcentrationSpec, focus_spec_from_params
from vanguard.analysis.stage1_deploy_remediation import (
    DeployFocusRemediation,
    DeployPortfolioLevers,
    DeployRaceGateParams,
    DeployRemediationConfig,
    _deploy_focus_optuna_objective_score,
    _plateau_min_eri_extra,
    apply_focus_remediation_to_gamble_purchased,
    apply_portfolio_levers_to_params,
    deploy_remediation_to_dict,
    focus_spec_from_deploy_optuna_trial,
    focus_spec_from_saved_dict,
    focus_spec_to_dict,
    gamble_spec_with_focus_gates,
    gamble_spec_with_min_eri_extra,
    load_deploy_remediation_config,
    portfolio_levers_from_saved_dict,
    portfolio_levers_to_dict,
    race_gate_params_from_saved_dict,
    race_gate_params_to_dict,
    save_deploy_remediation_config,
)


def _sample_focus_spec() -> FocusConcentrationSpec:
    return focus_spec_from_params(
        key="test_focus",
        label="Test Focus",
        min_quality_pctile_keep=0.2,
        max_tickets_per_race=4,
        max_tickets_per_anchor_group=1,
        wide_policy="exclude",
        wide_max=0,
        exacta_max=1,
        cut_correlated_in_anchor=True,
    )


class TestDeployRemediationConfigRoundtrip:
    """DeployRemediationConfig の保存・読込."""

    def test_save_and_load(self) -> None:
        """JSON 往復で focus 設定が復元されること."""
        spec = _sample_focus_spec()
        cfg = DeployRemediationConfig(
            focus=DeployFocusRemediation(focus_spec=spec, gamble_min_eri_extra=0.04),
            calibrated_oof_path=Path("artifacts/example.csv"),
            notes="test",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "config.json"
            save_deploy_remediation_config(path, cfg)
            loaded = load_deploy_remediation_config(path)
        assert loaded.focus is not None
        assert loaded.focus.gamble_min_eri_extra == 0.04
        assert loaded.focus.focus_spec.key == "test_focus"
        assert loaded.notes == "test"


class TestFocusSpecSerialization:
    """FocusConcentrationSpec のシリアライズ."""

    def test_dict_roundtrip(self) -> None:
        """dict 変換で主要フィールドが保持されること."""
        spec = focus_spec_from_params(
            key="test_decay",
            label="Test Decay",
            min_quality_pctile_keep=0.1,
            max_tickets_per_race=8,
            max_tickets_per_anchor_group=3,
            wide_policy="decay",
            wide_max=1,
            exacta_max=2,
            cut_correlated_in_anchor=True,
        )
        restored = focus_spec_from_saved_dict(focus_spec_to_dict(spec))
        assert restored.wide_policy == "decay"
        assert restored.max_per_bet_type is None or restored.max_per_bet_type.get("wide") != 0


class TestGambleSpecWithMinEriExtra:
    """gamble_spec_with_min_eri_extra."""

    def test_increases_min_eri(self) -> None:
        """min_eri オフセットが PortfolioParams に反映されること."""
        from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
        from vanguard.analysis.portfolio_simulator import load_params_from_toml

        base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
        base = gamble_spec_with_min_eri_extra(0.0).resolve_params(base_params)
        bumped = gamble_spec_with_min_eri_extra(0.08).resolve_params(base_params)
        assert bumped.single_race_min_expected_return_index > base.single_race_min_expected_return_index


class TestApplyFocusRemediation:
    """apply_focus_remediation_to_gamble_purchased."""

    def test_empty_input_returns_empty(self) -> None:
        """空入力は空 DataFrame を返すこと."""
        spec = _sample_focus_spec()
        out = apply_focus_remediation_to_gamble_purchased(
            pd.DataFrame(),
            focus_spec=spec,
            oof_grouped={},
        )
        assert out.empty


class TestDeployRemediationToDict:
    """deploy_remediation_to_dict."""

    def test_without_focus(self) -> None:
        """focus 無しでも dict 化できること."""
        payload = deploy_remediation_to_dict(DeployRemediationConfig())
        assert payload["focus"] is None
        assert "generated_at" in payload


class TestDeployFocusOptunaObjective:
    """deploy 向け Optuna 目的関数."""

    def test_roi_above_100_scores_higher_than_below(self) -> None:
        """回収率 100% 超の方が未満より高スコアになること."""
        base_result = {
            "objective_score": {"composite_score": 0.5},
            "acceptance": {
                "passes_dd_not_worse": True,
                "passes_removed_lower_roi_flat100": True,
            },
        }
        above = _deploy_focus_optuna_objective_score(
            base_result,
            purchase_rate=0.25,
            roi_pct=105.0,
        )
        below = _deploy_focus_optuna_objective_score(
            base_result,
            purchase_rate=0.25,
            roi_pct=90.0,
        )
        assert above > below

    def test_single_digit_purchase_rate_penalized(self) -> None:
        """購入率 10% 未満はペナルティがかかること."""
        base_result = {
            "objective_score": {"composite_score": 0.5},
            "acceptance": {
                "passes_dd_not_worse": True,
                "passes_removed_lower_roi_flat100": True,
            },
        }
        healthy = _deploy_focus_optuna_objective_score(
            base_result,
            purchase_rate=0.20,
            roi_pct=102.0,
        )
        sparse = _deploy_focus_optuna_objective_score(
            base_result,
            purchase_rate=0.05,
            roi_pct=102.0,
        )
        assert healthy > sparse


class TestRaceGateParamsSerialization:
    """DeployRaceGateParams のシリアライズ."""

    def test_dict_roundtrip(self) -> None:
        """dict 変換で主要フィールドが保持されること."""
        gates = DeployRaceGateParams(
            min_total_expected_profit_jpy=9375,
            gate_min_profit_p10_jpy=-10000.0,
            gate_max_concentration_share=0.75,
            gate_min_ticket_count=2,
            min_distinct_horses=2,
        )
        restored = race_gate_params_from_saved_dict(race_gate_params_to_dict(gates))
        assert restored is not None
        assert restored.min_total_expected_profit_jpy == 9375
        assert restored.gate_min_ticket_count == 2


class TestGambleSpecWithRaceGates:
    """gamble_spec_with_focus_gates."""

    def test_applies_race_gate_fields(self) -> None:
        """レースゲートが PortfolioParams に反映されること."""
        from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
        from vanguard.analysis.portfolio_simulator import load_params_from_toml

        base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
        gates = DeployRaceGateParams(min_total_expected_profit_jpy=5000, gate_min_ticket_count=2)
        base_eri = load_params_from_toml(DEFAULT_PARAMS_TOML).single_race_min_expected_return_index
        resolved = gamble_spec_with_focus_gates(0.10, race_gates=gates).resolve_params(base_params)
        assert resolved.single_race_min_total_expected_profit_jpy == 5000
        assert resolved.single_race_gate_min_ticket_count == 2
        assert resolved.single_race_min_expected_return_index > base_eri


class TestFocusSpecFromDeployOptunaTrial:
    """focus_spec_from_deploy_optuna_trial."""

    def test_builds_spec_from_fixed_trial(self) -> None:
        """FixedTrial から deploy 向け spec を構築できること."""
        from optuna.trial import FixedTrial

        trial = FixedTrial(
            {
                "min_ev_pctile_keep": 0.35,
                "min_proxy_rank_pctile_keep": 0.40,
                "max_tickets_per_race": 3,
                "max_tickets_per_anchor_group": 1,
                "wide_policy": "exclude",
                "wide_max": 0,
                "exacta_max": 1,
                "cut_correlated_in_anchor": True,
            }
        )
        spec = focus_spec_from_deploy_optuna_trial(trial, key="deploy_test", label="Deploy Test")
        assert spec.key == "deploy_test"
        assert spec.max_tickets_per_race == 3
        assert spec.min_ev_pctile_keep == 0.35
        assert spec.min_proxy_rank_pctile_keep == 0.40
        assert spec.wide_policy == "exclude"


class TestDeployPortfolioLevers:
    """DeployPortfolioLevers のシリアライズと params 反映."""

    def test_dict_roundtrip(self) -> None:
        """dict 変換で主要フィールドが保持されること."""
        levers = DeployPortfolioLevers(
            normalize_budget_jpy=2500,
            single_race_max_tickets_total=4,
            ev_threshold_bump=0.04,
            bet_type_profile="win_heavy",
        )
        restored = portfolio_levers_from_saved_dict(portfolio_levers_to_dict(levers))
        assert restored is not None
        assert restored.normalize_budget_jpy == 2500
        assert restored.bet_type_profile == "win_heavy"

    def test_apply_to_params(self) -> None:
        """EV bump と max tickets が PortfolioParams に反映されること."""
        from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
        from vanguard.analysis.portfolio_simulator import load_params_from_toml

        base = load_params_from_toml(DEFAULT_PARAMS_TOML)
        levers = DeployPortfolioLevers(single_race_max_tickets_total=3, ev_threshold_bump=0.05)
        updated = apply_portfolio_levers_to_params(base, levers)
        assert updated.single_race_max_tickets_total == 3
        assert updated.ev_threshold_win == base.ev_threshold_win + 0.05


class TestDeployRemediationConfigWithPortfolioLevers:
    """portfolio_levers 付き config の保存・読込."""

    def test_save_and_load(self) -> None:
        """JSON 往復で portfolio_levers が復元されること."""
        spec = _sample_focus_spec()
        levers = DeployPortfolioLevers(normalize_budget_jpy=2000, bet_type_profile="no_trio")
        cfg = DeployRemediationConfig(
            focus=DeployFocusRemediation(
                focus_spec=spec,
                gamble_min_eri_extra=0.20,
                portfolio_levers=levers,
            ),
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "config.json"
            save_deploy_remediation_config(path, cfg)
            loaded = load_deploy_remediation_config(path)
        assert loaded.focus is not None
        assert loaded.focus.portfolio_levers is not None
        assert loaded.focus.portfolio_levers.normalize_budget_jpy == 2000
        assert loaded.focus.portfolio_levers.bet_type_profile == "no_trio"

    """_plateau_min_eri_extra."""

    def test_snaps_to_nearest_cache_value(self) -> None:
        """plateau 中央 min_eri が cache grid に snap されること."""
        import optuna

        study = optuna.create_study(direction="maximize")
        study.add_trial(
            optuna.trial.create_trial(
                params={"gamble_min_eri_extra": 0.12},
                distributions={
                    "gamble_min_eri_extra": optuna.distributions.CategoricalDistribution([0.08, 0.10, 0.12, 0.14])
                },
                value=0.9,
            )
        )
        study.add_trial(
            optuna.trial.create_trial(
                params={"gamble_min_eri_extra": 0.14},
                distributions={
                    "gamble_min_eri_extra": optuna.distributions.CategoricalDistribution([0.08, 0.10, 0.12, 0.14])
                },
                value=0.8,
            )
        )
        snapped = _plateau_min_eri_extra(study, eri_choices=(0.08, 0.10, 0.12, 0.14))
        assert snapped in {0.08, 0.10, 0.12, 0.14}
