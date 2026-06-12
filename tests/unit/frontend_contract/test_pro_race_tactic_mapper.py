"""M-21: frontend pro-race-tactic v2/v3 mapper 契約 (Node スクリプト経由)."""

from __future__ import annotations

import subprocess
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]


def test_pro_race_tactic_mapper_contract() -> None:
    script = _REPO / "scripts/ci/check_pro_race_tactic_mapper.mjs"
    result = subprocess.run(["node", str(script)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout
