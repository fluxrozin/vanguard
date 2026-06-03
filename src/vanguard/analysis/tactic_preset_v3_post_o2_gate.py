"""戦術プリセット v3 Post-O2 — Gate O2 再評価オーケストレーション."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_OOF_WINDOWS,
    DEFAULT_PARAMS_TOML,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_SETTLEMENT_DIR,
    run_and_save_preset_backtest_milp,
)
from vanguard.analysis.tactic_preset_v3_o2_ac_gates import (
    build_tactic_preset_v3_o2_ac_gates_artifact,
    write_tactic_preset_v3_o2_ac_gates_artifact,
)
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import (
    DEFAULT_DRIFT_ARTIFACT_PATH,
    DEFAULT_V2_BASELINE_PATH,
    build_tactic_preset_v3_o2_drift_artifact,
    write_tactic_preset_v3_o2_drift_artifact,
)
from vanguard.analysis.tactic_preset_v3_oof_analysis import (
    DEFAULT_STRUCTURE_ARTIFACT_PATH,
    Section61Check,
    build_tactic_preset_v3_oof_analysis_artifact,
    write_tactic_preset_v3_oof_analysis_artifact,
)
from vanguard.analysis.tactic_preset_v3_post_o2_pipeline_investigation import (
    DEFAULT_PIPELINE_ARTIFACT_PATH,
    build_tactic_preset_v3_post_o2_pipeline_investigation_artifact,
    write_tactic_preset_v3_post_o2_pipeline_investigation_artifact,
)
from vanguard.analysis.tactic_preset_v3_post_o2_section61 import (
    evaluate_v3_section_61_by_profile,
)

logger = structlog.get_logger()

DEFAULT_POST_O2_GATE_ARTIFACT_PATH = Path("artifacts/monitoring/tactic_preset_v3_post_o2_gate.json")

GateO2Verdict = Literal[
    "gate_o2_no_go_monitoring",
    "gate_o2_conditional_go_monitoring",
    "gate_o2_go_candidate",
]


class GateO2Criterion(TypedDict):
    id: str
    description: str
    passed: bool
    note: str


@dataclass(frozen=True)
class TacticPresetV3PostO2GateArtifact:
    generated_at: str
    approach: Literal["tactic_preset_v3_post_o2_gate"]
    params_toml: str
    v3_backtest_artifact: str
    section_61_o2_pass_count: int
    section_61_post_o2_pass_count: int
    section_61_total: int
    section_61_post_o2_checks: list[Section61Check]
    ac_gates_pass: bool
    gate_o2_criteria: list[GateO2Criterion]
    gate_o2_verdict: GateO2Verdict
    gate_o2_verdict_note: str
    monitoring_carry_forward: list[str]
    artifact_paths: dict[str, str]
    frozen_until_gate_go: list[str]


def evaluate_gate_o2_post_o2(
    *,
    section_61_o2_pass_count: int,
    section_61_post_o2_pass_count: int,
    section_61_total: int,
    h1_pass: bool,
    ac_all_pass: bool,
    gamble_parity_pass: bool,
) -> tuple[GateO2Verdict, str, list[GateO2Criterion]]:
    """Post-O2 Gate O2 判定 (本番 GO は依然凍結 · staging 再評価)."""
    g1 = h1_pass
    g3_o2 = section_61_o2_pass_count >= 4
    g3_post = section_61_post_o2_pass_count >= 4
    g4 = ac_all_pass
    g6_full = section_61_post_o2_pass_count == section_61_total

    criteria: list[GateO2Criterion] = [
        {
            "id": "G1",
            "description": "H1 新積極 = 四戦術中参戦最大",
            "passed": g1,
            "note": "O0/O1 設計目的の主判定",
        },
        {
            "id": "G3-o2",
            "description": f"§6.1 O2 式 >=4/6 (現行 {section_61_o2_pass_count}/{section_61_total})",
            "passed": g3_o2,
            "note": "v2 継承式 · Post-O2 では参考",
        },
        {
            "id": "G3-post-o2",
            "description": f"§6.1 Post-O2 合議式 >=4/6 ({section_61_post_o2_pass_count}/{section_61_total})",
            "passed": g3_post,
            "note": "Post-O2 再評価の主判定",
        },
        {
            "id": "G4",
            "description": "AC-01〜13 回帰",
            "passed": g4,
            "note": "単体 + artifact ゲート",
        },
        {
            "id": "G6",
            "description": "§6.1 Post-O2 6/6 full",
            "passed": g6_full,
            "note": "full GO 候補には 6/6 + G1 + G4",
        },
    ]

    if g6_full and g1 and g4:
        return (
            "gate_o2_go_candidate",
            "Post-O2 §6.1 6/6 · H1 · AC すべて PASS — staging GO 候補 (本番 flag/TP-O5/層 C は別合議)",
            criteria,
        )
    if g3_post and g1 and g4:
        return (
            "gate_o2_conditional_go_monitoring",
            "Post-O2 §6.1 >=4/6 · H1 · AC PASS — v2 Gate2 同型の条件付き staging GO 候補",
            criteria,
        )

    notes: list[str] = []
    if not g3_post:
        notes.append(f"§6.1 Post-O2 {section_61_post_o2_pass_count}/{section_61_total}")
    if not g1:
        notes.append("H1 FAIL")
    if not g4:
        notes.append("AC FAIL")
    if not gamble_parity_pass:
        notes.append("H2 historical parity FAIL (monitoring · drift 文書化で G2 補足可)")
    note = " · ".join(notes) if notes else "monitoring 継続"
    return ("gate_o2_no_go_monitoring", f"Gate O2 NO_GO — {note}", criteria)


def run_post_o2_pipeline(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    v3_artifact_path: Path = DEFAULT_ARTIFACT_PATH,
    v2_baseline_path: Path = DEFAULT_V2_BASELINE_PATH,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    structure_output: Path = DEFAULT_STRUCTURE_ARTIFACT_PATH,
    drift_output: Path = DEFAULT_DRIFT_ARTIFACT_PATH,
    ac_gates_output: Path = Path("artifacts/monitoring/tactic_preset_v3_o2_ac_gates.json"),
    pipeline_output: Path = DEFAULT_PIPELINE_ARTIFACT_PATH,
    gate_output: Path = DEFAULT_POST_O2_GATE_ARTIFACT_PATH,
    max_races_per_window: int = 0,
    skip_backtest: bool = False,
    skip_gamble_rerun: bool = True,
    export_settlement: bool = False,
    force_settlement_export: bool = False,
) -> TacticPresetV3PostO2GateArtifact:
    """Post-O2 全パイプライン (BT 再実行 · §6.1 · drift · AC · pipeline · Gate)."""
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)

    if not skip_backtest:
        logger.info("Post-O2: preset MILP BT 再実行")
        run_and_save_preset_backtest_milp(
            params_toml=params_toml,
            window_to_path=resolved,
            output_path=v3_artifact_path,
            settlement_dir=settlement_dir,
            export_settlement=export_settlement,
            force_settlement_export=force_settlement_export,
            max_races_per_window=max_races_per_window,
        )

    structure_artifact = build_tactic_preset_v3_oof_analysis_artifact(
        params_toml=params_toml,
        window_to_path=resolved,
        v3_artifact_path=v3_artifact_path,
        v2_baseline_path=v2_baseline_path,
        settlement_dir=settlement_dir,
        max_races_per_window=max_races_per_window,
    )
    write_tactic_preset_v3_oof_analysis_artifact(structure_artifact, output_path=structure_output)

    post_o2_checks = evaluate_v3_section_61_by_profile(
        structure_artifact.structure_by_preset,
        profile="post_o2",
    )
    post_o2_pass = sum(1 for c in post_o2_checks if c["passed"])

    drift_artifact = build_tactic_preset_v3_o2_drift_artifact(
        params_toml=params_toml,
        window_to_path=resolved,
        v3_artifact_path=v3_artifact_path,
        v2_baseline_path=v2_baseline_path,
        settlement_dir=settlement_dir,
        max_races_per_window=max_races_per_window,
        skip_gamble_rerun=skip_gamble_rerun,
    )
    write_tactic_preset_v3_o2_drift_artifact(drift_artifact, output_path=drift_output)

    ac_artifact = build_tactic_preset_v3_o2_ac_gates_artifact(
        v3_artifact_path=v3_artifact_path,
        v2_baseline_path=v2_baseline_path,
    )
    write_tactic_preset_v3_o2_ac_gates_artifact(ac_artifact, output_path=ac_gates_output)

    pipeline_artifact = build_tactic_preset_v3_post_o2_pipeline_investigation_artifact(
        params_toml=params_toml,
        v3_artifact_path=v3_artifact_path,
        v2_baseline_path=v2_baseline_path,
    )
    write_tactic_preset_v3_post_o2_pipeline_investigation_artifact(
        pipeline_artifact,
        output_path=pipeline_output,
    )

    ac_pass = ac_artifact.ac_all_pass
    verdict, verdict_note, criteria = evaluate_gate_o2_post_o2(
        section_61_o2_pass_count=structure_artifact.section_61_pass_count,
        section_61_post_o2_pass_count=post_o2_pass,
        section_61_total=structure_artifact.section_61_total,
        h1_pass=structure_artifact.hypotheses.get("H1_aggressive_max_n_bet_races", False),
        ac_all_pass=ac_pass,
        gamble_parity_pass=structure_artifact.gamble_parity_pass,
    )

    monitoring: list[str] = []
    if structure_artifact.section_61_pass_count < 4:
        monitoring.append(f"§6.1 O2 式 {structure_artifact.section_61_pass_count}/6 (参考)")
    if post_o2_pass < structure_artifact.section_61_total:
        failed = [c["metric"] for c in post_o2_checks if not c["passed"]]
        monitoring.append(f"§6.1 Post-O2 未達: {', '.join(failed)}")
    if not structure_artifact.gamble_parity_pass:
        monitoring.append("H2 historical parity · M6 baseline 更新")
    monitoring.append("S63-03 pipeline drift · M5")

    gate = TacticPresetV3PostO2GateArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="tactic_preset_v3_post_o2_gate",
        params_toml=str(params_toml),
        v3_backtest_artifact=str(v3_artifact_path),
        section_61_o2_pass_count=structure_artifact.section_61_pass_count,
        section_61_post_o2_pass_count=post_o2_pass,
        section_61_total=structure_artifact.section_61_total,
        section_61_post_o2_checks=post_o2_checks,
        ac_gates_pass=ac_pass,
        gate_o2_criteria=criteria,
        gate_o2_verdict=verdict,
        gate_o2_verdict_note=verdict_note,
        monitoring_carry_forward=monitoring,
        artifact_paths={
            "structure": str(structure_output),
            "drift": str(drift_output),
            "ac_gates": str(ac_gates_output),
            "pipeline": str(pipeline_output),
            "v3_backtest": str(v3_artifact_path),
        },
        frozen_until_gate_go=[
            "VANGUARD_TACTIC_PROFILE_V2 削除 (TP-O5)",
            "本番 flag ON",
            "層 C T_preset (amendment 4.8)",
        ],
    )
    write_post_o2_gate_artifact(gate, output_path=gate_output)
    logger.info(
        "Post-O2 Gate 完了",
        verdict=verdict,
        section_61_post_o2=f"{post_o2_pass}/{structure_artifact.section_61_total}",
    )
    return gate


def write_post_o2_gate_artifact(
    artifact: TacticPresetV3PostO2GateArtifact,
    *,
    output_path: Path = DEFAULT_POST_O2_GATE_ARTIFACT_PATH,
) -> Path:
    """Gate artifact JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(asdict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def default_oof_windows() -> dict[str, Path]:
    """既定 OOF 窓."""
    return dict(DEFAULT_OOF_WINDOWS)
