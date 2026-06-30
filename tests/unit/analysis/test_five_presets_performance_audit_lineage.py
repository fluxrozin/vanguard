"""五プリセット性能監査のコンポーネント識別子メタデータ."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from vanguard.analysis.five_presets_performance_audit import (
    MODEL_ID,
    PRESET_VERSION_BY_KEY,
    PerformanceAuditConfig,
    _build_audit_executive_summary,
    _build_frontmatter,
    _build_summary_json,
    _replace_conclusion_and_reproduction_sections,
    build_performance_audit_lineage,
    format_performance_audit_task_command,
)
from vanguard.analysis.standard_v3_backtest_review import BacktestReviewArtifact
from vanguard.analysis.u4_production_lineup_audit import U4_PRESET_VERSION_BY_KEY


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
    cfg = PerformanceAuditConfig(params_toml=params_toml, oof_path=oof_path, lineup_mode="legacy_five")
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
    cfg = PerformanceAuditConfig(params_toml=params_toml, oof_path=oof_path, lineup_mode="legacy_five")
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


def test_build_u4_performance_audit_lineage_includes_focus_and_defensive(tmp_path: Path) -> None:
    """U4 本番ラインアップでは集中・守備が lineage に含まれること."""
    params_toml = tmp_path / "best_portfolio_config.toml"
    params_toml.write_text("w_win = 1.0\n", encoding="utf-8")
    oof_path = tmp_path / "oof_predictions_full.csv"
    oof_path.write_text("race_id,race_date\n", encoding="utf-8")
    cfg = PerformanceAuditConfig(params_toml=params_toml, oof_path=oof_path, lineup_mode="u4_production")
    artifact = cast(
        BacktestReviewArtifact,
        {
            "presets": [
                {"key": "standard", "label": "標準", "selector_mode": "milp"},
                {"key": "focus", "label": "集中", "selector_mode": "milp"},
                {"key": "defensive", "label": "守備", "selector_mode": "milp"},
            ],
            "lineup_mode": "u4_production",
        },
    )

    lineage = build_performance_audit_lineage(cfg=cfg, artifact=artifact)

    assert len(lineage["comparison_targets"]) == 3
    focus = next(row for row in lineage["comparison_targets"] if row["preset_id"] == "focus")
    assert focus["preset_version"] == U4_PRESET_VERSION_BY_KEY["focus"]
    assert focus["pro_race_tactic"] == "focus"
    defensive = next(row for row in lineage["comparison_targets"] if row["preset_id"] == "defensive")
    assert defensive["preset_version"] == U4_PRESET_VERSION_BY_KEY["defensive"]
    assert defensive["pro_race_tactic"] == "defensive"
    assert lineage["preset_package"]["lineup_mode"] == "u4_production"


def test_build_audit_executive_summary_deduplicates_small_sample_notes() -> None:
    """legacy_five で購入数が少ないプリセットの注記が重複しないこと."""
    preset_rows = [
        {"key": "standard", "label": "標準", "roi": 1.42, "n_bets": 835},
        {"key": "conservative", "label": "保守", "roi": 0.76, "n_bets": 13},
        {"key": "diversified", "label": "分散", "roi": 3.44, "n_bets": 16},
        {"key": "aggressive", "label": "積極", "roi": 1.12, "n_bets": 331},
        {"key": "gamble", "label": "勝負", "roi": 1.38, "n_bets": 3242},
    ]
    artifact = cast(
        BacktestReviewArtifact,
        {
            "presets": preset_rows,
            "longterm": {"presets": preset_rows},
            "lineup_mode": "legacy_five",
        },
    )
    cfg = PerformanceAuditConfig(lineup_mode="legacy_five")
    coverage = {"race_count": 4961, "actual_data_end": "2026-06-07"}

    summary = _build_audit_executive_summary(artifact, coverage, cfg)

    assert summary.count("分散は購入数 16 と極小") == 1
    assert summary.count("保守は購入数 13 と極小") == 1


def test_format_performance_audit_task_command_u4_plus_trial() -> None:
    command = format_performance_audit_task_command(
        lineup_mode="u4_plus_trial",
        review_id="20260625_u4_plus_trial_presets_performance_audit_fpa005",
    )
    assert command.startswith("uv run task analysis:run-u4-plus-trial-presets-performance-audit")
    assert "20260625_u4_plus_trial_presets_performance_audit_fpa005" in command


def test_replace_conclusion_and_reproduction_sections_uses_task_command() -> None:
    body = "\n".join(
        [
            "## 15. チェックリスト",
            "",
            "## 16. 結論・次アクション (指南書 §9 / §11)",
            "",
            "- **旧**",
            "",
            "## 17. 再現手順",
            "",
            "```bash",
            "uv run task analysis:build-pro-preset-quint-backtest-review",
            "```",
            "",
            "## 18.1 性能監査期間分解",
            "",
            "tail",
        ]
    )
    artifact = cast(
        BacktestReviewArtifact,
        {
            "comparison": {"baseline_key": "standard", "winner_by_roi": "defensive"},
            "guide_comparison_stats": {"sealed_test": {"configured": False}},
        },
    )
    cfg = PerformanceAuditConfig(lineup_mode="u4_plus_trial")
    review_id = "20260625_u4_plus_trial_presets_performance_audit_fpa005"

    updated = _replace_conclusion_and_reproduction_sections(
        body,
        review_id=review_id,
        artifact=artifact,
        cfg=cfg,
    )

    assert "build-pro-preset-quint-backtest-review" not in updated
    assert "run-u4-plus-trial-presets-performance-audit" in updated
    assert "continue_review" in updated
    assert f"docs/review/{review_id}/summary.json" in updated
    assert "## 18.1 性能監査期間分解" in updated
    assert updated.index("## 16.") < updated.index("## 17.") < updated.index("## 18.1")
