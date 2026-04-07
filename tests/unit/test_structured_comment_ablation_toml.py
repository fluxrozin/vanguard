"""structured_comment_ablation_toml の置換ロジック検証."""

from pathlib import Path

import pytest

from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.structured_comment_ablation_toml import (
    inject_structured_comment_custom_block,
    replace_run_section_name,
)


def test_inject_custom_block_replaces_sc_only_once() -> None:
    base = '[model]\nstructured_comment_ablation = "sc_only"\n'
    got = inject_structured_comment_custom_block(base, ["sc_confidence"])
    assert 'structured_comment_ablation = "custom"' in got
    assert 'structured_comment_keep_features = ["sc_confidence"]' in got
    assert "sc_only" not in got


def test_inject_custom_block_rejects_duplicate_sc_only() -> None:
    base = 'structured_comment_ablation = "sc_only"\nstructured_comment_ablation = "sc_only"\n'
    with pytest.raises(ValueError, match="ちょうど 1 回"):
        inject_structured_comment_custom_block(base, [])


def test_replace_run_section_name() -> None:
    base = '[run]\nname = "old"\n[model]\n'
    got = replace_run_section_name(base, "new_run")
    assert 'name = "new_run"' in got
    assert "old" not in got


def test_generated_config_loads(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[2]
    base_path = repo / "configs/backtest/unified_opt_best_t67_fsd21.toml"
    if not base_path.is_file():
        pytest.skip("ベース TOML が無い")
    text = base_path.read_text(encoding="utf-8")
    keep = ["sc_confidence", "sc_prev_excuse"]
    patched = inject_structured_comment_custom_block(text, keep)
    patched = replace_run_section_name(patched, "unit_test_p44_custom")
    p = tmp_path / "t.toml"
    p.write_text(patched, encoding="utf-8")
    cfg = load_config(p)
    assert cfg.model.structured_comment_ablation == "custom"
    assert cfg.model.structured_comment_keep_features == keep
