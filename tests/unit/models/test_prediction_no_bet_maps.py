"""見送り理由のレース・券種別マップ整合のユニットテスト."""

from __future__ import annotations

from vanguard.models.prediction import build_no_bet_reason_maps


def test_build_no_bet_reason_maps_ev_below_threshold_uses_per_bet_type_codes() -> None:
    code_by_bet_type, labels, _, _ = build_no_bet_reason_maps("EV_BELOW_THRESHOLD")
    assert code_by_bet_type["win"] == "WIN_EV_BELOW_THRESHOLD"
    assert code_by_bet_type["trifecta"] == "TRIFECTA_EV_BELOW_THRESHOLD"
    assert labels["win"] == "優位性が低いため"
    assert len(code_by_bet_type) == 8


def test_build_no_bet_reason_maps_concentration_aligns_race_reason() -> None:
    code_by_bet_type, labels, next_actions, status = build_no_bet_reason_maps(
        "SINGLE_RACE_CONCENTRATION_GATE",
        scoped_bet_types=("win", "exacta", "wide"),
    )
    assert code_by_bet_type == {
        "win": "SINGLE_RACE_CONCENTRATION_GATE",
        "exacta": "SINGLE_RACE_CONCENTRATION_GATE",
        "wide": "SINGLE_RACE_CONCENTRATION_GATE",
    }
    assert labels["win"] == "集中度上限を超えるため"
    assert next_actions is not None
    assert all(action == "配分見直し後に再評価する" for action in next_actions.values())
    assert status["win"] == "warn"


def test_build_no_bet_reason_maps_min_confidence_gap_all_bet_types_when_unscoped() -> None:
    code_by_bet_type, labels, _, _ = build_no_bet_reason_maps("MIN_CONFIDENCE_GAP")
    assert len(code_by_bet_type) == 8
    assert all(code == "MIN_CONFIDENCE_GAP" for code in code_by_bet_type.values())
    assert all(label == "信頼度差が不足しているため" for label in labels.values())
