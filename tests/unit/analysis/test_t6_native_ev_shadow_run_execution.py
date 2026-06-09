"""Phase M shadow run execution ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_shadow_run_execution import (
    ALL_SCENARIOS,
    PHASE_M_SCENARIO_DEFINITIONS,
    SettlementArtifact,
    build_pre_race_artifact,
    compute_input_data_hash,
    compute_scenario_definition_hash,
    evaluate_operational_checks,
    format_ticket_selection,
    generate_shadow_tickets_pre_race,
    make_ticket_id,
    render_shadow_run_execution_markdown,
)


def _ticket_row(
    bet_type: str,
    race_id: str,
    *,
    window: str = "2024H1",
    profit: float = -10.0,
    payout: float = 0.0,
    structure: str = "fav+mid",
    head_pop: float = 2.0,
) -> dict[str, object]:
    base: dict[str, object] = {
        "bet_type": bet_type,
        "race_id": race_id,
        "window": window,
        "race_date": "2024-01-01" if window == "2024H1" else "2024-07-01",
        "bet_amount": 100,
        "payout": payout,
        "profit": profit,
        "is_hit": 1 if payout > 0 else 0,
        "odds_band": "5.0〜10",
        "expected_return_index": 1.05,
        "confidence": 0.4,
        "implied_odds": 8.0,
        "pre_race_odds_t6": 8.0,
    }
    if bet_type == "wide":
        base["wide_structure"] = structure
        base["score_wide_structure_adjusted_ev"] = 1.1
        base["score_wide_ev_ratio"] = 1.05
    elif bet_type == "exacta":
        base["head_popularity"] = head_pop
        base["tail_popularity"] = 5.0
        base["formation_pattern"] = "fav_to_mid"
        base["score_exacta_formation_score"] = 0.15
        base["score_exacta_reverse_penalty"] = 0.02
    elif bet_type == "quinella":
        base["horse_a_popularity"] = 1.0
        base["horse_b_popularity"] = 2.0
        base["pair_structure"] = structure
        base["score_quinella_ev_ratio"] = 1.0
        base["score_quinella_joint_top2_prob"] = 0.05
        base["score_quinella_market_pair_prob"] = 0.04
    elif bet_type == "win":
        base["score_win_ev_ratio"] = 1.0
    return base


def _synthetic_candidate_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    uid = 0
    for idx in range(40):
        race = f"R{idx // 4:03d}"
        window = "2024H1" if idx < 20 else "2024H2"
        rows.append(
            _ticket_row("wide", race, window=window, structure="fav+mid" if idx % 2 == 0 else "long+long", profit=-5)
        )
        uid += 1
        rows.append(_ticket_row("exacta", race, window=window, head_pop=2.0, profit=-8))
        uid += 1
        rows.append(_ticket_row("quinella", race, window=window, structure="fav+fav", profit=-3))
        uid += 1
        rows.append(_ticket_row("win", race, window=window, profit=50, payout=150))
        uid += 1
    frame = pd.DataFrame(rows)
    frame["_ticket_uid"] = range(len(frame))
    return frame


def test_scenario_definition_hash_stable() -> None:
    """scenario 定義 hash が決定論的であること."""
    h1 = compute_scenario_definition_hash()
    h2 = compute_scenario_definition_hash(PHASE_M_SCENARIO_DEFINITIONS)
    assert h1 == h2
    assert len(h1) == 64


def test_format_ticket_selection() -> None:
    """券種別 selection 文字列が生成できること."""
    assert format_ticket_selection({"bet_type": "win", "horse_number": 3}) == "win:3"
    assert format_ticket_selection({"bet_type": "wide", "horse_number": 1, "horse_number_2": 5}) == "wide:1-5"
    assert (
        format_ticket_selection({"bet_type": "exacta", "head_horse_number": 2, "tail_horse_number": 4}) == "exacta:2>4"
    )


def test_format_ticket_selection_normalizes_float_horses() -> None:
    """float 馬番が整数 selection に正規化されること."""
    assert format_ticket_selection({"bet_type": "wide", "horse_number": 1.0, "horse_number_2": 5.0}) == "wide:1-5"


def test_make_ticket_id_deterministic() -> None:
    """同一入力で ticket_id が一致すること."""
    a = make_ticket_id(
        scenario_id="L2_combined_conservative_shadow",
        race_id="R001",
        bet_type="wide",
        selection="wide:1-3",
    )
    b = make_ticket_id(
        scenario_id="L2_combined_conservative_shadow",
        race_id="R001",
        bet_type="wide",
        selection="wide:1-3",
    )
    assert a == b


def test_generate_shadow_tickets_pre_race_schema() -> None:
    """pre-race shadow ticket が必須フィールドを持つこと."""
    frame = _synthetic_candidate_frame()
    input_hash = compute_input_data_hash(frame)
    tickets = generate_shadow_tickets_pre_race(frame, input_data_hash=input_hash)
    assert tickets
    for ticket in tickets:
        assert ticket.get("scenario_id") in ALL_SCENARIOS
        assert ticket.get("purchase_executed") is False
        assert ticket.get("input_data_hash") == input_hash
        assert ticket.get("scenario_definition_hash")
        assert ticket.get("ticket_id")
        assert ticket.get("score_snapshot")
        assert ticket.get("odds_snapshot")


def test_build_pre_race_artifact_from_pool() -> None:
    """pool から pre-race artifact が構築できること."""
    candidates = _synthetic_candidate_frame()
    artifact = build_pre_race_artifact(
        candidates,
        run_date="20260603",
        candidate_frame=candidates,
    )
    assert artifact.get("phase") == "M_pre_race"
    assert artifact.get("run_date") == "20260603"
    tickets = cast(list[object], artifact.get("tickets"))
    assert tickets
    assert all(cast(dict[str, object], t).get("purchase_executed") is False for t in tickets)


def test_evaluate_operational_checks_non_purchase() -> None:
    """operational checks が非購入性を検証すること."""
    candidates = _synthetic_candidate_frame()
    pre_race = build_pre_race_artifact(candidates, run_date="20260603", candidate_frame=candidates)
    settled = candidates.copy()
    settled["scenario_id"] = "L2_combined_conservative_shadow"
    settled["profit"] = -5.0
    settled["bet_amount"] = 100
    ops = evaluate_operational_checks(pre_race, settled, pool=None)
    assert ops.get("available") is True
    checks = cast(list[dict[str, object]], ops.get("checks"))
    check_ids = [str(c.get("check_id")) for c in checks]
    assert "non_purchase_guaranteed" in check_ids


def test_render_shadow_run_execution_markdown() -> None:
    """evidence Markdown が生成できること."""
    candidates = _synthetic_candidate_frame()
    pre_race = build_pre_race_artifact(candidates, run_date="20260603", candidate_frame=candidates)
    settled = candidates.head(20).copy()
    settled["scenario_id"] = "L0_baseline_shadow"
    settlement = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "approach": "t6_native_ev_shadow_run_execution",
        "approach_version": "v1",
        "phase": "M_post_race",
        "plan_ref": "docs/history/plans/phase-remediation/v34_phase_m_shadow_run_execution_design.md",
        "run_date": "20260603",
        "pre_race_artifact_path": "artifacts/shadow_run/pre_race/t6_native_ev_shadow_tickets_20260603.json",
        "operational_checks": evaluate_operational_checks(pre_race, settled, pool=None),
        "comparison_table": [
            {
                "scenario_id": "L2_combined_conservative_shadow",
                "role": "primary",
                "ticket_roi": 0.82,
                "roi_delta_vs_baseline": 0.01,
                "n_tickets": 10,
                "n_races": 5,
            }
        ],
    }
    md = render_shadow_run_execution_markdown(pre_race, cast(SettlementArtifact, settlement))
    assert "Phase M" in md
    assert "operational checks" in md
    assert "Disclaimer" in md
