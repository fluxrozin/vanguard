"""Layer1 feature manifest 監査 — E1-short の future_info conditional_pass 根拠."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

from vanguard.analysis.features import LAYER1_PURE_CODE_EXCLUDED_FEATURES, get_feature_columns
from vanguard.analysis.profitability_runner import ProfitabilityConfig, load_config

APPROACH = "layer1_feature_manifest_audit"
APPROACH_VERSION = "layer1_feature_manifest_audit_v1"

DEFAULT_MANIFEST_JSON = Path("artifacts/monitoring/layer1_feature_manifest_audit_20260602.json")
DEFAULT_MANIFEST_MD = Path("docs/analysis/evidence/layer1_feature_manifest_audit_20260602.md")

DEFAULT_BASELINE_CONFIG_BY_WINDOW: dict[str, Path] = {
    "2023_2024": Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024.toml"),
    "2024_2025": Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025.toml"),
}

POPULARITY_FEATURE_NAMES: frozenset[str] = frozenset({"popularity", "prev_oa_popularity_shift"})

ODDS_MARKET_FEATURE_NAMES: frozenset[str] = frozenset(
    LAYER1_PURE_CODE_EXCLUDED_FEATURES
    | {
        "ability_vs_market",
        "extra_eval_vs_market",
        "extra_eval_x_odds_rank",
    }
)

E1_SHORT_FUTURE_INFO_RATIONALE = (
    "E1-short: pred_proba は legacy Layer1 walk-forward のまま。"
    "baseline TOML で include_odds=true のため odds/popularity 系特徴量が Layer1 学習に含まれる。"
    "購入判断 odds のみ t6 化済みだが pred_proba 生成入力の未来情報リスクは残る。"
    "§10.1 future_information=conditional_pass。E1b-full (use_pre_race_odds_t6_for_layer1) が必要。"
)


class Layer1WindowManifest(TypedDict):
    window: str
    run_name: str
    config_path: str
    include_odds: bool
    layer1_pure: bool
    use_pre_race_odds_t6_for_layer1: bool
    uses_odds_features: bool
    uses_popularity_features: bool
    odds_feature_columns: list[str]
    popularity_feature_columns: list[str]
    legacy_odds_derived_features_present: bool
    layer1_feature_column_count: int


class Layer1FeatureManifestAuditArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    baseline_config_by_window: dict[str, str]
    windows: list[Layer1WindowManifest]
    e1_short_future_info_rationale: str
    e1b_full_required: bool
    e1b_full_remediation: str


def _feature_columns_for_config(cfg: ProfitabilityConfig) -> list[str]:
    return get_feature_columns(
        include_odds=cfg.model.include_odds,
        expanded=cfg.model.include_expanded,
        tier2=cfg.model.tier2,
        include_structured_comment=cfg.model.include_structured_comment,
        include_structured_comment_split=cfg.model.include_structured_comment_split,
        include_mining=cfg.model.include_mining,
        include_burden=cfg.model.include_burden,
        include_cross=cfg.model.include_cross,
        include_sire_stats=cfg.model.include_sire_stats,
        include_synthetic=cfg.model.include_synthetic,
        include_prev_k_pilot=cfg.model.include_prev_k_pilot,
        include_prev_scalar_block=cfg.model.include_prev_scalar_block,
        include_interval_days=cfg.model.include_interval_days,
        include_prev_position=cfg.model.include_prev_position,
        include_prev_last_3f=cfg.model.include_prev_last_3f,
        include_prev_speed_nishida=cfg.model.include_prev_speed_nishida,
        include_prev_loss_block=cfg.model.include_prev_loss_block,
        include_prev_loss_pace=cfg.model.include_prev_loss_pace,
        include_prev_loss_normal=cfg.model.include_prev_loss_normal,
        include_prev_loss_position=cfg.model.include_prev_loss_position,
        include_prev_loss_trouble=cfg.model.include_prev_loss_trouble,
        include_prev_loss_track_bias=cfg.model.include_prev_loss_track_bias,
        include_prev_loss_condition=cfg.model.include_prev_loss_condition,
        include_prev_loss_counts=cfg.model.include_prev_loss_counts,
        include_body_weight_z_3runs=cfg.run.include_body_weight_z_3runs,
        include_jockey_change_direction=cfg.run.include_jockey_change_direction,
        include_distance_change_signed=cfg.run.include_distance_change_signed,
        include_style_consistency=cfg.run.include_style_consistency,
        include_rest_pattern=cfg.run.include_rest_pattern,
        include_prev_time_delta=cfg.run.include_prev_time_delta,
        include_form_peak_index=cfg.run.include_form_peak_index,
        include_horse_pagerank=cfg.model.include_horse_pagerank,
        include_horse_nmf=cfg.model.include_horse_nmf,
        include_odds_trajectory_t2_to_t6=cfg.model.include_odds_trajectory_t2_to_t6,
        layer1_pure=cfg.model.layer1_pure,
    )


def build_layer1_window_manifest(*, window: str, config_path: Path) -> Layer1WindowManifest:
    cfg = load_config(config_path)
    cols = _feature_columns_for_config(cfg)
    odds_cols = sorted(c for c in cols if c in ODDS_MARKET_FEATURE_NAMES)
    pop_cols = sorted(c for c in cols if c in POPULARITY_FEATURE_NAMES)
    uses_odds = bool(odds_cols) or cfg.model.include_odds
    uses_pop = bool(pop_cols) or cfg.model.include_odds
    legacy_derived = uses_odds and not cfg.model.use_pre_race_odds_t6_for_layer1
    return {
        "window": window,
        "run_name": cfg.run.name,
        "config_path": str(config_path),
        "include_odds": cfg.model.include_odds,
        "layer1_pure": cfg.model.layer1_pure,
        "use_pre_race_odds_t6_for_layer1": cfg.model.use_pre_race_odds_t6_for_layer1,
        "uses_odds_features": uses_odds,
        "uses_popularity_features": uses_pop,
        "odds_feature_columns": odds_cols,
        "popularity_feature_columns": pop_cols,
        "legacy_odds_derived_features_present": legacy_derived,
        "layer1_feature_column_count": len(cols),
    }


def build_layer1_feature_manifest_audit_artifact(
    *,
    config_by_window: dict[str, Path] | None = None,
) -> Layer1FeatureManifestAuditArtifact:
    resolved = config_by_window or DEFAULT_BASELINE_CONFIG_BY_WINDOW
    windows: list[Layer1WindowManifest] = []
    for window, path in resolved.items():
        if not path.is_file():
            msg = f"baseline TOML が存在しない: {path}"
            raise FileNotFoundError(msg)
        windows.append(build_layer1_window_manifest(window=window, config_path=path))

    e1b_required = any(row["legacy_odds_derived_features_present"] for row in windows)
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "baseline_config_by_window": {k: str(v) for k, v in resolved.items()},
        "windows": windows,
        "e1_short_future_info_rationale": E1_SHORT_FUTURE_INFO_RATIONALE,
        "e1b_full_required": e1b_required,
        "e1b_full_remediation": (
            "profitability_runner.ModelConfig.use_pre_race_odds_t6_for_layer1=true で "
            "walk-forward OOF を再生成し baseline_t6 を E1b-full 凍結する"
        ),
    }


def render_layer1_feature_manifest_audit_markdown(artifact: Layer1FeatureManifestAuditArtifact) -> str:
    e1b_required = artifact["e1b_full_required"]
    if e1b_required:
        intro = "E1-short の `future_information=conditional_pass` 根拠を機械的に示す。"
        status_heading = "## E1-short 根拠"
        status_body = [artifact["e1_short_future_info_rationale"], ""]
    else:
        intro = (
            "E1b-full: 全窓で `use_pre_race_odds_t6_for_layer1=true` かつ legacy odds 由来特徴量なし。"
            "§10.1 future_information は G2 設計監査で合格。"
        )
        status_heading = "## E1b-full 状態"
        status_body = [
            "全 baseline 窓で `legacy_odds_derived_features_present=false`。",
            "pred_proba 生成入力は pre-race t6 観測のみの前提。",
            "正本: `docs/analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md`",
            "",
        ]

    lines = [
        "# Layer1 feature manifest 監査",
        "",
        intro,
        "",
        status_heading,
        "",
        *status_body,
        f"**E1b-full 必須**: `{e1b_required}`",
        "",
    ]
    if e1b_required:
        lines.extend([artifact["e1b_full_remediation"], ""])
    lines.extend(
        [
            "",
            "## 窓別 manifest",
            "",
            "| 窓 | include_odds | layer1_pure | t6 Layer1 | odds 特徴量 | popularity 特徴量 | legacy odds 由来 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in artifact["windows"]:
        lines.append(
            f"| {row['window']} | {row['include_odds']} | {row['layer1_pure']} | "
            f"{row['use_pre_race_odds_t6_for_layer1']} | "
            f"{row['uses_odds_features']} | {row['uses_popularity_features']} | "
            f"{row['legacy_odds_derived_features_present']} |"
        )
    lines.extend(["", "## odds / popularity 列", ""])
    for row in artifact["windows"]:
        lines.extend(
            [
                f"### {row['window']} ({row['run_name']})",
                "",
                f"- config: `{row['config_path']}`",
                f"- odds 列: `{', '.join(row['odds_feature_columns']) or '(なし)'}`",
                f"- popularity 列: `{', '.join(row['popularity_feature_columns']) or '(なし)'}`",
                f"- Layer1 特徴量数: {row['layer1_feature_column_count']}",
                "",
            ]
        )
    return "\n".join(lines)


def write_layer1_feature_manifest_audit_artifact(
    *,
    json_path: Path = DEFAULT_MANIFEST_JSON,
    md_path: Path = DEFAULT_MANIFEST_MD,
    config_by_window: dict[str, Path] | None = None,
) -> Layer1FeatureManifestAuditArtifact:
    artifact = build_layer1_feature_manifest_audit_artifact(config_by_window=config_by_window)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_layer1_feature_manifest_audit_markdown(artifact), encoding="utf-8")
    return artifact
