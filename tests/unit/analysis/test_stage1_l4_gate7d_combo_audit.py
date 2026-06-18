"""PG-L4-7d ゲート束 + MILP 組合せ監査の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    DEFAULT_GATE7D_FOCUS69_JSON,
    DEFAULT_GATE7D_FPA015_JSON,
    load_gate7d_bundle_from_json,
)


def test_load_gate7d_bundle_from_fpa015_artifact() -> None:
    """PG-L4-7d FPA015 完走 JSON から best #21 の 3 系ゲート束を読み込めること."""
    configs, meta = load_gate7d_bundle_from_json(
        DEFAULT_GATE7D_FPA015_JSON,
        trial_number=21,
    )
    assert len(configs) == 3
    assert meta["gate7d_trial"] == 21
    assert configs["standard"].to_dict()


def test_load_gate7d_bundle_from_focus69_artifact() -> None:
    """PG-L4-7d focus69 完走 JSON から best #44 の 3 系ゲート束を読み込めること."""
    configs, meta = load_gate7d_bundle_from_json(
        DEFAULT_GATE7D_FOCUS69_JSON,
        trial_number=44,
    )
    assert len(configs) == 3
    assert meta["gate7d_trial"] == 44


def test_load_gate7d_bundle_from_trial_summaries(tmp_path: Path) -> None:
    """trial_summaries からゲート束を復元できること."""
    payload = {
        "lane_id": "PG-L4-7d",
        "milp_input": "test",
        "trial_summaries": [
            {
                "trial": 7,
                "params": {
                    "standard_min_eri": 0.1,
                    "standard_max_tickets": 10,
                    "focus_min_eri": 0.2,
                    "focus_max_tickets": 5,
                    "defensive_min_eri": 0.3,
                    "defensive_max_tickets": 3,
                },
            }
        ],
    }
    path = tmp_path / "gate7d.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    configs, meta = load_gate7d_bundle_from_json(path, trial_number=7)
    assert len(configs) == 3
    assert meta["gate7d_trial"] == 7
