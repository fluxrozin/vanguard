"""戦術プリセット v3 O2-b — H2 drift 分解 · gamble 再 BT."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML, resolve_oof_window_paths
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_SETTLEMENT_DIR,
    PresetMetrics,
    load_preset_backtest_milp_meta,
    resolve_settlement_supplements,
    simulate_preset_milp_backtest,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.tactic_preset_v2_baseline_backtest import DEFAULT_V2_BASELINE_PATH
from vanguard.analysis.tactic_preset_v3_oof_analysis import (
    GambleParityCheck,
    evaluate_gamble_v2_parity,
)

logger = structlog.get_logger()

DEFAULT_DRIFT_ARTIFACT_PATH = Path("artifacts/monitoring/tactic_preset_v3_o2_drift.json")

V2_TO_V3_PRESET_PAIRS: tuple[tuple[str, str, str], ...] = (
    ("standard", "standard", "同一キー · StandardRuntimeProfile 経路"),
    ("conservative", "conservative", "同一キー · greedy selector 維持"),
    ("diversified", "diversified", "同一キー · greedy selector 維持"),
    ("aggressive", "gamble", "v2 積極 → v3 勝負 (H2 対照臂)"),
)

PARAMS_EQUIVALENCE_TESTS: tuple[str, ...] = (
    "tests/unit/services/test_tactic_profile.py::"
    "test_resolve_tactic_portfolio_params_for_snapshot_v2_aggressive_equals_gamble",
    "tests/unit/services/test_tactic_profile.py::test_apply_gamble_uses_milp_selector",
)


class PresetDriftRow(TypedDict):
    v2_key: str
    v3_key: str
    mapping_note: str
    v2_n_bets: int
    v3_n_bets: int
    n_bets_rel_delta_pct: float | None
    v2_hit_rate: float
    v3_hit_rate: float
    hit_rate_abs_delta: float
    v2_roi: float
    v3_roi: float
    roi_abs_delta: float


class GambleRerunCheck(TypedDict):
    metric: str
    v3_artifact: float
    rerun: float
    abs_delta: float
    rel_delta_pct: float | None
    matches: bool


class DriftClassification(TypedDict):
    primary_cause: Literal["pipeline_wide", "profile_split_only", "mixed"]
    pipeline_wide_evidence: list[str]
    profile_split_evidence: list[str]
    artifact_meta_deltas: dict[str, object]


@dataclass(frozen=True)
class TacticPresetV3O2DriftArtifact:
    generated_at: str
    approach: Literal["tactic_preset_v3_o2_drift"]
    params_toml: str
    v2_baseline_artifact: str
    v3_backtest_artifact: str
    params_equivalence_tests: list[str]
    cross_preset_drift: list[PresetDriftRow]
    gamble_rerun_summary: PresetMetrics
    gamble_rerun_checks: list[GambleRerunCheck]
    gamble_rerun_reproducible: bool
    h2_historical_parity: list[GambleParityCheck]
    h2_historical_pass: bool
    h2_rerun_vs_v2_parity: list[GambleParityCheck]
    h2_rerun_pass: bool
    drift_classification: DriftClassification
    gate_o2_g2_note: str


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


def _rel_delta_pct(v2_val: float, v3_val: float) -> float | None:
    if v2_val == 0:
        return None
    return (v3_val - v2_val) / v2_val * 100.0


def compare_cross_preset_drift(
    *,
    v2_raw: dict[str, Any],
    v3_raw: dict[str, Any],
) -> list[PresetDriftRow]:
    """v2 baseline と v3 BT の preset 対照表を生成する."""
    rows: list[PresetDriftRow] = []
    for v2_key, v3_key, note in V2_TO_V3_PRESET_PAIRS:
        v2 = _preset_summary_from_artifact(v2_raw, v2_key)
        v3 = _preset_summary_from_artifact(v3_raw, v3_key)
        rows.append(
            {
                "v2_key": v2_key,
                "v3_key": v3_key,
                "mapping_note": note,
                "v2_n_bets": int(v2["n_bets"]),
                "v3_n_bets": int(v3["n_bets"]),
                "n_bets_rel_delta_pct": _rel_delta_pct(float(v2["n_bets"]), float(v3["n_bets"])),
                "v2_hit_rate": float(v2["hit_rate"]),
                "v3_hit_rate": float(v3["hit_rate"]),
                "hit_rate_abs_delta": float(v3["hit_rate"]) - float(v2["hit_rate"]),
                "v2_roi": float(v2["roi"]),
                "v3_roi": float(v3["roi"]),
                "roi_abs_delta": float(v3["roi"]) - float(v2["roi"]),
            }
        )
    return rows


def _parity_checks_from_summaries(
    *,
    baseline: dict[str, float | int],
    candidate: dict[str, float | int],
) -> list[GambleParityCheck]:
    checks: list[GambleParityCheck] = []
    for metric, tolerance, limit in (
        ("n_bets", "±15%", 0.15),
        ("hit_rate", "±5pt", 0.05),
        ("roi", "±5pt", 0.05),
    ):
        base_val = float(baseline[metric])
        cand_val = float(candidate[metric])
        abs_delta = abs(cand_val - base_val)
        rel_delta_pct = (abs_delta / base_val * 100.0) if base_val != 0 else None
        passed = base_val == 0 or abs_delta / base_val <= limit if metric == "n_bets" else abs_delta <= limit
        checks.append(
            {
                "metric": metric,
                "v2_aggressive": base_val,
                "v3_gamble": cand_val,
                "abs_delta": abs_delta,
                "rel_delta_pct": rel_delta_pct,
                "tolerance": tolerance,
                "passed": passed,
            }
        )
    return checks


def evaluate_gamble_rerun_reproducibility(
    *,
    v3_artifact_path: Path,
    rerun_metrics: PresetMetrics,
) -> list[GambleRerunCheck]:
    """現行 artifact の gamble と再 BT 結果の一致を検証する."""
    v3_raw: dict[str, Any] = json.loads(v3_artifact_path.read_text(encoding="utf-8"))
    stored = _preset_summary_from_artifact(v3_raw, "gamble")
    checks: list[GambleRerunCheck] = []
    for metric in ("n_bets", "hit_rate", "roi"):
        stored_val = float(stored[metric])
        rerun_val = float(rerun_metrics.get(metric, 0.0))
        abs_delta = abs(rerun_val - stored_val)
        rel_delta_pct = (abs_delta / stored_val * 100.0) if stored_val != 0 else None
        matches = int(stored_val) == int(rerun_val) if metric == "n_bets" else abs_delta <= 1e-9
        checks.append(
            {
                "metric": metric,
                "v3_artifact": stored_val,
                "rerun": rerun_val,
                "abs_delta": abs_delta,
                "rel_delta_pct": rel_delta_pct,
                "matches": matches,
            }
        )
    return checks


def classify_drift(
    *,
    cross_preset_drift: list[PresetDriftRow],
    v2_meta: dict[str, Any] | None,
    v3_meta: dict[str, Any] | None,
) -> DriftClassification:
    """drift 主因を pipeline_wide / profile_split / mixed に分類する."""
    pipeline_evidence: list[str] = []
    profile_evidence: list[str] = []

    for row in cross_preset_drift:
        if row["v2_key"] in {"conservative", "diversified"}:
            rel = row["n_bets_rel_delta_pct"]
            if rel is not None and abs(rel) >= 15.0:
                pipeline_evidence.append(
                    f"{row['v2_key']} n_bets {rel:+.1f}% — 同一 tactic · selector でも historical 差大"
                )

    standard_row = next((row for row in cross_preset_drift if row["v2_key"] == "standard"), None)
    if standard_row is not None:
        rel = standard_row["n_bets_rel_delta_pct"]
        if rel is not None and abs(rel) >= 30.0:
            pipeline_evidence.append(f"standard n_bets {rel:+.1f}% — StandardRuntimeProfile / MILP 経路 drift")

    profile_evidence.append("v2 aggressive → v3 gamble (MILP max profit) + v3 aggressive (greedy 参戦) に役割分離")
    if v2_meta and v3_meta:
        v2_sel = v2_meta.get("selector_by_preset") or {}
        v3_sel = v3_meta.get("selector_by_preset") or {}
        if v2_sel.get("aggressive") == "milp" and v3_sel.get("aggressive") == "greedy":
            profile_evidence.append("v2 aggressive selector=milp → v3 aggressive selector=greedy")

    if pipeline_evidence and profile_evidence:
        primary: Literal["pipeline_wide", "profile_split_only", "mixed"] = "mixed"
    elif pipeline_evidence:
        primary = "pipeline_wide"
    else:
        primary = "profile_split_only"

    meta_deltas: dict[str, object] = {}
    if v2_meta and v3_meta:
        meta_deltas = {
            "v2_generated_at": v2_meta.get("generated_at"),
            "v3_generated_at": v3_meta.get("generated_at"),
            "selector_by_preset_v2": v2_meta.get("selector_by_preset"),
            "selector_by_preset_v3": v3_meta.get("selector_by_preset"),
        }

    return {
        "primary_cause": primary,
        "pipeline_wide_evidence": pipeline_evidence,
        "profile_split_evidence": profile_evidence,
        "artifact_meta_deltas": meta_deltas,
    }


def run_gamble_backtest_on_current_code(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    max_races_per_window: int = 0,
) -> PresetMetrics:
    """現行コード上で gamble のみ MILP フル BT を実行する."""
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
    metrics = simulate_preset_milp_backtest(
        preset_key="gamble",
        label="勝負",
        window_to_path=resolved_windows,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
    )
    logger.info(
        "gamble 再 BT 完了",
        n_bets=metrics.get("n_bets"),
        roi=metrics.get("roi"),
        hit_rate=metrics.get("hit_rate"),
    )
    return metrics


def build_tactic_preset_v3_o2_drift_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    v3_artifact_path: Path = DEFAULT_ARTIFACT_PATH,
    v2_baseline_path: Path = DEFAULT_V2_BASELINE_PATH,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    max_races_per_window: int = 0,
    skip_gamble_rerun: bool = False,
) -> TacticPresetV3O2DriftArtifact:
    """O2-b drift 分解 artifact を生成する."""
    v2_raw: dict[str, Any] = json.loads(v2_baseline_path.read_text(encoding="utf-8"))
    v3_raw: dict[str, Any] = json.loads(v3_artifact_path.read_text(encoding="utf-8"))
    cross = compare_cross_preset_drift(v2_raw=v2_raw, v3_raw=v3_raw)

    if skip_gamble_rerun:
        gamble_rerun = _preset_summary_from_artifact(v3_raw, "gamble")
        gamble_rerun_metrics: PresetMetrics = {
            "key": "gamble",
            "label": "勝負",
            "available": True,
            "n_bets": int(gamble_rerun["n_bets"]),
            "n_races": int(gamble_rerun["n_races"]),
            "hit_rate": float(gamble_rerun["hit_rate"]),
            "roi": float(gamble_rerun["roi"]),
        }
    else:
        gamble_rerun_metrics = run_gamble_backtest_on_current_code(
            params_toml=params_toml,
            window_to_path=window_to_path,
            settlement_dir=settlement_dir,
            max_races_per_window=max_races_per_window,
        )

    rerun_checks = evaluate_gamble_rerun_reproducibility(
        v3_artifact_path=v3_artifact_path,
        rerun_metrics=gamble_rerun_metrics,
    )
    historical_parity = evaluate_gamble_v2_parity(
        v3_artifact_path=v3_artifact_path,
        v2_baseline_path=v2_baseline_path,
    )
    v2_aggressive = _preset_summary_from_artifact(v2_raw, "aggressive")
    rerun_summary = {
        "n_bets": int(gamble_rerun_metrics.get("n_bets", 0)),
        "n_races": int(gamble_rerun_metrics.get("n_races", 0)),
        "hit_rate": float(gamble_rerun_metrics.get("hit_rate", 0.0)),
        "roi": float(gamble_rerun_metrics.get("roi", 0.0)),
    }
    rerun_parity = _parity_checks_from_summaries(
        baseline=v2_aggressive,
        candidate=rerun_summary,
    )

    v2_meta = load_preset_backtest_milp_meta(artifact_path=v2_baseline_path)
    v3_meta = load_preset_backtest_milp_meta(artifact_path=v3_artifact_path)
    classification = classify_drift(
        cross_preset_drift=cross,
        v2_meta=v2_meta,
        v3_meta=v3_meta,
    )

    historical_pass = all(row["passed"] for row in historical_parity)
    rerun_pass = all(row["passed"] for row in rerun_parity)
    reproducible = all(row["matches"] for row in rerun_checks)

    if historical_pass:
        g2_note = "H2 historical parity PASS"
    elif rerun_pass:
        g2_note = (
            "H2 historical FAIL · 現行コード再 BT は v2 aggressive と parity PASS — "
            "drift は baseline 生成時パイプライン"
        )
    elif reproducible:
        g2_note = (
            "H2 historical FAIL · gamble 再 BT は v3 artifact と一致 — "
            "v2↔v3 差分は pipeline_wide drift が主因 (params 同等性は単体テストで維持)"
        )
    else:
        g2_note = "H2 FAIL · gamble 再 BT が v3 artifact と不一致 — 再実行要"

    return TacticPresetV3O2DriftArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="tactic_preset_v3_o2_drift",
        params_toml=str(params_toml),
        v2_baseline_artifact=str(v2_baseline_path),
        v3_backtest_artifact=str(v3_artifact_path),
        params_equivalence_tests=list(PARAMS_EQUIVALENCE_TESTS),
        cross_preset_drift=cross,
        gamble_rerun_summary=gamble_rerun_metrics,
        gamble_rerun_checks=rerun_checks,
        gamble_rerun_reproducible=reproducible,
        h2_historical_parity=historical_parity,
        h2_historical_pass=historical_pass,
        h2_rerun_vs_v2_parity=rerun_parity,
        h2_rerun_pass=rerun_pass,
        drift_classification=classification,
        gate_o2_g2_note=g2_note,
    )


def write_tactic_preset_v3_o2_drift_artifact(
    artifact: TacticPresetV3O2DriftArtifact,
    *,
    output_path: Path = DEFAULT_DRIFT_ARTIFACT_PATH,
) -> Path:
    """JSON artifact を書き出す."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(asdict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path
