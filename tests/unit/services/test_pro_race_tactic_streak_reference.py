"""PRO 戦術別最大連敗指標ローダーの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.services.pro_race_tactic_streak_reference import load_pro_race_tactic_streak_reference


def test_load_streak_reference_maps_diversified_key(tmp_path: Path) -> None:
    """dashboard の diversified キーを PRO 戦術 diversify に写すこと."""
    dashboard = tmp_path / "performance_dashboard.json"
    dashboard.write_text(
        json.dumps(
            {
                "preset_streak_reference": {
                    "available": True,
                    "reason": "ok",
                    "note": "test",
                    "rows": [
                        {
                            "key": "diversified",
                            "label": "分散",
                            "max_losing_streak_bets": 78,
                            "max_losing_streak_races": 20,
                            "longest_slump_days": 134,
                        }
                    ],
                }
            }
        ),
        encoding="utf-8",
    )
    ref = load_pro_race_tactic_streak_reference(dashboard_path=dashboard)
    assert ref.available is True
    assert ref.rows[0].key == "diversify"
    assert ref.rows[0].max_losing_streak_races == 20


def test_load_streak_reference_missing_file() -> None:
    """ファイルが無いとき available=False になること."""
    ref = load_pro_race_tactic_streak_reference(dashboard_path=Path("/nonexistent/performance_dashboard.json"))
    assert ref.available is False
    assert ref.reason == "performance_dashboard_missing"
