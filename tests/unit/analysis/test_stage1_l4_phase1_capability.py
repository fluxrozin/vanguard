"""L4 Phase 1 能力検証のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from vanguard.analysis.stage1_deploy_calibration import DEPLOY_CALIBRATED_COLUMN
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import PresetKey
from vanguard.analysis.stage1_l4_phase1_capability import (
    evaluate_monthly_score_drift,
    evaluate_odds_band_scale_ab,
    evaluate_phase1_exit_gates,
    evaluate_preset_calibration_ab,
    evaluate_rescore_gate,
    run_l4_phase1_capability,
)


def _sample_rescore_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for i, (date, odds, y) in enumerate(
        [
            ("2025-01-15", 8.0, 0),
            ("2025-02-10", 12.0, 1),
            ("2025-03-05", 6.0, 0),
            ("2026-01-20", 15.0, 0),
            ("2026-02-15", 9.0, 1),
        ]
    ):
        raw_p = 0.12 if y == 1 else 0.08
        rows.append(
            {
                "race_id": f"20250101010{i}",
                "horse_number": 1,
                "race_date": date,
                "odds": odds,
                "target_win": y,
                "win_payout": 800.0 if y == 1 else 0.0,
                "fold_id": 1,
                "pred_proba_deploy": raw_p,
                "pred_proba_deploy_calibrated": raw_p,
            }
        )
    return pd.DataFrame(rows)


def _sample_purchased() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["202501010100", "202501010101"],
            "race_date": ["2025-01-15", "2025-02-10"],
            "bet_amount": [1000, 1000],
            "payout": [0, 2000],
            "profit": [-1000, 1000],
            "is_hit": [0, 1],
            "bet_type": ["win", "win"],
            "horse_number": [1, 1],
            "horse_number_2": [0, 0],
            "horse_number_3": [0, 0],
            "settlement_outcome": ["settled", "settled"],
            "predicted_probability": [0.1, 0.2],
            "expected_return_index": [1.1, 1.2],
            "implied_odds": [10.0, 8.0],
            "odds_at_decision": [10.0, 8.0],
            "final_odds": [10.0, 8.0],
            "odds_at_decision_source": ["legacy", "legacy"],
            "clv": [0.0, 0.0],
            "ev_band": ["1.10-1.25", "1.10-1.25"],
            "odds_band": ["5.0-10", "5.0-10"],
            "purchase_status": ["purchased", "purchased"],
            "window": ["performance_audit", "performance_audit"],
        }
    )


def test_evaluate_rescore_gate_passes_clean_frame() -> None:
    frame = _sample_rescore_frame()
    gate = evaluate_rescore_gate(frame, expected_races=5)
    assert gate["rescore_failure_rows"] == 0
    assert gate["pass"] is True


def test_evaluate_monthly_score_drift_returns_months() -> None:
    drift = evaluate_monthly_score_drift(_sample_rescore_frame())
    assert len(drift["months"]) >= 3
    assert "drift_summary" in drift


def test_evaluate_preset_calibration_ab_runs() -> None:
    frame = _sample_rescore_frame()
    purchased = _sample_purchased()
    caches: dict[PresetKey, pd.DataFrame] = {
        "standard": purchased,
        "focus": purchased,
        "defensive": purchased,
    }
    result = evaluate_preset_calibration_ab(frame, caches)
    assert result["preset_proxy_scenarios"]
    assert result["global_recalibration"]


def test_evaluate_odds_band_scale_ab_runs() -> None:
    frame = _sample_rescore_frame()
    result = evaluate_odds_band_scale_ab(frame, base_score_col=DEPLOY_CALIBRATED_COLUMN)
    assert result["scenarios"]


def test_evaluate_phase1_exit_gates_structure() -> None:
    gates = evaluate_phase1_exit_gates(
        rescore_gate={"pass": True, "n_races": 4961},
        decision_roi_h8={"presets": []},
    )
    assert gates["gate1_rescore_failure_0pct"]["pass"] is True
    assert gates["phase1_complete"] is True


def test_run_l4_phase1_with_fixtures(tmp_path: Path) -> None:
    rescore_path = tmp_path / "rescore.csv"
    oof_path = tmp_path / "oof.csv"
    cache_root = tmp_path / "cache"
    cache_root.mkdir()

    rescore = _sample_rescore_frame()
    # 月次ごとに勝ち馬が載るよう race_id を増やす
    extra_rows = []
    for i in range(6):
        extra_rows.append(
            {
                "race_id": f"20250102020{i}",
                "horse_number": 2,
                "race_date": f"2025-0{(i % 3) + 1}-15",
                "odds": 10.0,
                "target_win": 1,
                "win_payout": 1000.0,
                "fold_id": 1,
                "pred_proba_deploy": 0.15,
                "pred_proba_deploy_calibrated": 0.15,
            }
        )
    rescore = pd.concat([rescore, pd.DataFrame(extra_rows)], ignore_index=True)
    rescore_path.write_text(rescore.to_csv(index=False), encoding="utf-8")
    oof = rescore.copy()
    oof["pred_proba_calibrated"] = oof[DEPLOY_CALIBRATED_COLUMN]
    oof_path.write_text(oof.to_csv(index=False), encoding="utf-8")

    purchased = _sample_purchased()
    for fname in (
        "standard_purchased_v3_cache.csv",
        "focus_purchased_v3_cache.csv",
        "defensive_purchased_v3_cache.csv",
    ):
        purchased.to_csv(cache_root / fname, index=False)

    json_path = tmp_path / "out.json"
    md_path = tmp_path / "out.md"
    artifact = run_l4_phase1_capability(
        rescore_path=rescore_path,
        oof_path=oof_path,
        cache_root=cache_root,
        json_path=json_path,
        md_path=md_path,
    )
    assert artifact["status"] in {"phase1_complete", "phase1_partial"}
    assert json_path.is_file()
    assert md_path.is_file()
