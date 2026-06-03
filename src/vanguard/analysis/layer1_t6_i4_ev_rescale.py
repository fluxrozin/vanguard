"""Phase I4: odds drift / expected settlement odds / EV 再スケール診断."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd

from vanguard.analysis.layer1_t6_i3_calibration import (
    I3OofSource,
    compute_ev_band_diagnostics,
    load_i3_calibration_pool,
)
from vanguard.analysis.layer1_t6_i3b_calibration import (
    EVAL_WINDOWS,
    PRIMARY_OOF_SOURCE,
    _fit_pool_for_target,
    apply_i3b_holdout_calibration,
)
from vanguard.analysis.layer1_t6_odds_drift import (
    DriftModelVersion,
    apply_loo_expected_settlement_odds,
    assess_drift_leak_risk,
)
from vanguard.analysis.object_coercion import (
    as_dict,
    as_float,
    as_list,
    fmt_screening_effective,
    screening_effective_from_inversion,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, SETTLEMENT_ODDS_COLUMN
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v31_t6_native_failure_analysis import collect_d6_funnel_analysis

APPROACH = "layer1_t6_i4_odds_drift_ev_rescale"
APPROACH_VERSION = "layer1_t6_i4_odds_drift_ev_rescale_v1"

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_i4_odds_drift_ev_rescale_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_i4_odds_drift_ev_rescale_20260603.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_t6_native/i4_ev_rescale")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_native_i3"

I4ProbabilitySource = Literal["c0_raw", "c8_race_wise_popularity_band"]
I4OddsSource = Literal[
    "pre_race_odds_t6",
    "expected_settlement_odds_v1",
    "expected_settlement_odds_v2",
    "expected_settlement_odds_v3",
]
I4EvPatternId = Literal["E0", "E1", "E2", "E3", "E4", "E5"]

I4_EV_PATTERNS: tuple[I4EvPatternId, ...] = ("E0", "E1", "E2", "E3", "E4", "E5")

I4_EV_PATTERN_SPEC: dict[I4EvPatternId, tuple[I4ProbabilitySource, I4OddsSource]] = {
    "E0": ("c0_raw", "pre_race_odds_t6"),
    "E1": ("c0_raw", "expected_settlement_odds_v1"),
    "E2": ("c0_raw", "expected_settlement_odds_v2"),
    "E3": ("c0_raw", "expected_settlement_odds_v3"),
    "E4": ("c8_race_wise_popularity_band", "pre_race_odds_t6"),
    "E5": ("c8_race_wise_popularity_band", "expected_settlement_odds_v3"),
}

I4_EV_LABELS: dict[I4EvPatternId, str] = {
    "E0": "raw + pre_race_odds_t6 (現行基準)",
    "E1": "raw + expected_settlement_odds_v1",
    "E2": "raw + expected_settlement_odds_v2 (+ odds_band)",
    "E3": "raw + expected_settlement_odds_v3 (+ odds/popularity band)",
    "E4": "c8 race+pop + pre_race_odds_t6",
    "E5": "c8 race+pop + expected_settlement_odds_v3",
}

DRIFT_VERSION_BY_ODDS: dict[I4OddsSource, DriftModelVersion | None] = {
    "pre_race_odds_t6": None,
    "expected_settlement_odds_v1": "v1",
    "expected_settlement_odds_v2": "v2",
    "expected_settlement_odds_v3": "v3",
}


class I4EvRescaleArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    protocol: str
    primary_probability: str
    reference_probability: str
    ev_patterns: list[str]
    drift_models: dict[str, object]
    ev_patterns_results: dict[str, object]
    judgment: dict[str, object]
    prohibition: list[str]


def _fmt(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "OK" if value else "NG"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def _pct_roi(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def _build_probability_map(pool: pd.DataFrame) -> dict[I4ProbabilitySource, np.ndarray]:
    return {
        "c0_raw": apply_i3b_holdout_calibration(pool, "c0_raw"),
        "c8_race_wise_popularity_band": apply_i3b_holdout_calibration(pool, "c8_race_wise_popularity_band"),
    }


def _build_drift_odds_columns(pool: pd.DataFrame) -> tuple[dict[str, pd.Series], dict[str, object]]:
    drift_results: dict[str, object] = {}
    odds_columns: dict[str, pd.Series] = {
        "pre_race_odds_t6": pd.to_numeric(pool[PRE_RACE_ODDS_T6_COLUMN], errors="coerce"),
    }
    for odds_key, version in DRIFT_VERSION_BY_ODDS.items():
        if version is None or odds_key == "pre_race_odds_t6":
            continue
        predicted, loo_meta = apply_loo_expected_settlement_odds(
            pool,
            version=version,
            eval_windows=EVAL_WINDOWS,
            fit_pool_for_target=_fit_pool_for_target,
        )
        odds_columns[odds_key] = predicted
        drift_results[odds_key] = {
            **loo_meta,
            "leak_risk": assess_drift_leak_risk(pool, predicted),
        }
    return odds_columns, drift_results


def write_i4_oof_windows(
    pool: pd.DataFrame,
    proba: np.ndarray,
    purchase_odds: pd.Series,
    *,
    pattern_id: I4EvPatternId,
    output_root: Path = DEFAULT_OOF_ROOT,
) -> dict[str, Path]:
    """EV パターン用 OOF を書き出す (pre_race_odds_t6 を購入判断オッズとして上書き)."""
    out_dir = output_root / pattern_id
    out_dir.mkdir(parents=True, exist_ok=True)
    work = pool.copy()
    work["pred_proba"] = proba
    work[PRE_RACE_ODDS_T6_COLUMN] = purchase_odds
    settle = pd.to_numeric(work[SETTLEMENT_ODDS_COLUMN], errors="coerce")
    purchase = pd.to_numeric(work[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    aligned = np.isclose(purchase.to_numpy(dtype=float), settle.to_numpy(dtype=float), rtol=0.0, atol=1e-9)
    if float(np.mean(aligned)) >= 0.999:
        msg = f"購入オッズが settlement と完全一致に近い: pattern={pattern_id}"
        raise ValueError(msg)

    paths: dict[str, Path] = {}
    drop_cols = ["pred_proba_raw", "pred_proba_platt", "oof_source", "pred_proba_wf", "window"]
    for window_label, grp in work.groupby("window", observed=True):
        key = str(window_label)
        path = out_dir / f"oof_predictions_{key}.csv"
        grp.drop(columns=drop_cols, errors="ignore").to_csv(path, index=False)
        paths[key] = path
    return paths


def _roi_from_summary(summary: object) -> float | None:
    block = as_dict(summary)
    roi = block.get("roi")
    return float(roi) if isinstance(roi, (int, float)) else None


def _summarize_bet_type_roi(funnel: dict[str, object]) -> list[dict[str, object]]:
    stages = as_list(funnel.get("stages"))
    purchased: dict[str, object] | None = None
    for stage in stages:
        row = as_dict(stage)
        if row.get("stage") == "purchased":
            purchased = row
            break
    if purchased is None:
        return []
    rem = as_dict(purchased.get("remaining_virtual"))
    if not rem.get("available"):
        return []
    return [{"note": "bet_type breakdown requires ticket-level export; see funnel purchased stage counts"}]


def _extract_funnel_highlights(funnel: dict[str, object]) -> dict[str, object]:
    stages = as_list(funnel.get("stages"))
    highlights: dict[str, object] = {}
    for stage in stages:
        row = as_dict(stage)
        key = str(row.get("stage", ""))
        highlights[key] = {
            "n_remaining": row.get("n_remaining"),
            "n_excluded": row.get("n_excluded"),
            "remaining_roi": _roi_from_summary(row.get("remaining_virtual")),
            "excluded_roi": _roi_from_summary(row.get("excluded_virtual")),
        }
    purchased = as_dict(highlights.get("purchased"))
    weak_ev = as_dict(highlights.get("after_weak_ev_exclusion"))
    gate = as_dict(highlights.get("after_gate"))
    all_candidates = as_dict(highlights.get("all_candidates"))
    return {
        "by_stage": highlights,
        "weak_ev_excluded_vs_remaining": {
            "excluded_roi": weak_ev.get("excluded_roi"),
            "remaining_roi": weak_ev.get("remaining_roi"),
            "excluded_beats_remaining": (
                as_float(weak_ev.get("excluded_roi")) is not None
                and as_float(weak_ev.get("remaining_roi")) is not None
                and as_float(weak_ev.get("excluded_roi")) > as_float(weak_ev.get("remaining_roi"))
            ),
        },
        "gate_excluded_vs_pass": {
            "excluded_roi": gate.get("excluded_roi"),
            "pass_roi": gate.get("remaining_roi"),
            "excluded_beats_pass": (
                as_float(gate.get("excluded_roi")) is not None
                and as_float(gate.get("remaining_roi")) is not None
                and as_float(gate.get("excluded_roi")) > as_float(gate.get("remaining_roi"))
            ),
        },
        "purchased_roi": purchased.get("remaining_roi"),
        "skip_virtual_recovery": {
            "all_candidates_roi": all_candidates.get("remaining_roi"),
            "purchased_roi": purchased.get("remaining_roi"),
            "skipped_roi": purchased.get("excluded_roi"),
        },
    }


def _evaluate_ev_pattern(
    pool: pd.DataFrame,
    *,
    pattern_id: I4EvPatternId,
    proba_map: dict[I4ProbabilitySource, np.ndarray],
    odds_columns: dict[str, pd.Series],
    with_funnel: bool = True,
) -> dict[str, object]:
    prob_source, odds_source = I4_EV_PATTERN_SPEC[pattern_id]
    proba = proba_map[prob_source]
    purchase_odds = odds_columns[odds_source]
    ev_diag = compute_ev_band_diagnostics(pool, proba, purchase_odds=purchase_odds)

    by_window: dict[str, object] = {}
    for window_label, grp in pool.groupby("window", observed=True):
        idx = grp.index
        by_window[str(window_label)] = compute_ev_band_diagnostics(
            grp,
            proba[idx.to_numpy()],
            purchase_odds=purchase_odds.loc[idx],
        )

    result: dict[str, object] = {
        "label": I4_EV_LABELS[pattern_id],
        "probability_source": prob_source,
        "odds_source": odds_source,
        "ev_band": ev_diag,
        "ev_band_by_window": by_window,
    }

    if with_funnel:
        paths = write_i4_oof_windows(pool, proba, purchase_odds, pattern_id=pattern_id)
        supplements = resolve_settlement_supplements(
            window_to_path=paths,
            settlement_dir=DEFAULT_SETTLEMENT_SUBDIR,
            export_missing=True,
        )
        funnel = collect_d6_funnel_analysis(
            window_to_path=paths,
            settlement_supplements=supplements,
            normalize_budget_jpy=3000,
        )
        result["d6_funnel"] = funnel
        result["d6_funnel_highlights"] = _extract_funnel_highlights(funnel)
        result["bet_type_note"] = _summarize_bet_type_roi(funnel)

    return result


def _judge_i4_outcome(results: dict[str, I4EvPatternId | dict[str, object]]) -> dict[str, object]:
    pattern_results = {k: v for k, v in results.items() if isinstance(v, dict)}
    baseline = as_dict(pattern_results.get("E0"))
    baseline_ev = as_dict(baseline.get("ev_band"))
    baseline_monotonic = bool(baseline_ev.get("realized_roi_monotonic"))

    def _pattern_row(pattern_id: I4EvPatternId) -> dict[str, object]:
        block = as_dict(pattern_results.get(pattern_id))
        ev = as_dict(block.get("ev_band"))
        monotonic = bool(ev.get("realized_roi_monotonic"))
        inversions = ev.get("realized_roi_inversions")
        baseline_inv = baseline_ev.get("realized_roi_inversions")
        improved = monotonic and not baseline_monotonic
        if not improved and isinstance(inversions, int) and isinstance(baseline_inv, int):
            improved = inversions < baseline_inv
        highlights = as_dict(block.get("d6_funnel_highlights"))
        weak = as_dict(highlights.get("weak_ev_excluded_vs_remaining"))
        gate = as_dict(highlights.get("gate_excluded_vs_pass"))
        return {
            "pattern_id": pattern_id,
            "ev_monotonic": monotonic,
            "realized_roi_inversions": inversions,
            "weak_ev_excluded_beats_remaining": weak.get("excluded_beats_remaining"),
            "gate_excluded_beats_pass": gate.get("excluded_beats_pass"),
            "purchased_roi": highlights.get("purchased_roi"),
            "improved_vs_e0": improved,
        }

    improvements = [_pattern_row(pid) for pid in I4_EV_PATTERNS if pid != "E0"]
    raw_drift_rows = [row for row in improvements if str(row["pattern_id"]) in {"E1", "E2", "E3"}]
    raw_drift_improved = any(bool(row.get("improved_vs_e0")) for row in raw_drift_rows)
    raw_drift_monotonic = any(bool(row.get("ev_monotonic")) for row in raw_drift_rows)

    reference_rows = [row for row in improvements if str(row["pattern_id"]) in {"E4", "E5"}]
    reference_improved = any(bool(row.get("improved_vs_e0")) for row in reference_rows)

    best_raw_drift = max(
        raw_drift_rows,
        key=lambda row: (
            1 if row.get("ev_monotonic") else 0,
            -int(row.get("realized_roi_inversions") or 99),
            float(row.get("purchased_roi") or 0.0),
        ),
        default=None,
    )
    best_reference = max(
        reference_rows,
        key=lambda row: (
            1 if row.get("ev_monotonic") else 0,
            -int(row.get("realized_roi_inversions") or 99),
            float(row.get("purchased_roi") or 0.0),
        ),
        default=None,
    )

    proceed_i5_raw_drift = raw_drift_improved and raw_drift_monotonic
    proceed_i5_c8_reference = reference_improved and not proceed_i5_raw_drift

    return {
        "baseline_e0_ev_monotonic": baseline_monotonic,
        "baseline_e0_inversions": baseline_ev.get("realized_roi_inversions"),
        "baseline_e0_purchased_roi": as_dict(baseline.get("d6_funnel_highlights")).get("purchased_roi"),
        "raw_drift_ev_monotonic_improved": raw_drift_improved,
        "raw_drift_any_monotonic": raw_drift_monotonic,
        "best_raw_drift_pattern": best_raw_drift.get("pattern_id") if isinstance(best_raw_drift, dict) else None,
        "best_reference_pattern": best_reference.get("pattern_id") if isinstance(best_reference, dict) else None,
        "proceed_i5_raw_with_drift": proceed_i5_raw_drift,
        "proceed_i5_c8_reference_only": proceed_i5_c8_reference,
        "proceed_i5_if_ev_monotonic_improves": proceed_i5_raw_drift or proceed_i5_c8_reference,
        "proceed_t6_native_ev_redesign_if_not": not proceed_i5_raw_drift,
        "pattern_comparison": improvements,
        "note": (
            "I4 主問い: raw + expected_settlement で EV 単調性/D6 が修復するか。"
            " raw drift (E1-E3) が改善しない場合は t6-native EV 再設計へ (Branch B)。"
            " c8 参考 (E4/E5) の単調性改善は calibration 効果であり drift 単独の成功ではない。"
        ),
    }


def build_layer1_t6_i4_ev_rescale_artifact(
    *,
    with_funnel: bool = True,
    primary_source: I3OofSource = PRIMARY_OOF_SOURCE,
) -> I4EvRescaleArtifact:
    """I4 odds drift / EV 再スケール診断 artifact を構築する."""
    pool = load_i3_calibration_pool(source=primary_source)
    proba_map = _build_probability_map(pool)
    odds_columns, drift_results = _build_drift_odds_columns(pool)

    pattern_results: dict[str, object] = {}
    for pattern_id in I4_EV_PATTERNS:
        pattern_results[pattern_id] = _evaluate_ev_pattern(
            pool,
            pattern_id=pattern_id,
            proba_map=proba_map,
            odds_columns=odds_columns,
            with_funnel=with_funnel,
        )

    judgment = _judge_i4_outcome(cast(dict[str, I4EvPatternId | dict[str, object]], pattern_results))

    return cast(
        I4EvRescaleArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "I4_odds_drift_ev_rescale",
            "protocol": "leave_one_eval_window_out drift fit; c0_raw primary; c8 reference",
            "primary_probability": "c0_raw",
            "reference_probability": "c8_race_wise_popularity_band",
            "ev_patterns": list(I4_EV_PATTERNS),
            "ev_pattern_labels": I4_EV_LABELS,
            "drift_models": drift_results,
            "ev_patterns_results": pattern_results,
            "judgment": judgment,
            "prohibition": [
                "D6 gate 変更",
                "EV 帯閾値変更",
                "券種構成変更",
                "adoption 更新",
                "freeze / shadow run",
            ],
        },
    )


def save_layer1_t6_i4_ev_rescale_artifact(artifact: I4EvRescaleArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_layer1_t6_i4_ev_rescale_markdown(artifact: I4EvRescaleArtifact) -> str:
    lines: list[str] = [
        "# Layer1 I4: odds drift / expected settlement odds / EV 再スケール診断",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- protocol: {artifact.get('protocol', '')}",
        "- 主軸: c0_raw / 参考: c8 race+pop",
        "",
        "## 1. drift model LOO 結果",
        "",
    ]
    drift = as_dict(artifact.get("drift_models"))
    for odds_key in ("expected_settlement_odds_v1", "expected_settlement_odds_v2", "expected_settlement_odds_v3"):
        block = as_dict(drift.get(odds_key))
        if not block:
            continue
        lines.append(f"### {odds_key}")
        holdout = as_dict(block.get("holdout_by_window"))
        for window, metrics in holdout.items():
            m = as_dict(metrics)
            lines.append(
                f"- {window}: log_mae={_fmt(m.get('log_mae'))}, r2={_fmt(m.get('r2'))}, "
                f"settle_corr={_fmt(m.get('settle_correlation'))}"
            )
        leak = as_dict(block.get("leak_risk"))
        lines.append(f"- leak_risk: `{leak.get('leak_risk_level')}` flags={leak.get('leak_risk_flags')}")
        lines.append("")

    lines.extend(
        [
            "## 2. EV 帯別 ROI / 単調性",
            "",
            "| pattern | EV単調 | 逆転数 | 1.00-1.10 ROI | 1.10-1.25 ROI | 1.25+ ROI |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    results = as_dict(artifact.get("ev_patterns_results"))
    for pattern_id in I4_EV_PATTERNS:
        block = as_dict(results.get(pattern_id))
        ev = as_dict(block.get("ev_band"))
        by_band: dict[str, dict[str, object]] = {}
        for row in as_list(ev.get("by_ev_band")):
            row_dict = as_dict(row)
            if row_dict:
                by_band[str(row_dict.get("ev_band", ""))] = row_dict
        lines.append(
            f"| {pattern_id} | {_fmt(ev.get('realized_roi_monotonic'))} | {ev.get('realized_roi_inversions', '—')} | "
            f"{_pct_roi(as_dict(by_band.get('1.00-1.10')).get('realized_roi'))} | "
            f"{_pct_roi(as_dict(by_band.get('1.10-1.25')).get('realized_roi'))} | "
            f"{_pct_roi(as_dict(by_band.get('1.25以上')).get('realized_roi'))} |"
        )

    lines.extend(["", "## 3. D6 funnel 再評価 (E0 vs E3)", ""])
    for pattern_id in ("E0", "E3", "E5"):
        block = as_dict(results.get(pattern_id))
        hi = as_dict(block.get("d6_funnel_highlights"))
        weak = as_dict(hi.get("weak_ev_excluded_vs_remaining"))
        gate = as_dict(hi.get("gate_excluded_vs_pass"))
        skip = as_dict(hi.get("skip_virtual_recovery"))
        lines.append(f"### {pattern_id}")
        lines.append(
            f"- 弱EV除外: excluded={_pct_roi(weak.get('excluded_roi'))} "
            f"remaining={_pct_roi(weak.get('remaining_roi'))} "
            f"選別={fmt_screening_effective(screening_effective_from_inversion(weak.get('excluded_beats_remaining')))}"
        )
        lines.append(
            f"- gate: excluded={_pct_roi(gate.get('excluded_roi'))} "
            f"pass={_pct_roi(gate.get('pass_roi'))} "
            f"選別={fmt_screening_effective(screening_effective_from_inversion(gate.get('excluded_beats_pass')))}"
        )
        lines.append(f"- 購入={_pct_roi(hi.get('purchased_roi'))} 見送り={_pct_roi(skip.get('skipped_roi'))}")
        lines.append("")

    judgment = as_dict(artifact.get("judgment"))
    lines.extend(
        [
            "## 4. 次工程判定",
            "",
            f"- E0 EV単調: `{judgment.get('baseline_e0_ev_monotonic')}` / "
            f"D6購入={_pct_roi(judgment.get('baseline_e0_purchased_roi'))}",
            f"- raw+drift (E1-E3) 単調性改善: `{judgment.get('raw_drift_ev_monotonic_improved')}`",
            f"- raw+drift で I5 へ: `{judgment.get('proceed_i5_raw_with_drift')}`",
            f"- c8 参考 (E4/E5) のみ改善: `{judgment.get('proceed_i5_c8_reference_only')}`",
            f"- t6-native EV 再設計 (Branch B): `{judgment.get('proceed_t6_native_ev_redesign_if_not')}`",
            "",
            str(judgment.get("note", "")),
        ]
    )
    return "\n".join(lines) + "\n"
