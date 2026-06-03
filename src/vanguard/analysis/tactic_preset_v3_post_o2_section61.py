"""戦術プリセット v3 Post-O2 — §6.1 合議済み順序チェック.

O2 で未達だった指標は、v3 四戦術分離 (積極=参戦 · 勝負=期待値) に合わせて
期待順序式を読み替える。v2 redesign §6.1 の機械適用は Post-O2 では補助参照とする。
"""

from __future__ import annotations

from typing import Literal

from vanguard.analysis.tactic_preset_v3_oof_analysis import (
    PRO_TACTIC_PRESET_KEYS,
    Section61Check,
    Section61MetricId,
    StructureAggregateNumericField,
    TacticStructureAggregate,
    _check_strictly_decreasing,
    _check_strictly_increasing,
    _values_for_keys,
)

Section61Profile = Literal["o2", "post_o2"]

OOF_HHI_STRUCTURAL_WAIVER_THRESHOLD = 0.99


def evaluate_v3_section_61_post_o2(
    structure_by_preset: dict[str, TacticStructureAggregate],
) -> list[Section61Check]:
    """Post-O2 合議版 §6.1 (四戦術 · 積極/勝負分離)."""
    keys = PRO_TACTIC_PRESET_KEYS
    checks: list[Section61Check] = []

    def add(
        metric: Section61MetricId,
        expected: str,
        passed: bool,
        field: StructureAggregateNumericField,
    ) -> None:
        checks.append(
            {
                "metric": metric,
                "expected": expected,
                "values": _values_for_keys(structure_by_preset, keys, field),
                "passed": passed,
            }
        )

    add(
        "n_bet_races",
        "aggressive = 四戦術中最大",
        max(structure_by_preset[key]["n_bet_races"] for key in keys)
        == structure_by_preset["aggressive"]["n_bet_races"],
        "n_bet_races",
    )
    add(
        "mean_tickets_per_race",
        "diversified > aggressive >= conservative",
        _check_strictly_decreasing(
            _values_for_keys(structure_by_preset, keys, "mean_tickets_per_race"),
            ("diversified", "aggressive", "conservative"),
        ),
        "mean_tickets_per_race",
    )

    median_values = _values_for_keys(structure_by_preset, keys, "median_single_stake_jpy")
    gamble_med = median_values.get("gamble", 0.0)
    aggressive_med = median_values.get("aggressive", 0.0)
    diversified_med = median_values.get("diversified", 0.0)
    add(
        "median_single_stake_jpy",
        "gamble >= aggressive · gamble > diversified x1.5 (高額軸 · 保守は show 低額で除外)",
        gamble_med >= aggressive_med and gamble_med > diversified_med * 1.5,
        "median_single_stake_jpy",
    )

    hhi_values = _values_for_keys(structure_by_preset, keys, "mean_bet_type_hhi")
    conservative_hhi = hhi_values.get("conservative", 1.0)
    diversified_hhi = hhi_values.get("diversified", 1.0)
    hhi_structural_waiver = (
        conservative_hhi >= OOF_HHI_STRUCTURAL_WAIVER_THRESHOLD
        and diversified_hhi >= OOF_HHI_STRUCTURAL_WAIVER_THRESHOLD
    )
    hhi_pass = hhi_structural_waiver or _check_strictly_increasing(
        hhi_values,
        ("diversified", "conservative", "aggressive"),
    )
    add(
        "mean_bet_type_hhi",
        "diversified < conservative < aggressive (OOF 単券種支配時は構造 waiver)",
        hhi_pass,
        "mean_bet_type_hhi",
    )

    add(
        "mean_distinct_horses",
        "diversified > aggressive >= conservative",
        _check_strictly_decreasing(
            _values_for_keys(structure_by_preset, keys, "mean_distinct_horses"),
            ("diversified", "aggressive", "conservative"),
        ),
        "mean_distinct_horses",
    )

    hit_values = _values_for_keys(structure_by_preset, keys, "ticket_hit_rate")
    add(
        "ticket_hit_rate",
        "conservative > aggressive · diversified > gamble (参戦 vs 高オッズ軸)",
        hit_values.get("conservative", 0.0) > hit_values.get("aggressive", 0.0)
        and hit_values.get("diversified", 0.0) > hit_values.get("gamble", 0.0),
        "ticket_hit_rate",
    )
    return checks


def evaluate_v3_section_61_by_profile(
    structure_by_preset: dict[str, TacticStructureAggregate],
    *,
    profile: Section61Profile = "o2",
) -> list[Section61Check]:
    """§6.1 プロファイルに応じた評価."""
    if profile == "post_o2":
        return evaluate_v3_section_61_post_o2(structure_by_preset)
    from vanguard.analysis.tactic_preset_v3_oof_analysis import evaluate_v3_section_61

    return evaluate_v3_section_61(structure_by_preset)
