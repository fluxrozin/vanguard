"""戦術プリセット v3 O2 — OOF §6.1 構造分析."""

from __future__ import annotations

import json
import statistics
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from typing import Any, Literal, TypedDict

import structlog

from vanguard.analysis.meta_selection_weights import load_meta_softmax_temperature
from vanguard.analysis.performance_dashboard_preset_backtest import (
    BACKTEST_PRESET_KEYS,
    DASHBOARD_PRESET_TO_TACTIC,
    DEFAULT_PARAMS_TOML,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_SETTLEMENT_DIR,
    PresetRaceStructureRow,
    _load_oof_predictions,
    collect_preset_race_structure_rows,
    load_preset_backtest_milp_meta,
    portfolio_params_for_preset_milp,
    resolve_settlement_supplements,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv
from vanguard.analysis.tactic_preset_v2_baseline_backtest import DEFAULT_V2_BASELINE_PATH
from vanguard.models.prediction import ProRaceTactic
from vanguard.repositories.payout_repository import PayoutRow

logger = structlog.get_logger()

DEFAULT_STRUCTURE_ARTIFACT_PATH = Path("artifacts/monitoring/tactic_preset_v3_o2_structure.json")

PRO_TACTIC_PRESET_KEYS: tuple[str, ...] = ("conservative", "diversified", "aggressive", "gamble")

Section61MetricId = Literal[
    "n_bet_races",
    "mean_tickets_per_race",
    "median_single_stake_jpy",
    "mean_bet_type_hhi",
    "mean_distinct_horses",
    "ticket_hit_rate",
]

StructureAggregateNumericField = Literal[
    "n_bet_races",
    "n_bets",
    "mean_tickets_per_race",
    "median_single_stake_jpy",
    "mean_bet_type_hhi",
    "mean_distinct_horses",
    "ticket_hit_rate",
]


class TacticStructureAggregate(TypedDict):
    preset_key: str
    label: str
    n_bet_races: int
    n_bets: int
    mean_tickets_per_race: float
    median_single_stake_jpy: float
    mean_bet_type_hhi: float
    mean_distinct_horses: float
    ticket_hit_rate: float


class Section61Check(TypedDict):
    metric: Section61MetricId
    expected: str
    values: dict[str, float]
    passed: bool


class GambleParityCheck(TypedDict):
    metric: str
    v2_aggressive: float
    v3_gamble: float
    abs_delta: float
    rel_delta_pct: float | None
    tolerance: str
    passed: bool


@dataclass(frozen=True)
class TacticPresetV3OofAnalysisArtifact:
    generated_at: str
    approach: Literal["tactic_preset_v3_o2_structure"]
    params_toml: str
    v3_backtest_artifact: str
    v2_baseline_artifact: str
    windows: dict[str, str]
    structure_by_preset: dict[str, TacticStructureAggregate]
    section_61_checks: list[Section61Check]
    section_61_pass_count: int
    section_61_total: int
    gamble_parity_checks: list[GambleParityCheck]
    gamble_parity_pass: bool
    hypotheses: dict[str, bool]


def aggregate_structure_rows(rows: list[PresetRaceStructureRow]) -> TacticStructureAggregate:
    """レース行リストから集約指標を算出する."""
    if not rows:
        return {
            "preset_key": "",
            "label": "",
            "n_bet_races": 0,
            "n_bets": 0,
            "mean_tickets_per_race": 0.0,
            "median_single_stake_jpy": 0.0,
            "mean_bet_type_hhi": 0.0,
            "mean_distinct_horses": 0.0,
            "ticket_hit_rate": 0.0,
        }
    ticket_counts = [row.ticket_count for row in rows]
    max_singles = [row.max_single_stake_jpy for row in rows]
    total_tickets = sum(ticket_counts)
    weighted_hits = sum(row.ticket_hit_rate * row.ticket_count for row in rows)
    return {
        "preset_key": "",
        "label": "",
        "n_bet_races": len(rows),
        "n_bets": total_tickets,
        "mean_tickets_per_race": float(statistics.mean(ticket_counts)),
        "median_single_stake_jpy": float(statistics.median(max_singles)),
        "mean_bet_type_hhi": float(statistics.mean(row.bet_type_hhi for row in rows)),
        "mean_distinct_horses": float(statistics.mean(row.distinct_horses for row in rows)),
        "ticket_hit_rate": float(weighted_hits / total_tickets) if total_tickets > 0 else 0.0,
    }


def _values_for_keys(
    structure: dict[str, TacticStructureAggregate],
    keys: tuple[str, ...],
    field: StructureAggregateNumericField,
) -> dict[str, float]:
    return {key: float(structure[key][field]) for key in keys if key in structure}


def _check_strictly_decreasing(values: dict[str, float], order: tuple[str, ...]) -> bool:
    """左ほど大きい順序 (同値可)."""
    ordered = [values[key] for key in order if key in values]
    if len(ordered) != len(order):
        return False
    return all(left >= right for left, right in pairwise(ordered))


def _check_strictly_increasing(values: dict[str, float], order: tuple[str, ...]) -> bool:
    ordered = [values[key] for key in order if key in values]
    if len(ordered) != len(order):
        return False
    return all(left <= right for left, right in pairwise(ordered))


def evaluate_v3_section_61(structure_by_preset: dict[str, TacticStructureAggregate]) -> list[Section61Check]:
    """v3 四戦術版 §6.1 順序チェック."""
    keys = PRO_TACTIC_PRESET_KEYS
    checks: list[Section61Check] = []

    def add(metric: Section61MetricId, expected: str, passed: bool, field: StructureAggregateNumericField) -> None:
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
    add(
        "median_single_stake_jpy",
        "conservative > gamble >> diversified",
        median_values.get("conservative", 0.0) > median_values.get("gamble", 0.0)
        and median_values.get("gamble", 0.0) > median_values.get("diversified", 0.0) * 1.5,
        "median_single_stake_jpy",
    )
    add(
        "mean_bet_type_hhi",
        "diversified < conservative < aggressive",
        _check_strictly_increasing(
            _values_for_keys(structure_by_preset, keys, "mean_bet_type_hhi"),
            ("diversified", "conservative", "aggressive"),
        ),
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
    add(
        "ticket_hit_rate",
        "diversified > conservative > aggressive",
        _check_strictly_decreasing(
            _values_for_keys(structure_by_preset, keys, "ticket_hit_rate"),
            ("diversified", "conservative", "aggressive"),
        ),
        "ticket_hit_rate",
    )
    return checks


def _preset_summary_from_artifact(raw: dict[str, Any], preset_key: str) -> dict[str, float | int]:
    for preset in raw.get("presets", []):
        if preset.get("key") == preset_key:
            return {
                "n_bets": int(preset.get("n_bets", 0)),
                "n_races": int(preset.get("n_races", 0)),
                "hit_rate": float(preset.get("hit_rate", 0.0)),
                "roi": float(preset.get("roi", 0.0)),
            }
    return {"n_bets": 0, "n_races": 0, "hit_rate": 0.0, "roi": 0.0}


def evaluate_gamble_v2_parity(
    *,
    v3_artifact_path: Path = DEFAULT_ARTIFACT_PATH,
    v2_baseline_path: Path = DEFAULT_V2_BASELINE_PATH,
) -> list[GambleParityCheck]:
    """H2: v3 gamble と v2 baseline aggressive の summary 近似 (historical artifact 比較)."""
    v3_raw: dict[str, Any] = json.loads(v3_artifact_path.read_text(encoding="utf-8"))
    v2_raw: dict[str, Any] = json.loads(v2_baseline_path.read_text(encoding="utf-8"))
    v3 = _preset_summary_from_artifact(v3_raw, "gamble")
    v2 = _preset_summary_from_artifact(v2_raw, "aggressive")

    checks: list[GambleParityCheck] = []
    for metric, tolerance, limit in (
        ("n_bets", "±15%", 0.15),
        ("hit_rate", "±5pt", 0.05),
        ("roi", "±5pt", 0.05),
    ):
        v3_val = float(v3[metric])
        v2_val = float(v2[metric])
        abs_delta = abs(v3_val - v2_val)
        rel_delta_pct = (abs_delta / v2_val * 100.0) if v2_val != 0 else None
        passed = v2_val == 0 or abs_delta / v2_val <= limit if metric == "n_bets" else abs_delta <= limit
        checks.append(
            {
                "metric": metric,
                "v2_aggressive": v2_val,
                "v3_gamble": v3_val,
                "abs_delta": abs_delta,
                "rel_delta_pct": rel_delta_pct,
                "tolerance": tolerance,
                "passed": passed,
            }
        )
    return checks


def collect_structure_for_preset(
    *,
    preset_key: str,
    label: str,
    base_params: Any,
    window_to_path: dict[str, Path],
    settlement_supplements: dict[str, Path],
    max_races_per_window: int = 0,
) -> TacticStructureAggregate:
    """全 OOF 窓で構造行を収集し集約する."""
    tactic: ProRaceTactic = DASHBOARD_PRESET_TO_TACTIC[preset_key]
    params = portfolio_params_for_preset_milp(base_params, preset_key)
    softmax_temperature = load_meta_softmax_temperature() if params.meta_selection_weight_mode == "softmax" else None
    all_rows: list[PresetRaceStructureRow] = []
    for window_key, pred_path in window_to_path.items():
        df = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = settlement_supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            supplement_rows = load_payout_supplement_csv(supplement_path)
        window_rows = collect_preset_race_structure_rows(
            df=df,
            params=params,
            pro_race_tactic=tactic,
            supplement_payout_rows=supplement_rows,
            max_races=max_races_per_window,
            softmax_temperature=softmax_temperature,
        )
        all_rows.extend(window_rows)
        logger.info(
            "構造行収集完了",
            preset=preset_key,
            window=window_key,
            n_bet_races=len(window_rows),
        )
    aggregate = aggregate_structure_rows(all_rows)
    aggregate["preset_key"] = preset_key
    aggregate["label"] = label
    return aggregate


def build_tactic_preset_v3_oof_analysis_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    v3_artifact_path: Path = DEFAULT_ARTIFACT_PATH,
    v2_baseline_path: Path = DEFAULT_V2_BASELINE_PATH,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    max_races_per_window: int = 0,
) -> TacticPresetV3OofAnalysisArtifact:
    """O2 構造分析 artifact を生成する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    supplements = resolve_settlement_supplements(
        window_to_path=resolved_windows,
        settlement_dir=settlement_dir,
        export_missing=False,
    )
    structure_by_preset: dict[str, TacticStructureAggregate] = {}
    for key, label in BACKTEST_PRESET_KEYS:
        if key == "standard":
            continue
        structure_by_preset[key] = collect_structure_for_preset(
            preset_key=key,
            label=label,
            base_params=base_params,
            window_to_path=resolved_windows,
            settlement_supplements=supplements,
            max_races_per_window=max_races_per_window,
        )

    section_61 = evaluate_v3_section_61(structure_by_preset)
    gamble_parity = evaluate_gamble_v2_parity(
        v3_artifact_path=v3_artifact_path,
        v2_baseline_path=v2_baseline_path,
    )
    pass_count = sum(1 for check in section_61 if check["passed"])
    hypotheses = {
        "H1_aggressive_max_n_bet_races": section_61[0]["passed"],
        "H2_gamble_v2_aggressive_parity": all(row["passed"] for row in gamble_parity),
        "H3_conservative_diversify_unchanged_order": section_61[4]["passed"] and section_61[5]["passed"],
        "H4_section_61_improved_vs_v2": pass_count >= 3,
    }
    return TacticPresetV3OofAnalysisArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="tactic_preset_v3_o2_structure",
        params_toml=str(params_toml),
        v3_backtest_artifact=str(v3_artifact_path),
        v2_baseline_artifact=str(v2_baseline_path),
        windows={key: str(path) for key, path in resolved_windows.items()},
        structure_by_preset=structure_by_preset,
        section_61_checks=section_61,
        section_61_pass_count=pass_count,
        section_61_total=len(section_61),
        gamble_parity_checks=gamble_parity,
        gamble_parity_pass=all(row["passed"] for row in gamble_parity),
        hypotheses=hypotheses,
    )


def write_tactic_preset_v3_oof_analysis_artifact(
    artifact: TacticPresetV3OofAnalysisArtifact,
    *,
    output_path: Path = DEFAULT_STRUCTURE_ARTIFACT_PATH,
) -> Path:
    """JSON artifact を書き出す."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(artifact)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def load_v3_backtest_meta(*, artifact_path: Path = DEFAULT_ARTIFACT_PATH) -> dict[str, Any] | None:
    """preset_backtest_milp.json のメタを返す."""
    return load_preset_backtest_milp_meta(artifact_path=artifact_path)
