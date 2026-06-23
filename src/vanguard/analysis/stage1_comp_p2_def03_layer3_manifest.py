"""COMP-P2: AT-03 ③ 独立 — 別券種 layer-3 manifest 正本."""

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
from vanguard.analysis.stage1_comp_p1_archetype_manifest import DEFAULT_BASE_REMEDIATION, HOLDOUT_END, HOLDOUT_START
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PRESET_PR_REFERENCE_BANDS
from vanguard.analysis.u4_production_lineup_audit import U4_PRESET_VERSION_BY_KEY

logger = structlog.get_logger()

COMP_P2_LANE_ID = "COMP-P2"
COMP_P2_METHOD = "comp_p2_def03_layer3_manifest"
DEFAULT_MANIFEST_PATH = Path("artifacts/monitoring/comp_p2/comp_p2_def03_layer3_manifest.json")
DEFAULT_PLAN_PATH = "docs/analysis/plans/stage1_comp_p2_at03_layer3_independent_plan_20260621.md"
DEFAULT_COMP_P1_MANIFEST = Path("artifacts/monitoring/comp_p1/comp_p1_archetype_manifest.json")

CompP2EvalMode = Literal[
    "defensive_participation_pg8",
    "defensive_decouple_pg7",
    "defensive_zerobase_static",
]

CompP2Def03Id = Literal[
    "DEF-03-A",
    "DEF-03-B",
    "DEF-03-C",
    "DEF-03-D",
    "DEF-03-E",
    "DEF-03-F",
    "DEF-03-G",
]

COMP_P2_REFERENCE_BAND_PCT: dict[str, tuple[float, float]] = {
    k: (v[0] * 100.0, v[1] * 100.0) for k, v in PRESET_PR_REFERENCE_BANDS.items()
}
COMP_P2_REFERENCE_BAND_PCT["defensive_sparse"] = (8.0, 12.0)


@dataclass(frozen=True, slots=True)
class CompP2Def03Definition:
    """③ 固定の DEF-03 バリアント 1 件."""

    variant_id: CompP2Def03Id
    eval_mode: CompP2EvalMode
    identity_summary: str
    reference_band_key: str
    optuna_enabled: bool
    seed: dict[str, object]
    notes: str = ""


def _band_pct(key: str) -> list[float]:
    if key not in COMP_P2_REFERENCE_BAND_PCT:
        msg = f"参戦帯が未定義: {key}"
        raise KeyError(msg)
    low, high = COMP_P2_REFERENCE_BAND_PCT[key]
    return [round(low, 2), round(high, 2)]


COMP_P2_DEF03_DEFINITIONS: tuple[CompP2Def03Definition, ...] = (
    CompP2Def03Definition(
        variant_id="DEF-03-A",
        eval_mode="defensive_participation_pg8",
        identity_summary="COMP-P1 再現 · def_s2_wide_exclude · PG-8 参戦",
        reference_band_key="defensive",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "preset_version": U4_PRESET_VERSION_BY_KEY["defensive"],
            "defensive_candidate_key": "def_s2_wide_exclude",
            "layer2_search": "pg8_participation",
            "comp_p1_archetype_id": "AT-03",
        },
        notes="ベースライン · G-SURV-5 不通過想定",
    ),
    CompP2Def03Definition(
        variant_id="DEF-03-B",
        eval_mode="defensive_decouple_pg7",
        identity_summary="PG-7 decouple · orthogonal_profile · 券種 mix 直交",
        reference_band_key="defensive",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "preset_version": U4_PRESET_VERSION_BY_KEY["defensive"],
            "layer2_search": "pg7_decouple_partial",
            "wide_policy": "orthogonal_profile",
            "milp_base": "gamble_sparse",
        },
    ),
    CompP2Def03Definition(
        variant_id="DEF-03-C",
        eval_mode="defensive_decouple_pg7",
        identity_summary="PG-7 decouple · wide_only_post · ワイド中心",
        reference_band_key="defensive",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "preset_version": U4_PRESET_VERSION_BY_KEY["defensive"],
            "layer2_search": "pg7_decouple_partial",
            "wide_policy": "wide_only_post",
            "milp_base": "gamble_sparse",
        },
    ),
    CompP2Def03Definition(
        variant_id="DEF-03-D",
        eval_mode="defensive_zerobase_static",
        identity_summary="超疎通 greedy · def_s3_ultra_sparse",
        reference_band_key="defensive_sparse",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "defensive_candidate_key": "def_s3_ultra_sparse",
            "layer2_search": "pg8_participation_light",
        },
    ),
    CompP2Def03Definition(
        variant_id="DEF-03-E",
        eval_mode="defensive_zerobase_static",
        identity_summary="的中安定目的 · def_s4_hit_stable",
        reference_band_key="defensive",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "defensive_candidate_key": "def_s4_hit_stable",
            "layer2_search": "pg8_participation_light",
        },
    ),
    CompP2Def03Definition(
        variant_id="DEF-03-F",
        eval_mode="defensive_zerobase_static",
        identity_summary="greedy + 高利益ゲート · def_s5_greedy_tight",
        reference_band_key="defensive_sparse",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "defensive_candidate_key": "def_s5_greedy_tight",
            "layer2_search": "pg8_participation_light",
        },
    ),
    CompP2Def03Definition(
        variant_id="DEF-03-G",
        eval_mode="defensive_zerobase_static",
        identity_summary="EV 厳格 + 点数抑制 · def_s1_ev_strict",
        reference_band_key="defensive_sparse",
        optuna_enabled=True,
        seed={
            "pro_race_tactic": "defensive",
            "defensive_candidate_key": "def_s1_ev_strict",
            "layer2_search": "pg8_participation_light",
        },
    ),
)

