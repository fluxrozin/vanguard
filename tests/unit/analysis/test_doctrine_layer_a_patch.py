"""Doctrine 層 A パッチのユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.doctrine_layer_a_patch import patch_prod_weekly_with_shadow_diff


def test_patch_prod_weekly_with_shadow_diff_writes_block_and_standalone(tmp_path: Path) -> None:
    prod_path = tmp_path / "2026w23.json"
    shadow_path = tmp_path / "2026w23_shadow_kelly_full.json"
    prod_path.write_text(
        json.dumps(
            {
                "week_label": "2026w23",
                "roi_proxy_corrected": 1.05,
                "max_drawdown": -0.05,
                "n_bets": 200,
            }
        ),
        encoding="utf-8",
    )
    shadow_path.write_text(
        json.dumps(
            {
                "week_label": "2026w23",
                "roi_proxy_corrected": 1.08,
                "max_drawdown": -0.04,
                "n_bets": 210,
            }
        ),
        encoding="utf-8",
    )
    p1_diff = tmp_path / "P1" / "2026w23_staking_mode_shadow_diff.json"
    mvp_diff = tmp_path / "2026w23_staking_mode_shadow_diff.json"

    block = patch_prod_weekly_with_shadow_diff(
        prod_weekly_path=prod_path,
        shadow_weekly_path=shadow_path,
        p1_diff_output_path=p1_diff,
        mvp_weekly_diff_path=mvp_diff,
    )

    prod_payload = json.loads(prod_path.read_text(encoding="utf-8"))
    standalone = json.loads(mvp_diff.read_text(encoding="utf-8"))

    assert block["available"] is True
    assert prod_payload["staking_mode_shadow_diff"]["available"] is True
    assert abs(float(prod_payload["staking_mode_shadow_diff"]["roi_proxy_diff_pct"]) - 2.857142857) < 0.01
    assert standalone["week_label"] == "2026w23"
    assert p1_diff.is_file()
