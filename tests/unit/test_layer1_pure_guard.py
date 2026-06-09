"""Layer1 純粋レーン: 禁止 JSON の読込と違反検出."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.features import LAYER1_PURE_CODE_EXCLUDED_FEATURES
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
    exact, prefixes, allowed = load_layer1_banned_spec(p)
    assert exact == frozenset({"a", "b"})
    assert prefixes == ("pre_",)
    assert allowed == frozenset()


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
    exact, prefixes, allowed = load_layer1_banned_spec(path)
    assert "log_odds" in exact
    assert "rank_ratio" in exact
    assert "implied_" in prefixes
    assert "implied_prob_delta_t2_t6" in allowed


def test_repo_banned_json_covers_code_excluded_features() -> None:
    """コード側ホワイトリスト除外と禁止 JSON の exact/接頭辞が食い違わないこと."""
    path = _REPO_ROOT / "configs/layer1_pure/banned_feature_columns.json"
    exact, prefixes, _allowed = load_layer1_banned_spec(path)
    for name in LAYER1_PURE_CODE_EXCLUDED_FEATURES:
        assert name in exact or any(name.startswith(p) for p in prefixes), name


def test_get_feature_columns_layer1_pure_strips_market_proxies() -> None:
    from vanguard.analysis.features import get_feature_columns

    base = get_feature_columns()
    pure = get_feature_columns(layer1_pure=True)
    assert "ability_vs_market" in base
    assert "ability_vs_market" not in pure
    assert "extra_eval_x_odds_rank" not in pure
    syn_base = get_feature_columns(include_synthetic=True)
    syn_pure = get_feature_columns(include_synthetic=True, layer1_pure=True)
    assert "market_consensus" in syn_base
    assert "market_consensus" not in syn_pure
    assert "odds_deviation" not in syn_pure
    assert "weather_ord" in syn_pure


def test_rank_ratio_not_in_layer1_pure_feature_columns() -> None:
    """P2: rank_ratio は Portfolio 専用であり Layer1 学習列に入らないこと."""
    from vanguard.analysis.features import get_feature_columns

    pure = get_feature_columns(layer1_pure=True, include_synthetic=True, expanded=True, tier2=True)
    assert "rank_ratio" not in pure
    assert "odds_rank_ratio" not in pure
    path = _REPO_ROOT / "configs/layer1_pure/banned_feature_columns.json"
    assert_layer1_training_columns_pure(pure, banned_path=path)


def test_p9_race_meta_outputs_not_in_layer1_pure() -> None:
    """P9: race-meta 出力 prefix が Layer1 純粋列に混入しないこと."""
    from vanguard.analysis.features import get_feature_columns

    pure = get_feature_columns(layer1_pure=True, include_synthetic=True, expanded=True, tier2=True)
    for col in pure:
        assert not col.startswith("pace_scenario_prob_")
        assert not col.startswith("track_bias_pred_")
    path = _REPO_ROOT / "configs/layer1_pure/banned_feature_columns.json"
    _exact, prefixes, _allowed = load_layer1_banned_spec(path)
    assert "pace_scenario_prob_" in prefixes
    assert "track_bias_pred_" in prefixes


def test_assert_pure_ok_empty_ban(tmp_path: Path) -> None:
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"exact": [], "prefixes": []}), encoding="utf-8")
    assert_layer1_training_columns_pure(["f1", "f2"], banned_path=p)
