"""COMP-P1 manifest · eval の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.stage1_comp_p1_archetype_eval import filter_oof_to_date_window
from vanguard.analysis.stage1_comp_p1_archetype_manifest import (
    COMP_P1_ARCHETYPE_DEFINITIONS,
    COMP_P1_LANE_ID,
    COMP_P1_OPTUNA_ARCHETYPE_IDS,
    archetype_definition,
    build_comp_p1_archetype_manifest,
    write_comp_p1_archetype_manifest,
)
from vanguard.analysis.stage1_comp_p1_archetype_optuna import run_comp_p1_archetype_baseline


def test_build_comp_p1_manifest_has_six_archetypes() -> None:
    payload = build_comp_p1_archetype_manifest()
    assert payload["lane_id"] == COMP_P1_LANE_ID
    archetypes = payload["archetypes"]
    assert isinstance(archetypes, list)
    assert len(archetypes) == 6
    optuna_ids = payload["optuna_archetype_ids"]
    assert isinstance(optuna_ids, list)
    assert optuna_ids == list(COMP_P1_OPTUNA_ARCHETYPE_IDS)


def test_archetype_definition_roundtrip() -> None:
    for definition in COMP_P1_ARCHETYPE_DEFINITIONS:
        loaded = archetype_definition(definition.archetype_id)
        assert loaded.eval_mode == definition.eval_mode
        assert loaded.optuna_enabled == definition.optuna_enabled


def test_write_manifest_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "comp_p1_archetype_manifest.json"
    write_comp_p1_archetype_manifest(path=out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["fixed_standard"]["mutation_forbidden"] is True
    assert out.is_file()


def test_filter_oof_to_date_window() -> None:
    import pandas as pd

    df = pd.DataFrame(
        {
            "race_date": ["2025-01-15", "2025-09-01", "2026-01-01"],
            "race_id": ["a", "b", "c"],
        }
    )
    sliced = filter_oof_to_date_window(df, start="2025-01-01", end="2025-08-31")
    assert len(sliced) == 1
    assert sliced.iloc[0]["race_id"] == "a"


def test_at04_baseline_from_hybrid_json(tmp_path: Path) -> None:
    hybrid = tmp_path / "hybrid.json"
    hybrid.write_text(
        json.dumps(
            {
                "presets": [
                    {
                        "key": "standard",
                        "purchase_rate": 0.11,
                        "roi": 0.923,
                        "n_bets": 100,
                        "total_profit": -1000,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    artifact = run_comp_p1_archetype_baseline(
        archetype_id="AT-04",
        output_root=tmp_path / "out",
        hybrid_json=hybrid,
    )
    assert artifact["optuna_enabled"] is False
    baseline = artifact["baseline"]
    assert baseline["n_bets"] == 100
    assert baseline["optuna_skipped"] is True


def test_unknown_archetype_raises() -> None:
    with pytest.raises(KeyError):
        archetype_definition("AT-99")
