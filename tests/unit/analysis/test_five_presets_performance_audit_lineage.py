"""五プリセット性能監査のコンポーネント識別子メタデータ."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from vanguard.analysis.five_presets_performance_audit import (
    MODEL_ID,
    PRESET_VERSION_BY_KEY,
    PerformanceAuditConfig,
    _build_frontmatter,
    _build_summary_json,
    build_performance_audit_lineage,
)
from vanguard.analysis.standard_v3_backtest_review import BacktestReviewArtifact


def _minimal_artifact() -> BacktestReviewArtifact:
    return cast(
        BacktestReviewArtifact,
        {
            "presets": [
                {"key": "standard", "label": "標準", "selector_mode": "milp"},
                {"key": "conservative", "label": "保守", "selector_mode": "greedy"},
                {"key": "diversified", "label": "分散", "selector_mode": "greedy"},
                {"key": "aggressive", "label": "積極", "selector_mode": "greedy"},
                {"key": "gamble", "label": "勝負", "selector_mode": "milp"},
            ]
        },
    )


def test_build_performance_audit_lineage_includes_model_and_preset_versions(tmp_path: Path) -> None:
    params_toml = tmp_path / "best_portfolio_config.toml"
    params_toml.write_text("w_win = 1.0\n", encoding="utf-8")
    oof_path = tmp_path / "oof_predictions_full.csv"
    oof_path.write_text("race_id,race_date\n", encoding="utf-8")
    cfg = PerformanceAuditConfig(params_toml=params_toml, oof_path=oof_path)
    artifact = _minimal_artifact()

    lineage = build_performance_audit_lineage(cfg=cfg, artifact=artifact)

    assert lineage["model"]["model_id"] == MODEL_ID
    assert lineage["model"]["artifact_hash"] is not None
    assert lineage["calibration"]["calibrator_id"] == "bet_type_calibrators_v2c"
    assert len(lineage["comparison_targets"]) == 5
    standard = next(row for row in lineage["comparison_targets"] if row["preset_id"] == "standard")
    assert standard["preset_version"] == PRESET_VERSION_BY_KEY["standard"]
    assert standard["selector_id"] == "milp_portfolio_selector"
    assert standard["config_hash"] == lineage["config"]["hash"]
    gamble = next(row for row in lineage["comparison_targets"] if row["preset_id"] == "gamble")
    assert gamble["selector_id"] == "milp_portfolio_selector"


def test_frontmatter_and_summary_json_include_structured_components(tmp_path: Path) -> None:
    params_toml = tmp_path / "best_portfolio_config.toml"
    params_toml.write_text("w_win = 1.0\n", encoding="utf-8")
    oof_path = tmp_path / "oof_predictions_full.csv"
    oof_path.write_text("race_id,race_date\n", encoding="utf-8")
    cfg = PerformanceAuditConfig(params_toml=params_toml, oof_path=oof_path)
    artifact = cast(
        BacktestReviewArtifact,
        {
            **_minimal_artifact(),
            "presets": [
                *cast(list[object], _minimal_artifact()["presets"]),
            ],
            "longterm": {
                "presets": [
                    {"key": "standard", "roi": 1.2, "purchase_rate": 0.2, "max_drawdown": -0.1, "n_bets": 100},
                ]
            },
        },
    )
    lineage = build_performance_audit_lineage(cfg=cfg, artifact=artifact)
    frontmatter = _build_frontmatter(
        review_id="test_review",
        artifact=artifact,
        coverage={"actual_data_end": "2026-02-28"},
        cfg=cfg,
        lineage=lineage,
    )
    summary = _build_summary_json("test_review", artifact, lineage)

    assert 'review_type: "performance_audit"' in frontmatter
    assert "model_id: v2c_baseline" in frontmatter
    assert "preset_version:" in frontmatter
    assert "selector_id:" in frontmatter
    assert "config_hash:" in frontmatter
    model = cast(dict[str, object], summary["model"])
    presets = cast(list[dict[str, object]], summary["presets"])
    assert model["model_id"] == MODEL_ID
    assert presets[0]["preset_version"] == PRESET_VERSION_BY_KEY["standard"]
