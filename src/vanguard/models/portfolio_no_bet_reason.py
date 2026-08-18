"""Portfolio 内部見送り reason → API ``NoBetReasonCode`` マッピング (P16 Stage 1)."""

from __future__ import annotations

from vanguard.models.prediction import NoBetReasonCode

# ``frontend/src/constants/no-bet-labels.ts`` の PORTFOLIO_NO_BET_REASON_LABELS と整合
PORTFOLIO_INTERNAL_TO_API: dict[str, NoBetReasonCode] = {
    "min_race_ev": "EV_BELOW_THRESHOLD",
    "min_confidence_gap": "MIN_CONFIDENCE_GAP",
    "insufficient_runners": "EMPTY_ENTRIES",
    "skip_if_odds_drop_gt": "ODDS_DROP_SKIP",
    "skip_if_volatility_gt": "ODDS_VOLATILITY_SKIP",
    "skip_if_feature_missing_rate_gt": "FEATURE_MISSING_SKIP",
    "max_bet_per_day": "DAILY_BUDGET_LIMIT",
    "no_candidate": "NO_CANDIDATE",
    "pair_unavailable": "NO_CANDIDATE",
    "decision_score_below_threshold": "DECISION_SCORE_BELOW_THRESHOLD",
    "race_type_skip": "RACE_TYPE_SKIP",
    "allocation_zero": "ALLOCATION_ZERO",
    "min_total_expected_profit_jpy": "SINGLE_RACE_PROFIT_GATE",
    "single_race_gate_min_ticket_count": "SINGLE_RACE_TICKET_GATE",
    "single_race_gate_min_profit_p10_jpy": "SINGLE_RACE_P10_GATE",
    "single_race_gate_max_concentration_share": "SINGLE_RACE_CONCENTRATION_GATE",
    "tactic_min_distinct_horses": "TACTIC_MIN_DISTINCT_HORSES",
    "no_feasible_tickets": "NO_CANDIDATE",
    "staking_halt": "STAKING_HALT",
}

_PRIORITY: tuple[str, ...] = (
    "staking_halt",
    "race_type_skip",
    "allocation_zero",
    "decision_score_below_threshold",
    "max_bet_per_day",
    "min_total_expected_profit_jpy",
    "tactic_min_distinct_horses",
    "single_race_gate_min_ticket_count",
    "no_feasible_tickets",
    "no_candidate",
    "skip_if_feature_missing_rate_gt",
    "skip_if_odds_drop_gt",
    "skip_if_volatility_gt",
    "min_race_ev",
    "min_confidence_gap",
)

# レース単位の週次監視用。早期ゲート (予測差・EV) を配分ゼロより先に数える。
RACE_LEVEL_MONITORING_PRIORITY: tuple[str, ...] = (
    "staking_halt",
    "race_type_skip",
    "min_confidence_gap",
    "min_race_ev",
    "skip_if_feature_missing_rate_gt",
    "skip_if_odds_drop_gt",
    "skip_if_volatility_gt",
    "decision_score_below_threshold",
    "insufficient_runners",
    "allocation_zero",
    "max_bet_per_day",
    "min_total_expected_profit_jpy",
    "tactic_min_distinct_horses",
    "single_race_gate_min_ticket_count",
    "no_feasible_tickets",
    "no_candidate",
)


# Operator 画面では「分析できない」とし、勝負度は出さない。監査の decision は残す。
UNANALYZABLE_NO_BET_REASON_CODES: frozenset[NoBetReasonCode] = frozenset(
    {
        "RACE_TYPE_SKIP",
        "FEATURE_MISSING_SKIP",
        "FALLBACK_CIRCUIT_OPEN",
        "STAKING_HALT",
        "ODDS_UNAVAILABLE",
        "EMPTY_ENTRIES",
        "DAILY_BUDGET_LIMIT",
    }
)


def is_unanalyzable_no_bet_reason(reason_code: NoBetReasonCode | None) -> bool:
    """新馬・欠損・購入停止など、星判断の材料を出さない理由か."""
    return reason_code is not None and reason_code in UNANALYZABLE_NO_BET_REASON_CODES


def resolve_no_bet_reason_code(
    *,
    gate_reasons: tuple[str, ...] = (),
    portfolio_tokens: tuple[str, ...] = (),
) -> NoBetReasonCode:
    """ゲート理由・portfolio 内部トークンから API 見送りコードを決定する."""
    ordered: list[str] = []
    seen: set[str] = set()
    for token in (*portfolio_tokens, *gate_reasons):
        key = token.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        ordered.append(key)

    for preferred in _PRIORITY:
        if preferred in ordered and preferred in PORTFOLIO_INTERNAL_TO_API:
            return PORTFOLIO_INTERNAL_TO_API[preferred]

    for token in ordered:
        mapped = PORTFOLIO_INTERNAL_TO_API.get(token)
        if mapped is not None:
            return mapped

    return "EV_BELOW_THRESHOLD"


def parse_portfolio_no_bet_reason_field(reason_field: str) -> tuple[str, ...]:
    """race_decision の ``no_bet_reason`` 列 (``win:min_race_ev|...``) から内部トークンを抽出する."""
    tokens: list[str] = []
    for part in reason_field.split("|"):
        segment = part.strip()
        if not segment:
            continue
        if ":" in segment:
            _, code = segment.split(":", 1)
            tokens.append(code.strip())
        else:
            tokens.append(segment)
    return tuple(tokens)


def resolve_race_level_primary_token(
    reason_field: str,
    *,
    decision: str = "",
) -> str:
    """レース単位の見送り主因トークンを返す (週次監視・診断用).

    券種別カウントの ``no_bet_reason_top`` とは別に、1 レース 1 票で主因を決める。
    BET または理由空は ``BET`` を返す。
    """
    if str(decision).strip().upper() == "BET":
        return "BET"
    tokens = parse_portfolio_no_bet_reason_field(reason_field)
    if not tokens:
        return "BET"
    token_set = set(tokens)
    for preferred in RACE_LEVEL_MONITORING_PRIORITY:
        if preferred in token_set:
            return preferred
    return tokens[0]
