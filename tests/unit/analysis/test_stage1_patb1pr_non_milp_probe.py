"""PATB-1PR 非 MILP プローブの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_patb1pr_non_milp_probe import (
    PATB1PR_P3_JACCARD_MAX,
    _normalize_budget_from_remediation_json,
    _overlap_vs_reference,
    _selector_mode_from_remediation_json,
)


def test_normalize_budget_from_remediation_json(tmp_path: Path) -> None:
    payload = {"standard": {"portfolio_levers": {"normalize_budget_jpy": 2500}}}
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _normalize_budget_from_remediation_json(path) == 2500


def test_selector_mode_from_remediation_json(tmp_path: Path) -> None:
    payload = {"standard": {"selector_mode": "greedy"}}
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _selector_mode_from_remediation_json(path) == "greedy"


def test_overlap_vs_reference_empty() -> None:
    import pandas as pd

    empty = pd.DataFrame()
    result = _overlap_vs_reference(empty, empty, label="steady")
    assert result["p3_pass"] is True
    assert result["jaccard"] == 0.0 or result["jaccard"] is None or result["jaccard"] <= PATB1PR_P3_JACCARD_MAX
