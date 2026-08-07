"""勝率辞書からライブ候補チケットを組み立てる共有ヘルパ.

本番経路では active 校正勝率が runners に入る。shadow / EV レーンでは
alternate (eval_lomo) 勝率でも同じ関数で買い目を作り直す。
"""

from __future__ import annotations

from vanguard.analysis.cal_live_1_wp3_live_resimulation import normalize_win_probs
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import PredictionTicket
from vanguard.models.race import RaceDetail
from vanguard.services.prediction_service import _build_ticket_candidates


def bracket_by_horse_from_detail(detail: RaceDetail) -> dict[int, int]:
    return {int(e.horse_number): int(e.bracket_number) for e in detail.entries}


def build_runners_from_detail_and_probs(
    *,
    detail: RaceDetail,
    win_probs_by_horse: dict[int, float],
    top_n: int = 10,
) -> list[tuple[int, str, float, float, float | None]]:
    """RaceDetail と勝率辞書から _build_ticket_candidates 用 runners を作る."""
    probs = normalize_win_probs(win_probs_by_horse)
    if not probs:
        return []
    ranked = sorted(probs.items(), key=lambda item: item[1], reverse=True)[:top_n]
    runners: list[tuple[int, str, float, float, float | None]] = []
    name_by = {int(e.horse_number): e.horse_name for e in detail.entries}
    odds_by = {
        int(e.horse_number): float(e.odds) if e.odds is not None and float(e.odds) > 0 else 9999.0
        for e in detail.entries
    }
    pop_by = {int(e.horse_number): float(e.popularity) if e.popularity is not None else None for e in detail.entries}
    for horse_number, prob in ranked:
        odds = odds_by.get(horse_number, 9999.0)
        if odds <= 0:
            continue
        runners.append(
            (
                horse_number,
                name_by.get(horse_number, f"{horse_number}番"),
                float(prob),
                float(odds),
                pop_by.get(horse_number),
            )
        )
    return runners


def build_tickets_for_probs(
    *,
    detail: RaceDetail,
    win_probs_by_horse: dict[int, float],
    params: PortfolioParams,
    reason_suffix: str,
) -> list[PredictionTicket]:
    """指定勝率で候補チケットを再計算する (本番 TOML は変更しない)."""
    runners = build_runners_from_detail_and_probs(detail=detail, win_probs_by_horse=win_probs_by_horse)
    if not runners:
        return []
    return _build_ticket_candidates(
        race_id=detail.race_id,
        runners=runners,
        reason_suffix=reason_suffix,
        params=params,
        bracket_by_horse=bracket_by_horse_from_detail(detail),
    )
