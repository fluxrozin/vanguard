"""Phase J3.0 券種別 native EV score 診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_bet_type_native_score import (
    NATIVE_SCORE_REGISTRY,
    SCORE_HIGHER_IS_BETTER,
    _build_native_horse_lookup,
    _compute_exacta_native_scores,
    _compute_native_scores_for_ticket,
    _compute_quinella_native_scores,
    _compute_wide_native_scores,
    _compute_win_native_scores,
    build_score_metadata,
    compute_bet_type_share,
    detect_bottom_decile_anomaly,
    diagnose_native_score_column,
    run_j3_native_score_diagnostics,
    run_j3_sanity_check,
)
from vanguard.models.prediction import PredictionTicket


def _sample_lookup() -> dict[tuple[str, int], dict[str, float | str]]:
    return {
        ("R1", 1): {
            "model_prob_raw": 0.25,
            "field_norm_market_prob_t6": 0.15,
            "popularity": 2.0,
            "model_rank": 1.0,
            "market_rank": 2.0,
            "pre_race_odds_t6": 4.0,
        },
        ("R1", 5): {
            "model_prob_raw": 0.10,
            "field_norm_market_prob_t6": 0.08,
            "popularity": 7.0,
            "model_rank": 4.0,
            "market_rank": 7.0,
            "pre_race_odds_t6": 12.0,
        },
        ("R1", 8): {
            "model_prob_raw": 0.08,
            "field_norm_market_prob_t6": 0.06,
            "popularity": 8.0,
            "model_rank": 5.0,
            "market_rank": 8.0,
            "pre_race_odds_t6": 20.0,
        },
    }


def test_native_score_registry_has_all_focus_bet_types() -> None:
    for bet_type in ("win", "wide", "exacta", "quinella"):
        assert bet_type in NATIVE_SCORE_REGISTRY
        assert len(NATIVE_SCORE_REGISTRY[bet_type]) >= 5


def test_win_native_scores() -> None:
    lookup = _sample_lookup()
    scores = _compute_win_native_scores(lookup, "R1", 1)
    assert scores["win_ev_gap"] == 0.1
    assert scores["win_ev_ratio"] > 1.0
    assert scores["win_rank_gap"] == 1.0


def test_wide_native_scores_structure_adjustment() -> None:
    lookup = _sample_lookup()
    scores = _compute_wide_native_scores(lookup, "R1", [1, 5])
    assert scores["wide_ev_ratio"] > 0
    assert scores["wide_structure_adjusted_ev"] <= scores["wide_ev_ratio"]


def test_exacta_ordered_scores() -> None:
    lookup = _sample_lookup()
    scores = _compute_exacta_native_scores(lookup, "R1", [1, 5])
    assert scores["exacta_first_prob"] == 0.25
    assert scores["exacta_second_prob"] == 0.10
    assert "exacta_reverse_penalty" in scores


def test_quinella_native_scores() -> None:
    lookup = _sample_lookup()
    scores = _compute_quinella_native_scores(lookup, "R1", [1, 5])
    assert scores["quinella_joint_top2_prob"] == 0.025
    assert scores["quinella_ev_ratio"] > 0


def test_compute_native_scores_for_ticket_win() -> None:
    lookup = _sample_lookup()
    ticket = PredictionTicket(
        race_id="R1",
        horse_number=1,
        horse_name="1番",
        bet_type="win",
        confidence=0.25,
        expected_return_index=1.2,
        recommended_bet_unit=100,
        reason="test",
    )
    fields = _compute_native_scores_for_ticket(ticket, race_id="R1", lookup=lookup)
    assert "score_win_ev_gap" in fields


def test_bottom_decile_anomaly_detects_inversion() -> None:
    rows: list[dict[str, object]] = [
        {"decile": 1, "available": True, "realized_roi": 1.2},
        {"decile": 10, "available": True, "realized_roi": 0.7},
    ]
    anomaly = detect_bottom_decile_anomaly(rows)
    assert anomaly["available"] is True
    assert anomaly["anomaly_detected"] is True
    assert anomaly["bottom_exceeds_top"] is True


def test_diagnose_native_score_column_on_synthetic_tickets() -> None:
    rows: list[dict[str, object]] = []
    for idx in range(30):
        score = float(idx) / 30.0
        rows.append(
            {
                "bet_type": "win",
                "bet_amount": 100,
                "payout": 250 if idx >= 25 else 0,
                "profit": 150 if idx >= 25 else -100,
                "is_hit": 1 if idx >= 25 else 0,
                "score_win_ev_ratio": 0.8 + score,
                "avg_t6_odds": 5.0,
                "avg_settlement_odds": 5.0,
            }
        )
    tickets_df = pd.DataFrame(rows)
    diag = diagnose_native_score_column(tickets_df, bet_type="win", score_id="win_ev_ratio")
    assert diag.get("available") is True
    decile = cast(dict[str, object], diag["decile"])
    assert len(cast(list[object], decile["by_decile"])) >= 2


def test_run_j3_native_score_diagnostics_structure() -> None:
    rows: list[dict[str, object]] = []
    for bet_type in ("win", "wide", "exacta", "quinella"):
        for idx in range(12):
            row: dict[str, object] = {
                "bet_type": bet_type,
                "bet_amount": 100,
                "payout": 200 if idx >= 9 else 0,
                "profit": 100 if idx >= 9 else -100,
                "is_hit": 1 if idx >= 9 else 0,
                "avg_t6_odds": 5.0,
                "avg_settlement_odds": 5.0,
            }
            for score_id in NATIVE_SCORE_REGISTRY[bet_type]:
                row[f"score_{score_id}"] = 0.5 + idx * 0.01
            rows.append(row)
    diagnostics = run_j3_native_score_diagnostics(pd.DataFrame(rows))
    for bet_type in NATIVE_SCORE_REGISTRY:
        blocks = cast(dict[str, object], diagnostics[bet_type])
        for score_id in NATIVE_SCORE_REGISTRY[bet_type]:
            block = cast(dict[str, object], blocks[score_id])
            assert block.get("available") is True


def test_bet_type_share_wide_dominance_flag() -> None:
    rows = [{"bet_type": "wide"}] * 7 + [{"bet_type": "win"}] * 3
    share = compute_bet_type_share(pd.DataFrame(rows))
    assert share.get("wide_dominates_candidates") is True


def test_build_score_metadata_covers_registry() -> None:
    meta = build_score_metadata()
    by_type = cast(dict[str, object], meta["by_bet_type"])
    for bet_type, score_ids in NATIVE_SCORE_REGISTRY.items():
        entries = cast(dict[str, object], by_type[bet_type])
        assert len(entries) == len(score_ids)
        for score_id in score_ids:
            entry = cast(dict[str, object], entries[score_id])
            assert entry["higher_is_better"] == SCORE_HIGHER_IS_BETTER[score_id]


def test_run_j3_sanity_check_passes_on_synthetic() -> None:
    rows: list[dict[str, object]] = []
    for bet_type in NATIVE_SCORE_REGISTRY:
        for idx in range(20):
            row: dict[str, object] = {
                "bet_type": bet_type,
                "bet_amount": 100,
                "payout": 200 if idx >= 15 else 0,
                "profit": 100 if idx >= 15 else -100,
                "is_hit": 1 if idx >= 15 else 0,
                "avg_t6_odds": 5.0,
                "avg_settlement_odds": 5.0,
            }
            for score_id in NATIVE_SCORE_REGISTRY[bet_type]:
                row[f"score_{score_id}"] = 0.5 + idx * 0.01
            rows.append(row)
    tickets_df = pd.DataFrame(rows)
    diagnostics = run_j3_native_score_diagnostics(tickets_df)
    sanity = run_j3_sanity_check(tickets_df, diagnostics)
    assert sanity.get("passed") is True
    assert sanity.get("diagnosed_score_count") == 30


def test_build_native_horse_lookup_adds_ranks() -> None:
    from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN

    pool = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "model_prob_raw": [0.3, 0.1],
            PRE_RACE_ODDS_T6_COLUMN: [3.0, 10.0],
            "field_norm_market_prob_t6": [0.2, 0.05],
            "popularity": [1, 5],
        }
    )
    lookup = _build_native_horse_lookup(pool)
    assert lookup[("R1", 1)]["model_rank"] == 1.0
    assert lookup[("R1", 1)]["market_rank"] == 1.0
    assert lookup[("R1", 2)]["market_rank"] == 2.0
