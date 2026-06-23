"""COMP-P1: 標準固定後の補完プリセット探索 — アーキタイプ manifest 正本."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import structlog

from vanguard.analysis.five_presets_performance_audit import PERFORMANCE_TEST_END, PERFORMANCE_TEST_START
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import CANDIDATE_GEN_END, CANDIDATE_GEN_START
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PRESET_PR_REFERENCE_BANDS
from vanguard.analysis.u4_production_lineup_audit import U4_PRESET_VERSION_BY_KEY

logger = structlog.get_logger()

COMP_P1_LANE_ID = "COMP-P1"
COMP_P1_METHOD = "comp_p1_archetype_manifest"
DEFAULT_MANIFEST_PATH = Path("artifacts/monitoring/comp_p1/comp_p1_archetype_manifest.json")
DEFAULT_P1_CLOSURE_JSON = Path("artifacts/monitoring/stage1_preset_p1_lane/stage1_preset_p1_lane_closure.json")
DEFAULT_STEADY_REMEDIATION = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")
DEFAULT_L4_HYBRID_JSON = Path(
    "artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json"
)
DEFAULT_BASE_REMEDIATION = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)

HOLDOUT_START = "2025-09-01"
HOLDOUT_END = "2026-02-28"

# plan §3 参戦帯目安 - PRESET_PR_REFERENCE_BANDS 未登録分
COMP_P1_REFERENCE_BAND_PCT: dict[str, tuple[float, float]] = {
    "gamble": (7.0, 12.0),
    **{k: (v[0] * 100.0, v[1] * 100.0) for k, v in PRESET_PR_REFERENCE_BANDS.items()},
}

CompP1EvalMode = Literal[
    "gamble_experiment",
    "standard_participation_steady",
    "defensive_participation",
    "l4_hybrid_baseline",
    "focus_remediation",
    "reference_only",
]

CompP1ArchetypeId = Literal["AT-01", "AT-02", "AT-03", "AT-04", "AT-05", "AT-06"]


@dataclass(frozen=True, slots=True)
class CompP1ArchetypeDefinition:
    """③ 固定のアーキタイプ 1 件."""

    archetype_id: CompP1ArchetypeId
    eval_mode: CompP1EvalMode
    identity_summary: str
    reference_band_key: str
    optuna_enabled: bool
    seed: dict[str, object]
    notes: str = ""


def _band_pct(key: str) -> list[float]:
    if key not in COMP_P1_REFERENCE_BAND_PCT:
        msg = f"参戦帯が未定義: {key}"
        raise KeyError(msg)
    low, high = COMP_P1_REFERENCE_BAND_PCT[key]
    return [round(low, 2), round(high, 2)]


COMP_P1_ARCHETYPE_DEFINITIONS: tuple[CompP1ArchetypeDefinition, ...] = (
    CompP1ArchetypeDefinition(
        archetype_id="AT-01",
        eval_mode="gamble_experiment",
        identity_summary="U0 勝負 · MILP 利益最大化 (gamble_v1)",
        reference_band_key="gamble",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "gamble",
            "preset_version": "gamble_v1",
            "selector_id": "milp_portfolio_selector",
        },
        notes="4961: ROI 105% 前後 · 標準と低 Jaccard",
    ),
    CompP1ArchetypeDefinition(
        archetype_id="AT-02",
        eval_mode="standard_participation_steady",
        identity_summary="厳選 · 低参戦 (steady · FPA016 remediation · psych v1)",
        reference_band_key="steady",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "steady",
            "preset_version": "conservative_v1",
            "remediation_config": str(DEFAULT_STEADY_REMEDIATION),
            "psych_profile": "v1",
            "p1_closure_ref": str(DEFAULT_P1_CLOSURE_JSON),
        },
        notes="PG-8 ② のみ探索 · ③ 固定",
    ),
    CompP1ArchetypeDefinition(
        archetype_id="AT-03",
        eval_mode="defensive_participation",
        identity_summary="ワイド · 複勝直交 (def_s2_wide_exclude)",
        reference_band_key="defensive",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "preset_version": U4_PRESET_VERSION_BY_KEY["defensive"],
            "selector_id": "milp_portfolio_selector",
        },
    ),
    CompP1ArchetypeDefinition(
        archetype_id="AT-04",
        eval_mode="l4_hybrid_baseline",
        identity_summary="L4 参戦 hybrid (gate7d · MILP combo · キャッシュ正本)",
        reference_band_key="l4_participation",
        optuna_enabled=False,
        seed={
            "pro_race_tactic": "l4_participation",
            "hybrid_json": str(DEFAULT_L4_HYBRID_JSON),
            "p1_closure_ref": str(DEFAULT_P1_CLOSURE_JSON),
        },
        notes="WP-1 は baseline 評価のみ · gate7d 再探索は WP-2",
    ),
    CompP1ArchetypeDefinition(
        archetype_id="AT-05",
        eval_mode="focus_remediation",
        identity_summary="単勝 · 馬単中心 (focus · gamble_v1 系 PG-L4-2)",
        reference_band_key="focus",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "focus",
            "preset_version": U4_PRESET_VERSION_BY_KEY["focus"],
            "selector_id": "milp_portfolio_selector",
        },
    ),
    CompP1ArchetypeDefinition(
        archetype_id="AT-06",
        eval_mode="reference_only",
        identity_summary="v3.1 D6 均衡 (4961 ベースライン · 探索対象外)",
        reference_band_key="standard",
        optuna_enabled=False,
        seed={
            "pro_race_tactic": "standard",
            "preset_version": "standard_v31_balanced",
        },
        notes="参照比較のみ · Optuna 対象外",
    ),
)

COMP_P1_OPTUNA_ARCHETYPE_IDS: tuple[CompP1ArchetypeId, ...] = tuple(
    d.archetype_id for d in COMP_P1_ARCHETYPE_DEFINITIONS if d.optuna_enabled
)


def archetype_definition(archetype_id: str) -> CompP1ArchetypeDefinition:
    """アーキタイプ ID から定義を返す."""
    for definition in COMP_P1_ARCHETYPE_DEFINITIONS:
        if definition.archetype_id == archetype_id:
            return definition
    msg = f"未知の COMP-P1 アーキタイプ: {archetype_id}"
    raise KeyError(msg)


def _definition_to_dict(definition: CompP1ArchetypeDefinition) -> dict[str, object]:
    band_key = definition.reference_band_key
    band_pct = _band_pct(band_key)
    return {
        "id": definition.archetype_id,
        "eval_mode": definition.eval_mode,
        "identity_layer_3": definition.identity_summary,
        "reference_band_key": band_key,
        "reference_band_pct": band_pct,
        "optuna_enabled": definition.optuna_enabled,
        "seed": definition.seed,
        "notes": definition.notes,
        "exploration_forbidden": [
            "free_bet_types",
            "doctrine_mode_cross_archetype",
            "standard_aggressive_u0_v1_mutation",
        ],
    }


def build_comp_p1_archetype_manifest(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_config: Path = DEFAULT_BASE_REMEDIATION,
    plan_path: str = "docs/analysis/plans/stage1_post_standard_complementary_preset_discovery_plan_20260621.md",
) -> dict[str, object]:
    """COMP-P1 frozen archetype manifest を構築する."""
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": COMP_P1_METHOD,
        "lane_id": COMP_P1_LANE_ID,
        "plan_path": plan_path,
        "evaluation_contract": "u4_production_lineup_audit · v2c OOF · archetype ③ fixed · PG-8 ② only",
        "oof_path": str(oof_path),
        "base_remediation_config": str(base_remediation_config),
        "fixed_standard": {
            "preset_version": U4_PRESET_VERSION_BY_KEY["standard"],
            "apply_fn": "apply_standard_production_preset",
            "mutation_forbidden": True,
        },
        "windows": {
            "candidate_generation": {"start": CANDIDATE_GEN_START, "end": CANDIDATE_GEN_END},
            "holdout": {"start": HOLDOUT_START, "end": HOLDOUT_END},
            "full_audit": {"start": PERFORMANCE_TEST_START, "end": PERFORMANCE_TEST_END},
        },
        "objective": {
            "id": "D",
            "roi_floor_pct": 130.0,
            "utility": "purchase_rate * (roi_pct - 100)",
        },
        "optuna_defaults": {
            "trials_per_archetype": 40,
            "seed": 42,
            "output_root": "artifacts/monitoring/comp_p1/comp_p1_archetype_optuna",
        },
        "survival_gates_ref": (
            "docs/analysis/plans/stage1_post_standard_complementary_preset_discovery_plan_20260621.md §5.1"
        ),
        "production_toml_auto_apply": False,
        "archetypes": [_definition_to_dict(d) for d in COMP_P1_ARCHETYPE_DEFINITIONS],
        "optuna_archetype_ids": list(COMP_P1_OPTUNA_ARCHETYPE_IDS),
    }


def write_comp_p1_archetype_manifest(
    path: Path = DEFAULT_MANIFEST_PATH,
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_config: Path = DEFAULT_BASE_REMEDIATION,
) -> dict[str, object]:
    """manifest JSON を書き出す."""
    payload = build_comp_p1_archetype_manifest(
        oof_path=oof_path,
        base_remediation_config=base_remediation_config,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("comp_p1_manifest_written", path=str(path), n_archetypes=len(COMP_P1_ARCHETYPE_DEFINITIONS))
    return payload


def load_comp_p1_archetype_manifest(path: Path = DEFAULT_MANIFEST_PATH) -> dict[str, object]:
    """manifest JSON を読み込む."""
    if not path.is_file():
        msg = f"COMP-P1 manifest が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))
