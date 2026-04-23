"""Layer1 純粋レーン: 禁止 JSON の読込と違反検出."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
    load_layer1_banned_spec,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]


def test_load_layer1_banned_spec(tmp_path: Path) -> None:
    p = tmp_path / "b.json"
    p.write_text(
        json.dumps({"exact": [" a ", "b"], "prefixes": ["pre_", ""]}),
        encoding="utf-8",
    )
    exact, prefixes = load_layer1_banned_spec(p)
    assert exact == frozenset({"a", "b"})
    assert prefixes == ("pre_",)


def test_collect_violations_exact_and_prefix(tmp_path: Path) -> None:
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"exact": ["bad"], "prefixes": ["implied_"]}), encoding="utf-8")
    cols = ["ok", "bad", "implied_prob", "fine"]
    bad = collect_layer1_pure_violations(cols, banned_path=p)
    assert "bad (exact)" in bad
    assert any("implied_prob" in x for x in bad)


def test_assert_pure_raises(tmp_path: Path) -> None:
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"exact": ["f1"], "prefixes": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="layer1_pure"):
        assert_layer1_training_columns_pure(["f1", "f2"], banned_path=p)


def test_repo_default_banned_feature_columns_json_loads() -> None:
    path = _REPO_ROOT / "configs/layer1_pure/banned_feature_columns.json"
    assert path.is_file()
    exact, prefixes = load_layer1_banned_spec(path)
    assert "log_odds" in exact
    assert "implied_" in prefixes


def test_assert_pure_ok_empty_ban(tmp_path: Path) -> None:
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"exact": [], "prefixes": []}), encoding="utf-8")
    assert_layer1_training_columns_pure(["f1", "f2"], banned_path=p)
