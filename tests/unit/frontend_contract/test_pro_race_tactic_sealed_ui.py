"""PR-P2-7: frontend 封印 tactic UI 契約 (Node スクリプト経由)."""

from __future__ import annotations

import subprocess
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]


def test_pro_race_tactic_sealed_ui_contract() -> None:
    script = _REPO / "scripts/ci/check_pro_race_tactic_sealed_ui.mjs"
    result = subprocess.run(["node", str(script)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout
