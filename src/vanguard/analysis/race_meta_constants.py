"""race-meta 層の共有定数 (Plan §5.9)."""

from __future__ import annotations

PACE_SCENARIO_LABELS: tuple[str, ...] = (
    "SUPER_HIGH",
    "HIGH",
    "MIDDLE",
    "SLOW",
    "SUPER_SLOW",
)

RACE_META_FEATURE_COLUMNS: tuple[str, ...] = (
    "distance",
    "starter_count",
    "track_type",
    "track_condition_ord",
    "grade_ord",
    "weather_ord",
    "pace_pressure",
    "field_strength",
    "n_front_runners",
    "sum_stalker_prob",
    "sum_closer_prob",
    "straight_distance_norm",
    "elevation_diff_norm",
)
