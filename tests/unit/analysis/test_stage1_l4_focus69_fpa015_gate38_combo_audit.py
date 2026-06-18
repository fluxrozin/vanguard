"""PG-L4-7b #69 + FPA015 ゲート #38 組合せ監査の単体テスト."""

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_focus69_fpa015_gate38_combo_audit import load_focus69_throttle_knobs


def test_load_focus69_throttle_knobs_from_v7_json(tmp_path: Path) -> None:
    """PG-L4-7b Optuna JSON から trial #69 の knobs を読み込めること."""
    payload = {
        "trial_summaries": [
            {
                "trial": 69,
                "focus_throttle_knobs": {
                    "focus_min_eri_extra": 0.2,
                    "focus_race_gates": {
                        "min_total_expected_profit_jpy": 0,
                        "gate_min_profit_p10_jpy": 0.0,
                        "gate_max_concentration_share": 0.38,
                        "gate_min_ticket_count": 1,
                        "min_distinct_horses": 2,
                    },
                    "focus_portfolio_levers": {
                        "normalize_budget_jpy": 2000,
                        "single_race_max_tickets_total": 5,
                        "ev_threshold_bump": 0.04,
                        "bet_type_profile": "win_heavy",
                    },
                },
            }
        ]
    }
    path = tmp_path / "v7.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    knobs, meta = load_focus69_throttle_knobs(path, trial_number=69)
    assert knobs["focus_min_eri_extra"] == 0.2
    assert meta["trial"] == 69
