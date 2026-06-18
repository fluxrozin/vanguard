"""L4 Phase 0 失敗分解のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from vanguard.analysis.stage1_l4_phase0_preset_failure_dissection import (
    analyze_preset_failures,
    run_l4_phase0_preset_failure_dissection,
)


def _sample_purchased() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["202501010101", "202501010102", "202506010101"],
            "race_date": ["2025-01-01", "2025-01-02", "2026-06-01"],
            "bet_amount": [1000, 1000, 1000],
            "payout": [0, 2000, 0],
            "profit": [-1000, 1000, -1000],
            "is_hit": [0, 1, 0],
            "bet_type": ["win", "win", "win"],
            "horse_number": [1, 2, 3],
            "horse_number_2": [0, 0, 0],
            "horse_number_3": [0, 0, 0],
            "settlement_outcome": ["settled", "settled", "settled"],
            "predicted_probability": [0.1, 0.2, 0.15],
            "expected_return_index": [1.1, 1.2, 1.05],
            "implied_odds": [10.0, 8.0, 9.0],
            "odds_at_decision": [10.0, 8.0, 9.0],
            "final_odds": [10.0, 8.0, 9.0],
            "odds_at_decision_source": ["legacy", "legacy", "legacy"],
            "clv": [0.0, 0.0, 0.0],
            "ev_band": ["1.10-1.25", "1.10-1.25", "1.00-1.10"],
            "odds_band": ["10〜20", "5.0〜10", "5.0〜10"],
            "purchase_status": ["purchased", "purchased", "purchased"],
            "window": ["performance_audit", "performance_audit", "performance_audit"],
        }
    )


def test_analyze_preset_failures_returns_slices() -> None:
    purchased = _sample_purchased()
    result = analyze_preset_failures("standard", purchased, cache_path=Path("cache.csv"))
    assert result["preset_key"] == "standard"
    assert len(result["slices"]) == 4
    assert result["hypotheses"]


def test_run_l4_phase0_with_fixture_caches(tmp_path: Path) -> None:
    cache_root = tmp_path / "remediation"
    cache_root.mkdir()
    purchased = _sample_purchased()
    for _key, fname in (
        ("standard", "standard_purchased_v3_cache.csv"),
        ("focus", "focus_purchased_v3_cache.csv"),
        ("defensive", "defensive_purchased_v3_cache.csv"),
    ):
        purchased.to_csv(cache_root / fname, index=False)

    json_path = tmp_path / "out.json"
    md_path = tmp_path / "out.md"
    artifact = run_l4_phase0_preset_failure_dissection(
        cache_root=cache_root,
        json_path=json_path,
        md_path=md_path,
    )
    assert artifact["status"] == "phase0_complete"
    assert len(artifact["presets"]) == 3
    assert json_path.is_file()
    assert md_path.is_file()
