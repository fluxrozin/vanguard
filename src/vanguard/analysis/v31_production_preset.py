"""v3.1 本番プリセット定義 (standard_v31_balanced / standard_v31_strict).

Phase D 実験 (D6/D3) の定義を本番写像用に固定する。追加チューニングは行わない。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from vanguard.analysis.experimental_preset_candidate import CandidateTuningParams
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.standard_v3_ablation import V3AblationProfile, build_v3_ablation_spec
from vanguard.analysis.standard_v3_phase_d import get_phase_d_profile

V31ProductionPresetKey = Literal["standard_v31_balanced", "standard_v31_strict"]

# D6 gate 微緩和 (standard_v31_balanced の中核仕様)
V31_BALANCED_MIN_TICKETS_GATE = 3
V31_BALANCED_MIN_TOTAL_EXPECTED_PROFIT_JPY = 400.0
V31_BALANCED_OBJECTIVE_OR_HIT_WEIGHT = 450.0


@dataclass(frozen=True)
class V31ProductionPreset:
    """本番写像用 v3.1 プリセット."""

    key: V31ProductionPresetKey
    label: str
    description: str
    phase_d_profile_id: Literal["D3", "D6"]
    role: Literal["balanced_standard", "strict_selective"]

    @property
    def profile(self) -> V3AblationProfile:
        return get_phase_d_profile(self.phase_d_profile_id)


STANDARD_V31_BALANCED = V31ProductionPreset(
    key="standard_v31_balanced",
    label="v3.1 標準 (balanced)",
    description=(
        "A5+A6 統合 + gate 微緩和 "
        f"(min_tickets={V31_BALANCED_MIN_TICKETS_GATE}, "
        f"profit={int(V31_BALANCED_MIN_TOTAL_EXPECTED_PROFIT_JPY)}, "
        f"or_hit={int(V31_BALANCED_OBJECTIVE_OR_HIT_WEIGHT)})"
    ),
    phase_d_profile_id="D6",
    role="balanced_standard",
)

STANDARD_V31_STRICT = V31ProductionPreset(
    key="standard_v31_strict",
    label="v3.1 厳選 (strict)",
    description="A5+A6 統合 (v3_defaults gate4 + profit800 + or480)",
    phase_d_profile_id="D3",
    role="strict_selective",
)

V31_PRODUCTION_PRESETS: tuple[V31ProductionPreset, ...] = (
    STANDARD_V31_BALANCED,
    STANDARD_V31_STRICT,
)

V31_FILTER_PIPELINE_STAGES: tuple[str, ...] = (
    "candidate_generation",
    "ev_threshold",
    "low_odds_exclusion",
    "weak_ev_band_exclusion",
    "bet_type_min_eri",
    "gate_or_selector",
    "milp_or_greedy_selector",
    "stake_scaling",
    "cover_pass",
    "settlement",
)


def get_v31_production_preset(preset_key: V31ProductionPresetKey | str) -> V31ProductionPreset:
    for preset in V31_PRODUCTION_PRESETS:
        if preset.key == preset_key:
            return preset
    msg = f"未知の v3.1 本番プリセット: {preset_key}"
    raise KeyError(msg)


def resolve_v31_profile(preset_key: V31ProductionPresetKey | str) -> V3AblationProfile:
    """本番プリセット key から Phase D プロファイルを返す."""
    return get_v31_production_preset(preset_key).profile


def build_v31_production_spec(
    preset_key: V31ProductionPresetKey | str,
    *,
    selector_mode: Literal["greedy", "milp"] = "milp",
    enforce_tactic_gates: bool = False,
) -> ExperimentPresetRunSpec:
    """本番近似 BT 用 spec (フィルタ → selector → stake の順を ablation 経路で適用)."""
    preset = get_v31_production_preset(preset_key)
    profile = preset.profile
    base_spec = build_v3_ablation_spec(
        profile=profile,
        selector_mode=selector_mode,
        enforce_tactic_gates=enforce_tactic_gates,
    )
    return ExperimentPresetRunSpec(
        key=preset.key,
        label=preset.label,
        pro_race_tactic=base_spec.pro_race_tactic,
        resolve_params=base_spec.resolve_params,
        candidate_tuning=base_spec.candidate_tuning,
        enforce_tactic_gates=base_spec.enforce_tactic_gates,
        scale_stakes_to_budget=base_spec.scale_stakes_to_budget,
        force_milp=selector_mode == "milp",
    )


def build_v31_experiment_reference_spec(
    preset_key: V31ProductionPresetKey | str,
) -> ExperimentPresetRunSpec:
    """parity 参照: Phase D / selector matrix で有効だった実験 spec."""
    profile = resolve_v31_profile(preset_key)
    return build_v3_ablation_spec(
        profile=profile,
        selector_mode="milp",
        enforce_tactic_gates=False,
    )


def assert_v31_balanced_gate_spec(profile: V3AblationProfile) -> None:
    """D6 gate 微緩和が期待値と一致することを検証する (テスト・parity 用)."""
    tuning = profile.resolve_tuning()
    if tuning.min_tickets_gate != V31_BALANCED_MIN_TICKETS_GATE:
        msg = f"min_tickets_gate expected {V31_BALANCED_MIN_TICKETS_GATE}, got {tuning.min_tickets_gate}"
        raise AssertionError(msg)
    if tuning.min_total_expected_profit_jpy != V31_BALANCED_MIN_TOTAL_EXPECTED_PROFIT_JPY:
        msg = (
            f"min_total_expected_profit_jpy expected {V31_BALANCED_MIN_TOTAL_EXPECTED_PROFIT_JPY}, "
            f"got {tuning.min_total_expected_profit_jpy}"
        )
        raise AssertionError(msg)
    if tuning.objective_or_hit_weight != V31_BALANCED_OBJECTIVE_OR_HIT_WEIGHT:
        msg = (
            f"objective_or_hit_weight expected {V31_BALANCED_OBJECTIVE_OR_HIT_WEIGHT}, "
            f"got {tuning.objective_or_hit_weight}"
        )
        raise AssertionError(msg)


def describe_v31_tuning(preset_key: V31ProductionPresetKey | str) -> dict[str, int | float | str | bool | list[str]]:
    """ログ・artifact 用のチューニング概要."""
    preset = get_v31_production_preset(preset_key)
    tuning: CandidateTuningParams = preset.profile.resolve_tuning()
    return {
        "preset_key": preset.key,
        "phase_d_profile_id": preset.phase_d_profile_id,
        "role": preset.role,
        "min_tickets_gate": tuning.min_tickets_gate,
        "min_total_expected_profit_jpy": tuning.min_total_expected_profit_jpy,
        "objective_or_hit_weight": tuning.objective_or_hit_weight,
        "budget_util_target": tuning.budget_util_target,
        "scale_stakes_to_util_target": tuning.scale_stakes_to_util_target,
        "excluded_odds_bands": sorted(preset.profile.excluded_odds_bands or ()),
        "excluded_ev_bands": sorted(preset.profile.excluded_ev_bands or ()),
    }
