"""COMP-P2 DEF-03 layer-3 manifest の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import (
    COMP_P2_DEF03_DEFINITIONS,
    COMP_P2_LANE_ID,
    COMP_P2_OPTUNA_VARIANT_IDS,
    build_comp_p2_def03_layer3_manifest,
    def03_definition,
    write_comp_p2_def03_layer3_manifest,
)


def test_build_comp_p2_manifest_has_seven_variants() -> None:
    payload = build_comp_p2_def03_layer3_manifest()
    assert payload["lane_id"] == COMP_P2_LANE_ID
    variants = payload["variants"]
    assert isinstance(variants, list)
    assert len(variants) == 7
    optuna_ids = payload["optuna_variant_ids"]
    assert isinstance(optuna_ids, list)
    assert optuna_ids == list(COMP_P2_OPTUNA_VARIANT_IDS)


def test_def03_definition_roundtrip() -> None:
    for definition in COMP_P2_DEF03_DEFINITIONS:
        loaded = def03_definition(definition.variant_id)
        assert loaded.eval_mode == definition.eval_mode
        assert loaded.optuna_enabled is True


def test_write_manifest_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "comp_p2_def03_layer3_manifest.json"
    write_comp_p2_def03_layer3_manifest(path=out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["target_ui_slot"]["pro_race_tactic"] == "defensive"
    assert payload["fixed_standard"]["mutation_forbidden"] is True
    assert out.is_file()


def test_unknown_variant_raises() -> None:
    with pytest.raises(KeyError):
        def03_definition("DEF-03-Z")
