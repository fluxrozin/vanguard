"""Phase Q3: _build_ticket_candidates の三連・枠連拡張テスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.prediction_service import _build_ticket_candidates


def _sample_runners() -> list[tuple[int, str, float, float, float | None]]:
    return [
        (1, "A", 0.30, 3.0, 1.0),
        (2, "B", 0.22, 4.5, 2.0),
        (3, "C", 0.18, 6.0, 3.0),
        (4, "D", 0.12, 9.0, 4.0),
        (5, "E", 0.10, 12.0, 5.0),
        (6, "F", 0.08, 15.0, 6.0),
    ]


def test_build_ticket_candidates_generates_trio_when_weight_positive() -> None:
    """w_trio > 0 のとき三連複候補が生成されること."""
    params = PortfolioParams(
        w_trio=0.1,
        w_trifecta=0.0,
        trio_topk=4,
        trifecta_topk=0,
        ev_threshold_trio=-999.0,
        max_odds_trio=99999.0,
        kelly_bankroll=100_000,
        kelly_max_bet_per_ticket=5000,
    )
    candidates = _build_ticket_candidates(
        race_id="R001",
        runners=_sample_runners(),
        reason_suffix="test",
        params=params,
    )
    trio = [c for c in candidates if c.bet_type == "trio"]
    assert len(trio) == 4
    assert all(c.horse_number_3 is not None for c in trio)


def test_build_ticket_candidates_generates_trifecta_when_weight_positive() -> None:
    """w_trifecta > 0 のとき三連単候補が生成されること."""
    params = PortfolioParams(
        w_trio=0.0,
        w_trifecta=0.05,
        trio_topk=0,
        trifecta_topk=4,
        ev_threshold_trifecta=-999.0,
        max_odds_trifecta=99999.0,
        kelly_bankroll=100_000,
        kelly_max_bet_per_ticket=5000,
    )
    candidates = _build_ticket_candidates(
        race_id="R001",
        runners=_sample_runners(),
        reason_suffix="test",
        params=params,
    )
    trifecta = [c for c in candidates if c.bet_type == "trifecta"]
    assert len(trifecta) == 24


def test_build_ticket_candidates_generates_frame_quinella_with_brackets() -> None:
    """枠番マップがあるとき枠連候補が生成されること."""
    params = PortfolioParams(
        w_frame_quinella=0.1,
        frame_quinella_pair_topk=4,
        min_odds_frame_quinella=1.0,
        max_odds_frame_quinella=999.0,
        kelly_bankroll=100_000,
        kelly_max_bet_per_ticket=5000,
    )
    bracket_by_horse = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3}
    candidates = _build_ticket_candidates(
        race_id="R001",
        runners=_sample_runners(),
        reason_suffix="test",
        params=params,
        bracket_by_horse=bracket_by_horse,
    )
    frame = [c for c in candidates if c.bet_type == "frame_quinella"]
    assert len(frame) >= 1
    row = frame[0]
    assert row.horse_number in {1, 2, 3}
    assert row.horse_name.startswith("枠")