COMP_P2_OPTUNA_VARIANT_IDS: tuple[CompP2Def03Id, ...] = tuple(
    d.variant_id for d in COMP_P2_DEF03_DEFINITIONS if d.optuna_enabled
)


def def03_definition(variant_id: str) -> CompP2Def03Definition:
    """DEF-03 バリアント ID から定義を返す."""
    for definition in COMP_P2_DEF03_DEFINITIONS:
        if definition.variant_id == variant_id:
            return definition
    msg = f"未知の COMP-P2 DEF-03 バリアント: {variant_id}"
    raise KeyError(msg)


def _definition_to_dict(definition: CompP2Def03Definition) -> dict[str, object]:
    band_key = definition.reference_band_key
    return {
        "id": definition.variant_id,
        "eval_mode": definition.eval_mode,
        "identity_layer_3": definition.identity_summary,
        "reference_band_key": band_key,
        "reference_band_pct": _band_pct(band_key),
        "optuna_enabled": definition.optuna_enabled,
        "seed": definition.seed,
        "notes": definition.notes,
        "exploration_forbidden": [
            "free_bet_types",
            "doctrine_mode_cross_variant",
            "standard_aggressive_u0_v1_mutation",
            "focus_slot_mutation",
        ],
    }


def build_comp_p2_def03_layer3_manifest(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_config: Path = DEFAULT_BASE_REMEDIATION,
    comp_p1_manifest_path: Path = DEFAULT_COMP_P1_MANIFEST,
    plan_path: str = DEFAULT_PLAN_PATH,
) -> dict[str, object]:
    """COMP-P2 frozen layer-3 manifest を構築する."""
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": COMP_P2_METHOD,
        "lane_id": COMP_P2_LANE_ID,
        "plan_path": plan_path,
        "parent_lane": {
            "lane_id": "COMP-P1",
            "manifest_path": str(comp_p1_manifest_path),
            "at03_baseline_jaccard_vs_standard": 0.8794326241134752,
            "at03_baseline_monthly_corr_vs_standard": 0.9986212412483675,
        },
        "evaluation_contract": "u4_production_lineup_audit · v2c OOF · layer3 fixed · layer2 Optuna only",
        "target_ui_slot": {
            "pro_race_tactic": "defensive",
            "ui_label": "別券種",
            "mutation_forbidden_until_wp5": True,
        },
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
            "trials_per_variant": 40,
            "seed": 42,
            "output_root": "artifacts/monitoring/comp_p2/comp_p2_def03_optuna",
        },
        "survival_gates_ref": f"{plan_path} §5",
        "primary_gate_emphasis": ["G-SURV-5", "G-SURV-6", "holdout_G-SURV-1"],
        "production_toml_auto_apply": False,
        "variants": [_definition_to_dict(d) for d in COMP_P2_DEF03_DEFINITIONS],
        "optuna_variant_ids": list(COMP_P2_OPTUNA_VARIANT_IDS),
    }


def write_comp_p2_def03_layer3_manifest(
    path: Path = DEFAULT_MANIFEST_PATH,
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_config: Path = DEFAULT_BASE_REMEDIATION,
) -> dict[str, object]:
    """manifest JSON を書き出す."""
    payload = build_comp_p2_def03_layer3_manifest(
        oof_path=oof_path,
        base_remediation_config=base_remediation_config,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("comp_p2_manifest_written", path=str(path), n_variants=len(COMP_P2_DEF03_DEFINITIONS))
    return payload


def load_comp_p2_def03_layer3_manifest(path: Path = DEFAULT_MANIFEST_PATH) -> dict[str, object]:
    """manifest JSON を読み込む."""
    if not path.is_file():
        msg = f"COMP-P2 manifest が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))
