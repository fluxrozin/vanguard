"""Phase J2 券種別 EV 診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_list, fmt_screening_effective
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import (
    _monotonicity_from_deciles,
    _ticket_score_fields,
    _wide_structure_label,
    compute_bet_type_score_decile_diagnostics,
    compute_top_percentile_funnel,
)
from vanguard.models.prediction import PredictionTicket


def _sample_tickets_df() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for idx in range(40):
        score = float(idx) / 40.0
        rows.append(
            {
                "bet_type": "win" if idx % 4 == 0 else "wide",
                "bet_amount": 100,
                "payout": 300 if idx % 10 == 9 else 0,
                "profit": 200 if idx % 10 == 9 else -100,
                "is_hit": 1 if idx % 10 == 9 else 0,
                "score_edge_ratio_raw": 0.5 + score,
                "score_edge_diff_raw": 0.01 * idx,
                "score_logit_edge_raw": 0.02 * idx,
                "score_edge_ratio_c8": 0.4 + score,
                "score_edge_ratio_blend": 0.45 + score,
                "score_model_prob_raw": 0.1 + score / 10.0,
                "score_field_norm_market_prob_t6": 0.08 + score / 12.0,
                "avg_t6_odds": 5.0 + idx * 0.1,
                "avg_settlement_odds": 5.2 + idx * 0.1,
            }
        )
    return pd.DataFrame(rows)


def test_bet_type_decile_diagnostics_runs() -> None:
    diag = compute_bet_type_score_decile_diagnostics(_sample_tickets_df())
    assert diag.get("available") is True
    by_score = cast(dict[str, object], diag["by_score_column"])
    assert "edge_ratio_raw" in by_score


def test_top_percentile_funnel_has_four_stages() -> None:
    funnel = compute_top_percentile_funnel(_sample_tickets_df())
    assert funnel.get("available") is True
    assert len(as_list(funnel.get("overall"))) == 4


def test_top_percentile_funnel_screening_effective_matches_roi_order() -> None:
    """remaining ROI >= excluded ROI のとき screening_effective=True (選別 OK)."""
    rows = [
        {
            "bet_type": "win",
            "score_edge_ratio_raw": 0.1,
            "bet_amount": 100,
            "payout": 50,
            "profit": -50,
            "is_hit": 0,
        },
        {
            "bet_type": "win",
            "score_edge_ratio_raw": 0.2,
            "bet_amount": 100,
            "payout": 50,
            "profit": -50,
            "is_hit": 0,
        },
        {
            "bet_type": "win",
            "score_edge_ratio_raw": 0.3,
            "bet_amount": 100,
            "payout": 50,
            "profit": -50,
            "is_hit": 0,
        },
        {
            "bet_type": "win",
            "score_edge_ratio_raw": 0.9,
            "bet_amount": 100,
            "payout": 300,
            "profit": 200,
            "is_hit": 1,
        },
        {
            "bet_type": "win",
            "score_edge_ratio_raw": 0.95,
            "bet_amount": 100,
            "payout": 300,
            "profit": 200,
            "is_hit": 1,
        },
    ]
    funnel = compute_top_percentile_funnel(pd.DataFrame(rows))
    overall = as_list(funnel.get("overall"))
    top50 = as_dict(overall[3])
    assert top50.get("screening_effective") is True
    assert top50.get("excluded_beats_remaining") is False
    assert fmt_screening_effective(top50.get("screening_effective")) == "OK"


def test_wide_structure_label() -> None:
    lookup = cast(
        dict[tuple[str, int], dict[str, float | int | str]],
        {
            ("R1", 1): {"popularity": 1.0},
            ("R1", 8): {"popularity": 8.0},
        },
    )
    label = _wide_structure_label(lookup, "R1", [1, 8])
    assert label == "fav+long"


def test_ticket_score_fields_for_win() -> None:
    lookup = cast(
        dict[tuple[str, int], dict[str, float | int | str]],
        {
            ("R1", 3): {
                "edge_ratio_raw": 1.2,
                "edge_diff_raw": 0.05,
                "logit_edge_raw": 0.1,
                "edge_ratio_c8": 1.1,
                "edge_ratio_blend": 1.15,
                "model_prob_raw": 0.2,
                "field_norm_market_prob_t6": 0.15,
                "pre_race_odds_t6": 4.0,
                "settlement_odds": 4.2,
            }
        },
    )
    ticket = PredictionTicket(
        race_id="R1",
        horse_number=3,
        horse_name="3番",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.15,
        recommended_bet_unit=100,
        reason="test",
    )
    fields = _ticket_score_fields(ticket, race_id="R1", lookup=lookup)
    assert fields["score_edge_ratio_raw"] == 1.2


def test_monotonicity_helper() -> None:
    rows = [
        {"decile": 1, "available": True, "realized_roi": 0.6},
        {"decile": 2, "available": True, "realized_roi": 0.9},
    ]
    mono = _monotonicity_from_deciles(rows)
    assert mono["realized_roi_monotonic"] is True
