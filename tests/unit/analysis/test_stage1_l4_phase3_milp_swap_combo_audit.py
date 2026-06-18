"""Phase 3 MILP 差し替え + FPA015 ゲート組合せ監査の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    load_defensive_v7_decouple_knobs,
    load_focus_v7_throttle_knobs,
    load_standard_v7_volume_knobs,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
STANDARD7A_JSON = REPO_ROOT / "artifacts/monitoring/stage1_l4_standard_milp_v7/stage1_l4_standard_milp_v7_optuna.json"
DEFENSIVE7C_JSON = (
    REPO_ROOT / "artifacts/monitoring/stage1_l4_defensive_milp_v7/stage1_l4_defensive_milp_v7_optuna.json"
)


def test_load_focus_v7_throttle_knobs_from_json(tmp_path: Path) -> None:
    """PG-L4-7b Optuna JSON から focus knobs を読み込めること."""
    payload = {
        "trial_summaries": [
            {
                "trial": 69,
                "focus_throttle_knobs": {"focus_min_eri_extra": 0.2},
            }
        ]
    }
    path = tmp_path / "focus_v7.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    knobs, meta = load_focus_v7_throttle_knobs(path, trial_number=69)
    assert knobs["focus_min_eri_extra"] == 0.2
    assert meta["trial"] == 69


def test_load_standard_v7_volume_knobs_from_artifact() -> None:
    """PG-L4-7a 完走 JSON から best #0 の volume knobs を読み込めること."""
    knobs, meta = load_standard_v7_volume_knobs(STANDARD7A_JSON, trial_number=0)
    assert meta["trial"] == 0
    assert knobs.max_tickets_total > 0


def test_load_defensive_v7_decouple_knobs_from_artifact() -> None:
    """PG-L4-7c 完走 JSON から best #45 の defensive knobs を読み込めること."""
    knobs, meta = load_defensive_v7_decouple_knobs(DEFENSIVE7C_JSON, trial_number=45)
    assert meta["trial"] == 45
    assert isinstance(knobs, dict)
    assert knobs.get("max_tickets_total", 0) > 0
