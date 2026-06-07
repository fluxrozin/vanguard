"""prediction_service 戦術プリセット適用の単体テスト."""

from __future__ import annotations

import datetime

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import BetType, PredictionTicket, StrategyMode
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services import prediction_service as ps
from vanguard.services.tactic_profile import ProTacticKey, apply_tactic_profile_to_portfolio_params


def test_apply_pro_race_tactic_preset_legacy_diversify_cover_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """flag OFF 時は legacy: 分散でカバー通過 ON であること."""
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "0")
    base = PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is True
    assert merged.single_race_cover_pass_extra_budget_jpy >= 1000


def test_apply_pro_race_tactic_preset_v2_diversify_cover_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """flag ON 時は v2: 分散でカバー通過 OFF であること."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is False
    assert merged.single_race_cover_pass_extra_budget_jpy == 0
    assert merged.single_race_max_tickets_total == 40
    assert merged.single_race_stake_scaling_mode == "none"


def test_apply_pro_race_tactic_preset_v2_conservative_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(max_bet_per_race=1000, single_race_max_bet_per_race=3000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 380
    assert merged.single_race_max_tickets_total == 1


def test_apply_pro_race_tactic_preset_v2_conservative_max_tickets_at_5000(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(max_bet_per_race=5000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 1900
    assert merged.single_race_max_tickets_total == 3


def test_get_pro_race_tactic_budget_caps_v2(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    caps = ps.get_pro_race_tactic_budget_caps(
        params=PortfolioParams(max_bet_per_race=5000),
    )
    assert caps == {
        "standard": 5000,
        "conservative": 1900,
        "diversify": 5000,
        "aggressive": 5000,
        "gamble": 5000,
    }


def test_resolve_selector_mode_profile_over_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-12: env=milp でも分散は profile の greedy を使う."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    monkeypatch.setenv("VANGUARD_SINGLE_RACE_SELECTOR_MODE", "milp")
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic="diversify",
    )
    assert params.single_race_selector_mode == "greedy"
    assert ps._resolve_single_race_selector_mode(params=params, pro_race_tactic="diversify") == "greedy"


def _sample_ticket(*, bet_type: BetType = "wide") -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        horse_number=1,
        horse_name="H1",
        bet_type=bet_type,
        horse_number_2=2,
        confidence=0.15,
        expected_return_index=1.10,
        recommended_bet_unit=400,
    )


def test_ac03_v2_diversify_skips_cover_append(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-03: v2 分散ではカバー通過を呼ばない."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic="diversify",
    )
    tickets = [_sample_ticket()]
    merged = ps._maybe_append_single_race_cover(
        tickets=tickets,
        strategy_mode="single_race_opt",
        candidate_pool=[_sample_ticket(), _sample_ticket(bet_type="quinella")],
        ev_thresholds={
            "win": 1.0,
            "show": 1.0,
            "wide": 1.0,
            "frame_quinella": 1.0,
            "quinella": 1.0,
            "exacta": 1.0,
            "trio": 1.0,
            "trifecta": 1.0,
        },
        params=params.model_copy(
            update={"single_race_cover_pass_enabled": True, "single_race_cover_pass_extra_budget_jpy": 1000}
        ),
        budget_override=None,
        max_tickets_override=None,
        race_id="202601010101",
        pro_race_tactic="diversify",
    )
    assert merged == tickets


def test_ac11_profile_overrides_legacy_cover_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-11: legacy override で cover ON でも v2 profile が優先して 0 件."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_cover_pass_enabled=True,
        single_race_cover_pass_extra_budget_jpy=1000,
    )
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is False
    assert merged.single_race_cover_pass_extra_budget_jpy == 0

    tickets = [_sample_ticket()]
    result = ps._maybe_append_single_race_cover(
        tickets=tickets,
        strategy_mode="single_race_opt",
        candidate_pool=[_sample_ticket(), _sample_ticket(bet_type="quinella")],
        ev_thresholds={
            "win": 1.0,
            "show": 1.0,
            "wide": 1.0,
            "frame_quinella": 1.0,
            "quinella": 1.0,
            "exacta": 1.0,
            "trio": 1.0,
            "trifecta": 1.0,
        },
        params=merged,
        budget_override=None,
        max_tickets_override=None,
        race_id="202601010101",
        pro_race_tactic="diversify",
    )
    assert result == tickets


def test_finalize_budget_uses_b_disp_without_cover_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    """finalize 基準は B_disp のみ (カバー上乗せを含めない)."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic="diversify",
    )
    legacy_budget = ps._resolve_live_race_budget_cap(
        params=params.model_copy(
            update={"single_race_cover_pass_enabled": True, "single_race_cover_pass_extra_budget_jpy": 1000}
        ),
        strategy_mode="single_race_opt",
        grade_special_target=False,
        budget_override=None,
    )
    finalize_budget = ps._resolve_finalize_budget_per_race(
        params=params,
        strategy_mode="single_race_opt",
        budget_per_race=legacy_budget,
        budget_override=None,
        pro_race_tactic="diversify",
    )
    assert legacy_budget == 6000
    assert finalize_budget == 5000


