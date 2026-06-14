"""現行標準 + 四戦術 (5 preset) の指南書準拠長期 BT 比較レビュー."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, cast

import structlog

if TYPE_CHECKING:
    from vanguard.analysis.stage1_deploy_remediation import DeployRemediationConfig

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.performance_dashboard_perf4 import compute_model_metrics_from_oof
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.standard_v3_backtest_review import (
    BacktestReviewArtifact,
    _compute_ece_from_calibration_bins,
    _guide_coverage_flags,
    compute_race_wise_auc_metrics,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_backtest_review import _attach_equity_svg_files
from vanguard.analysis.standard_v3_unified_comparison import (
    PRO_PRESET_SLOTS,
    UnifiedLongtermArtifact,
    UnifiedPresetSlot,
    build_unified_longterm_artifact,
    collect_unified_quad_run,
    save_unified_longterm_artifact,
)

logger = structlog.get_logger()

REPORTING_GUIDE_PATH = "docs/guide/backtest_reporting_guide.md"
REVIEW_APPROACH_VERSION = "pro_preset_quint_backtest_review_v2_full"
APPROACH_VERSION = "pro_preset_quint_longterm_v1"

PRO_COLUMN_ORDER: tuple[tuple[str, str], ...] = tuple((s.key, s.label) for s in PRO_PRESET_SLOTS)
U4_APPROACH_VERSION = "u4_production_lineup_longterm_v1"
U4_COLUMN_ORDER: tuple[tuple[str, str], ...] = ()  # build 時に解決


def _unified_slots_from_u4() -> tuple[UnifiedPresetSlot, ...]:
    from vanguard.analysis.u4_production_lineup_audit import U4_PRODUCTION_LINEUP_SLOTS

    return tuple(
        UnifiedPresetSlot(key=slot.key, label=slot.label, kind="experiment") for slot in U4_PRODUCTION_LINEUP_SLOTS
    )


def build_u4_production_backtest_review_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    base_params: PortfolioParams | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    remediation: DeployRemediationConfig | None = None,
) -> BacktestReviewArtifact:
    """U4 本番ラインアップ (標準+集中+守備) の長期 BT + 指南書拡張指標."""
    from vanguard.analysis.u4_production_lineup_audit import collect_u4_production_audit_run

    cfg = config or LongtermRunConfig()
    slots = _unified_slots_from_u4()
    run = collect_u4_production_audit_run(
        window_to_path=window_to_path,
        params_toml=params_toml,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        config=cfg,
        remediation=remediation,
    )
    longterm = build_unified_longterm_artifact(
        collection=run,
        params_toml=params_toml,
        config=cfg,
        slots=slots,
        note=(
            "U4 本番ラインアップ: 標準 (ワイド除外) + 集中 (gamble_v1) + 守備 (def_s2_wide_exclude)。"
            "同一 OOF・予算正規化・実験パイプライン (preset_experiment + audit)。"
            "比較設計 F: 系全体 (モデル + プリセット + ゲート) として比較。"
        ),
    )
    longterm["approach"] = "u4_production_lineup"
    longterm["approach_version"] = U4_APPROACH_VERSION

    oof_paths = tuple(run.resolved.values())
    model_base = compute_model_metrics_from_oof(oof_paths=oof_paths)
    race_wise = compute_race_wise_auc_metrics(window_to_path=run.resolved)
    cal_bins = [
        as_dict(item)
        for item in as_list(model_base.get("calibration_bins"))
        if isinstance(model_base, dict) and isinstance(item, dict)
    ]
    ece = _compute_ece_from_calibration_bins(cal_bins)

    return cast(
        BacktestReviewArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach_version": REVIEW_APPROACH_VERSION,
            "guide_reference": REPORTING_GUIDE_PATH,
            "longterm": longterm,
            "model_metrics": {
                "horse_level": model_base,
                "race_wise_auc": race_wise,
                "calibration_ece": ece,
                "oof_ranking": compute_oof_ranking_metrics(oof_paths=oof_paths),
            },
            "skip_metrics": run.skip_metrics,
            "payout_concentration": run.payout_concentration,
            "preset_guide_analysis": run.preset_guide_analysis,
            "preset_extended": run.preset_extended,
            "guide_comparison_stats": run.guide_comparison_stats,
            "guide_coverage": _guide_coverage_flags(),
            "unified": True,
            "column_order": [[slot.key, slot.label] for slot in _unified_slots_from_u4()],
            "comparison_design": "F",
            "comparison_purpose": "U4 本番ラインアップ性能監査 (標準+集中+守備)",
            "lineup_mode": "u4_production",
        },
    )


DEFAULT_JSON = Path("artifacts/monitoring/pro_preset_quint_longterm_phase_t_adjusted_20260609.json")
DEFAULT_REVIEW_MD = Path("docs/review/pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md")
DEFAULT_EVIDENCE_MD = Path("docs/analysis/evidence/pro_preset_quint_longterm_comparison_20260604.md")


def build_pro_quint_backtest_review_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    base_params: PortfolioParams | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
) -> BacktestReviewArtifact:
    """標準 + 四戦術 5 preset の長期 BT + 指南書拡張指標."""
    cfg = config or LongtermRunConfig()
    slots = PRO_PRESET_SLOTS
    run = collect_unified_quad_run(
        window_to_path=window_to_path,
        params_toml=params_toml,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        config=cfg,
        slots=slots,
    )
    longterm = build_unified_longterm_artifact(
        collection=run,
        params_toml=params_toml,
        config=cfg,
        slots=slots,
        note=(
            "現行 PRO 正本: 標準 (MILP) + 保守/分散/積極/勝負 (v3 TacticProfile)。"
            "同一 OOF・予算正規化・実験パイプライン (preset_experiment + audit)。"
            "比較設計 B: 系全体 (モデル + プリセット + ゲート) として比較。"
        ),
    )
    longterm["approach"] = "pro_preset_quint"
    longterm["approach_version"] = APPROACH_VERSION

    oof_paths = tuple(run.resolved.values())
    model_base = compute_model_metrics_from_oof(oof_paths=oof_paths)
    race_wise = compute_race_wise_auc_metrics(window_to_path=run.resolved)
    cal_bins = [
        as_dict(item)
        for item in as_list(model_base.get("calibration_bins"))
        if isinstance(model_base, dict) and isinstance(item, dict)
    ]
    ece = _compute_ece_from_calibration_bins(cal_bins)

    return cast(
        BacktestReviewArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach_version": REVIEW_APPROACH_VERSION,
            "guide_reference": REPORTING_GUIDE_PATH,
            "longterm": longterm,
            "model_metrics": {
                "horse_level": model_base,
                "race_wise_auc": race_wise,
                "calibration_ece": ece,
                "oof_ranking": compute_oof_ranking_metrics(oof_paths=oof_paths),
            },
            "skip_metrics": run.skip_metrics,
            "payout_concentration": run.payout_concentration,
            "preset_guide_analysis": run.preset_guide_analysis,
            "preset_extended": run.preset_extended,
            "guide_comparison_stats": run.guide_comparison_stats,
            "guide_coverage": _guide_coverage_flags(),
            "unified": True,
            "column_order": [list(pair) for pair in PRO_COLUMN_ORDER],
            "comparison_design": "B",
            "comparison_purpose": "最良選択・差異特定 (PRO 五束)",
        },
    )


def render_pro_quint_work_review_markdown(artifact: BacktestReviewArtifact) -> str:
    """5 preset 比較 docs/review Markdown (backtest_reporting_guide 完全版)."""
    from vanguard.analysis.pro_preset_quint_full_report import render_pro_quint_full_work_review_markdown

    return render_pro_quint_full_work_review_markdown(artifact)


def save_pro_quint_work_review_markdown(
    artifact: BacktestReviewArtifact,
    output_path: Path,
) -> tuple[Path, BacktestReviewArtifact]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    enriched = _attach_equity_svg_files(artifact, output_path=output_path)
    output_path.write_text(render_pro_quint_work_review_markdown(enriched), encoding="utf-8")
    return output_path, enriched


def render_pro_quint_evidence_markdown(artifact: BacktestReviewArtifact) -> str:
    """evidence: メタデータ + フルレポートへの参照 + 比較サマリー抜粋."""
    work_md = render_pro_quint_work_review_markdown(artifact)
    lt = as_dict(artifact.get("longterm"))
    summary_body = ""
    if "## 1. 比較サマリー" in work_md:
        parts = work_md.split("## 1. 比較サマリー", 1)
        if len(parts) > 1:
            tail = parts[1].split("---", 1)[0]
            summary_body = "## 1. 比較サマリー" + tail
    exec_block = ""
    if "## 2. エグゼクティブサマリー" in work_md:
        parts = work_md.split("## 2. エグゼクティブサマリー", 1)
        if len(parts) > 1:
            tail = parts[1].split("---", 1)[0]
            exec_block = "## 2. エグゼクティブサマリー" + tail
    return "\n".join(
        [
            "# Phase: 現行標準 + 四戦術 長期 OOF 決済 BT 比較",
            "",
            f"- generated_at: `{artifact.get('generated_at', '')}`",
            "- pipeline: OOF 固定 + v3 TacticProfile (PRO 五束)",
            "- comparison: 標準 vs 保守 vs 分散 vs 積極 vs 勝負",
            f"- test_period: OOF 窓 {lt.get('predictions', '')} (合算 {lt.get('oof_race_count_total', '')} レース)",
            "- sealed_test: なし (本比較は eval window 合算)",
            f"- guide: `{REPORTING_GUIDE_PATH}`",
            "",
            "## フルレポート (指南書完全版)",
            "",
            f"数値・表の正本: [`{DEFAULT_REVIEW_MD}`]({DEFAULT_REVIEW_MD})",
            "",
            "---",
            "",
            summary_body.strip(),
            "",
            exec_block.strip(),
            "",
            "---",
            "",
            "## 再現手順",
            "",
            "```bash",
            "uv run task analysis:build-pro-preset-quint-backtest-review",
            "```",
            "",
            f"- artifact: `{DEFAULT_JSON}`",
            f"- review (完全版): `{DEFAULT_REVIEW_MD}`",
            "",
            "## 採用ゲート / 判定",
            "",
            "- verdict: 合算では全系回収率 100% 未満。相対 ROI 最大は比較サマリー参照。",
            "- proceed: False (真の封印窓・DSR・ゲート後)",
            "- next_step: artifact に guide_comparison_stats が無い場合は再 BT。DSR/封印窓は別途。",
            "",
        ]
    )


def save_pro_quint_evidence_markdown(artifact: BacktestReviewArtifact, path: Path = DEFAULT_EVIDENCE_MD) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_pro_quint_evidence_markdown(artifact), encoding="utf-8")
    return path


def run_pro_quint_backtest_review(
    *,
    window_to_path: dict[str, Path],
    params_toml: Path,
    settlement_supplements: dict[str, Path],
    config: LongtermRunConfig,
    json_path: Path = DEFAULT_JSON,
    review_md: Path = DEFAULT_REVIEW_MD,
    evidence_md: Path = DEFAULT_EVIDENCE_MD,
) -> tuple[BacktestReviewArtifact, Path, Path, Path]:
    """BT 実行 → JSON / docs/review / evidence を書き出す."""
    artifact = build_pro_quint_backtest_review_artifact(
        window_to_path=window_to_path,
        params_toml=params_toml,
        settlement_supplements=settlement_supplements,
        config=config,
    )
    longterm = artifact.get("longterm")
    if isinstance(longterm, dict):
        save_unified_longterm_artifact(cast(UnifiedLongtermArtifact, longterm), json_path)
    review_path, enriched = save_pro_quint_work_review_markdown(artifact, review_md)
    review_json = review_path.with_suffix(".artifact.json")
    import json

    review_json.write_text(json.dumps(enriched, ensure_ascii=False, indent=2), encoding="utf-8")
    evidence_path = save_pro_quint_evidence_markdown(enriched, evidence_md)
    logger.info(
        "pro quint BT review 完了",
        json=str(json_path),
        review=str(review_path),
        evidence=str(evidence_path),
    )
    return enriched, json_path, review_path, evidence_path
