"""戦術プリセット v3 Post-O2 — standard パイプライン drift 調査."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    load_preset_backtest_milp_meta,
    portfolio_params_for_preset_milp,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import (
    DEFAULT_V2_BASELINE_PATH,
    PresetDriftRow,
    compare_cross_preset_drift,
)
from vanguard.services.tactic_profile import extract_standard_surface, is_tactic_profile_v2_enabled

logger = structlog.get_logger()

DEFAULT_PIPELINE_ARTIFACT_PATH = Path(
    "artifacts/monitoring/tactic_preset_v3_post_o2_pipeline_investigation.json",
)


class StandardParamsDiffRow(TypedDict):
    field: str
    base_value: str
    standard_surface_value: str
    changed: bool


class PipelineRootCause(TypedDict):
    id: str
    severity: Literal["primary", "secondary", "confirmed"]
    summary: str
    evidence: list[str]


@dataclass(frozen=True)
class TacticPresetV3PostO2PipelineInvestigationArtifact:
    generated_at: str
    approach: Literal["tactic_preset_v3_post_o2_pipeline"]
    params_toml: str
    v2_baseline_artifact: str
    v3_backtest_artifact: str
    tactic_profile_v2_enabled: bool
    cross_preset_drift: list[PresetDriftRow]
    standard_n_bets_rel_delta_pct: float | None
    standard_params_diff: list[StandardParamsDiffRow]
    root_causes: list[PipelineRootCause]
    m5_s63_03_note: str
    recommendations: list[str]


def _serialize_param_value(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def compare_standard_params_surface(*, base: PortfolioParams) -> list[StandardParamsDiffRow]:
    """base TOML と extract_standard_surface 後の差分 (標準 preset 経路)."""
    standard = extract_standard_surface(base)
    tracked_fields = (
        "single_race_max_bet_per_race",
        "single_race_max_tickets_total",
        "single_race_selector_mode",
        "single_race_min_expected_return_index",
        "single_race_gate_min_ticket_count",
        "single_race_objective_profit_sum_weight",
        "single_race_objective_ticket_count_weight",
        "max_bet_per_race",
    )
    rows: list[StandardParamsDiffRow] = []
    for field in tracked_fields:
        base_val = getattr(base, field)
        std_val = getattr(standard, field)
        rows.append(
            {
                "field": field,
                "base_value": _serialize_param_value(base_val),
                "standard_surface_value": _serialize_param_value(std_val),
                "changed": base_val != std_val,
            }
        )
    return rows


def build_pipeline_root_causes(
    *,
    cross_preset_drift: list[PresetDriftRow],
    standard_rel_delta_pct: float | None,
    v2_meta: dict[str, Any] | None,
    v3_meta: dict[str, Any] | None,
) -> list[PipelineRootCause]:
    """M5 / standard -67% の根因候補を整理する."""
    causes: list[PipelineRootCause] = []
    if standard_rel_delta_pct is not None and abs(standard_rel_delta_pct) >= 30.0:
        causes.append(
            {
                "id": "RC-01",
                "severity": "primary",
                "summary": "standard n_bets が v2 baseline 比で大幅減少 (StandardRuntimeProfile + 現行 MILP 経路)",
                "evidence": [
                    f"standard n_bets rel_delta={standard_rel_delta_pct:+.1f}%",
                    "v3 O1 以降: pro_race_tactic=null/standard は extract_standard_surface(base) を正本とする",
                    "v2 baseline (2026-05-29) は同一 OOF でも生成パイプライン・selector 解釈が異なる",
                ],
            }
        )

    conservative_row = next((r for r in cross_preset_drift if r["v2_key"] == "conservative"), None)
    if conservative_row is not None:
        rel = conservative_row.get("n_bets_rel_delta_pct")
        if rel is not None and abs(float(rel)) >= 15.0:
            causes.append(
                {
                    "id": "RC-02",
                    "severity": "confirmed",
                    "summary": "pipeline_wide drift — 同一 tactic キーでも n_bets が historical と乖離",
                    "evidence": [
                        f"conservative n_bets rel_delta={float(rel):+.1f}%",
                        "I5/Layer1 再設計とは独立 · preset BT パイプライン時点差が主因",
                    ],
                }
            )

    if v2_meta and v3_meta:
        v2_at = v2_meta.get("generated_at", "")
        v3_at = v3_meta.get("generated_at", "")
        causes.append(
            {
                "id": "RC-03",
                "severity": "secondary",
                "summary": "artifact 生成時刻差による baseline 比較の限界",
                "evidence": [
                    f"v2_generated_at={v2_at}",
                    f"v3_generated_at={v3_at}",
                    "H2 historical parity は同一コード再 BT で params 同等性は維持 (O2-b)",
                ],
            }
        )

    causes.append(
        {
            "id": "RC-04",
            "severity": "secondary",
            "summary": "v2 aggressive → v3 gamble + 新 aggressive への役割分離",
            "evidence": [
                "v2 selector aggressive=milp → v3 aggressive=greedy (参戦)",
                "gamble は MILP 維持 · profile 写像は単体テストで同等",
            ],
        }
    )
    return causes


def build_tactic_preset_v3_post_o2_pipeline_investigation_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    v3_artifact_path: Path = DEFAULT_ARTIFACT_PATH,
    v2_baseline_path: Path = DEFAULT_V2_BASELINE_PATH,
) -> TacticPresetV3PostO2PipelineInvestigationArtifact:
    """Post-O2 pipeline drift 調査 artifact."""
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    v2_raw: dict[str, Any] = json.loads(v2_baseline_path.read_text(encoding="utf-8"))
    v3_raw: dict[str, Any] = json.loads(v3_artifact_path.read_text(encoding="utf-8"))
    cross = compare_cross_preset_drift(v2_raw=v2_raw, v3_raw=v3_raw)
    standard_row = next((row for row in cross if row["v2_key"] == "standard"), None)
    standard_rel: float | None = None
    if standard_row is not None and standard_row["n_bets_rel_delta_pct"] is not None:
        standard_rel = float(standard_row["n_bets_rel_delta_pct"])

    base_params = load_params_from_toml(params_toml)
    params_diff = compare_standard_params_surface(base=base_params)
    _ = portfolio_params_for_preset_milp(base_params, "standard")

    v2_meta = load_preset_backtest_milp_meta(artifact_path=v2_baseline_path)
    v3_meta = load_preset_backtest_milp_meta(artifact_path=v3_artifact_path)
    root_causes = build_pipeline_root_causes(
        cross_preset_drift=cross,
        standard_rel_delta_pct=standard_rel,
        v2_meta=v2_meta,
        v3_meta=v3_meta,
    )

    m5_note = (
        "S63-03 FAIL (v2 diversified / v3 diversified = 0.658) は pipeline_wide drift と整合。"
        "§6.3 Gate 正本は同期 v3 standard (S63-01)。"
    )
    recommendations = [
        "v2 baseline artifact を現行コードで再生成し historical 比較を更新する (M6)",
        "standard preset の race-level 参戦率を OOF 上で v2 再 BT と突合する",
        "Gate O2 §6.3 は S63-01 (同期 artifact) を正本とし S63-03 は monitoring のみ",
    ]

    logger.info(
        "Post-O2 pipeline 調査完了",
        standard_rel_delta_pct=standard_rel,
        n_root_causes=len(root_causes),
    )

    return TacticPresetV3PostO2PipelineInvestigationArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="tactic_preset_v3_post_o2_pipeline",
        params_toml=str(params_toml),
        v2_baseline_artifact=str(v2_baseline_path),
        v3_backtest_artifact=str(v3_artifact_path),
        tactic_profile_v2_enabled=is_tactic_profile_v2_enabled(),
        cross_preset_drift=cross,
        standard_n_bets_rel_delta_pct=standard_rel,
        standard_params_diff=params_diff,
        root_causes=root_causes,
        m5_s63_03_note=m5_note,
        recommendations=recommendations,
    )


def write_tactic_preset_v3_post_o2_pipeline_investigation_artifact(
    artifact: TacticPresetV3PostO2PipelineInvestigationArtifact,
    *,
    output_path: Path = DEFAULT_PIPELINE_ARTIFACT_PATH,
) -> Path:
    """JSON を書き出す."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(asdict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path