@pytest.mark.parametrize("tactic", ["conservative", "diversify", "aggressive", "gamble"])
def test_select_tickets_by_strategy_mode_uses_tactic_selector_for_v3_pro_tactics(
    monkeypatch: pytest.MonkeyPatch,
    tactic: ProTacticKey,
) -> None:
    """O1-c: 四戦術は select_tactic_race_tickets 経路であること."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic=tactic,
    )
    calls: list[str] = []

    def _fake_select(**kwargs: object) -> object:
        from vanguard.analysis.single_race_optimizer import SingleRaceOptimizationResult

        calls.append(str(kwargs.get("pro_race_tactic")))
        return SingleRaceOptimizationResult(
            tickets=[],
            provisional_tickets=[],
            ticket_count=0,
            objective_score=0.0,
            expected_profit_sum=0.0,
            expected_profit_median=0.0,
            expected_profit_p10=0.0,
            concentration_share=0.0,
            estimated_or_hit_probability=0.0,
            gate_passed=False,
            gate_reasons=("no_candidates",),
        )

    monkeypatch.setattr(
        "vanguard.analysis.tactic_race_selector.select_tactic_race_tickets",
        _fake_select,
    )
    ps._select_tickets_by_strategy_mode(
        candidates=[_sample_ticket()],
        params=params,
        strategy_mode="single_race_opt",
        pro_race_tactic=tactic,
    )
    assert calls == [tactic]


def test_attach_session_metadata_sets_tactic_profile_version_v3(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    from vanguard.models.prediction import PredictionResultPayload, PredictionStrategySummary

    payload = PredictionResultPayload(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00Z",
        data_version="dv1",
        snapshot_at="2026-01-01T00:00:00Z",
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        strategy_summary=PredictionStrategySummary(
            strategy_name="test",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="test",
        ),
    )
    attached = ps._attach_session_metadata(
        payload,
        pro_race_tactic="gamble",
    )
    assert attached.tactic_profile_version == "v3"
    assert attached.pro_race_tactic == "gamble"


def _sample_race_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202601010101",
        race_name="テスト",
        race_number=1,
        race_date=datetime.date(2026, 1, 1),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=2,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="H1",
                sex="牡",
                age=4,
                jockey_name="J1",
                trainer_name="T1",
                impost_weight=57.0,
                odds=3.0,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="H2",
                sex="牡",
                age=4,
                jockey_name="J2",
                trainer_name="T2",
                impost_weight=57.0,
                odds=5.0,
                popularity=2,
            ),
        ],
    )


_ALL_BET_TYPES: tuple[BetType, ...] = (
    "win",
    "show",
    "wide",
    "frame_quinella",
    "quinella",
    "exacta",
    "trio",
    "trifecta",
)


def _unit_ev_thresholds() -> dict[BetType, float]:
    return dict.fromkeys(_ALL_BET_TYPES, 1.0)


def test_resolve_no_bet_reference_tickets_emulates_adopted_pipeline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """見送り時参考候補は strategy_mode 問わず provisional に採用後処理を適用すること."""
    provisional = [_sample_ticket(bet_type="wide"), _sample_ticket(bet_type="quinella")]
    emulated = [provisional[0]]
    calls: list[list[PredictionTicket]] = []

    def _fake_postprocess(
        *,
        tickets: list[PredictionTicket],
        **_: object,
    ) -> tuple[list[PredictionTicket], bool, str | None]:
        calls.append(list(tickets))
        return emulated, False, None

    monkeypatch.setattr(ps, "_apply_adopted_ticket_postprocessing", _fake_postprocess)
    detail = _sample_race_detail()
    params = PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000)
    refs = ps._resolve_no_bet_reference_tickets(
        candidate_tickets=provisional,
        provisional_tickets=provisional,
        strategy_mode="single_race_opt",
        show_wide_enabled=True,
        ev_thresholds=_unit_ev_thresholds(),
        budget_per_race=3000,
        race_id=detail.race_id,
        detail=detail,
        params=params,
        budget_override=None,
        max_tickets_override=None,
        pro_race_tactic="diversify",
        grade_special_target=False,
    )
    assert calls == [provisional]
    assert refs == emulated


def test_resolve_no_bet_reference_tickets_emulates_long_horizon(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """long_horizon でも provisional があれば採用後処理経路を使うこと."""
    provisional = [_sample_ticket(bet_type="win")]
    emulated = [provisional[0].model_copy(update={"recommended_bet_unit": 500})]
    calls: list[StrategyMode] = []

    def _fake_postprocess(
        *,
        strategy_mode: StrategyMode,
        tickets: list[PredictionTicket],
        **_: object,
    ) -> tuple[list[PredictionTicket], bool, str | None]:
        calls.append(strategy_mode)
        assert tickets == provisional
        return emulated, False, None

    monkeypatch.setattr(ps, "_apply_adopted_ticket_postprocessing", _fake_postprocess)
    detail = _sample_race_detail()
    params = PortfolioParams(max_bet_per_race=5000)
    refs = ps._resolve_no_bet_reference_tickets(
        candidate_tickets=provisional,
        provisional_tickets=provisional,
        strategy_mode="long_horizon",
        show_wide_enabled=True,
        ev_thresholds=_unit_ev_thresholds(),
        budget_per_race=5000,
        race_id=detail.race_id,
        detail=detail,
        params=params,
        budget_override=None,
        max_tickets_override=None,
        pro_race_tactic=None,
        grade_special_target=False,
    )
    assert calls == ["long_horizon"]
    assert refs == emulated


def test_resolve_no_bet_reference_tickets_falls_back_without_provisional() -> None:
    """provisional が空のときは EV 未達候補のみを参考表示すること."""
    below = _sample_ticket(bet_type="win")
    below = below.model_copy(update={"expected_return_index": 0.9})
    detail = _sample_race_detail()
    params = PortfolioParams(max_bet_per_race=5000)
    refs = ps._resolve_no_bet_reference_tickets(
        candidate_tickets=[below],
        provisional_tickets=[],
        strategy_mode="single_race_opt",
        show_wide_enabled=True,
        ev_thresholds=_unit_ev_thresholds(),
        budget_per_race=5000,
        race_id=detail.race_id,
        detail=detail,
        params=params,
        budget_override=None,
        max_tickets_override=None,
        pro_race_tactic="diversify",
        grade_special_target=False,
    )
    assert refs is not None
    assert len(refs) == 1
    assert refs[0].bet_type == "win"
