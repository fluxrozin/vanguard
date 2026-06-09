"""P1 AUD-6〜10: 未反映実装の eval BT (Gate 待ち不要 · 開発 TOML)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.decision_fnr import (
    DEFAULT_DECISION_SHADOW_MODEL_PATH,
    load_race_decision_scores_for_portfolio,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    _load_oof_predictions,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import materialize_t6_eval_oof_paths
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml, simulate_window
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

logger = structlog.get_logger()

APPROACH = "phase_p1_unreflected_impl_bt"
APPROACH_VERSION = "p1_aud6_10_eval_v1"
PRESET_KEY_STANDARD = "standard"

DEFAULT_JSON = Path("artifacts/monitoring/phase_p1_unreflected_impl_bt_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_p1_unreflected_impl_bt_20260608.md")
SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "p1_unreflected_impl_bt_eval"

SHADOW_KELLY_QUARTER = Path("configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml")
SHADOW_ZONE_FILTER = Path("configs/portfolio/budget_profile_5000_180000_shadow_zone_filter.toml")
SHADOW_RACE_TYPE_FILTER = Path("configs/portfolio/budget_profile_5000_180000_shadow_race_type_filter.toml")
SHADOW_DECISION_THR_005 = Path("configs/portfolio/budget_profile_5000_180000_shadow_decision_thr_005.toml")
FIRM_BOUNDED_CONFIG = Path("artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml")

P1Verdict = Literal["BT_COMPLETE", "SKIPPED", "ERROR"]


class PhaseP1Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    bt_status: str
    oof_windows: dict[str, str]
    baseline: dict[str, object]
    variants: list[dict[str, object]]
    notes: list[str]


@dataclass(frozen=True)
class P1VariantSpec:
    """未反映機能 1 件分の BT 仕様."""

    aud_id: str
    phase: str
    feature: str
    prod_state: str
    variant_state: str
    params_toml: Path = DEFAULT_PARAMS_TOML
    budget_profile_path: Path | None = None
    overlay_toml: Path | None = None
    use_milp_decision_path: bool = False


P1_VARIANTS: tuple[P1VariantSpec, ...] = (
    P1VariantSpec(
        aud_id="AUD-6",
        phase="P1",
        feature="quarter_kelly",
        prod_state="kelly_fraction=0.125",
        variant_state="kelly_fraction=0.25",
        budget_profile_path=SHADOW_KELLY_QUARTER,
    ),
    P1VariantSpec(
        aud_id="AUD-7",
        phase="P2",
        feature="zone_filter",
        prod_state="zone_filter_enabled=false",
        variant_state="zone_filter_enabled=true",
        overlay_toml=SHADOW_ZONE_FILTER,
    ),
    P1VariantSpec(
        aud_id="AUD-8",
        phase="P4",
        feature="firm_bounded",
        prod_state="doctrine_alpha=0.0",
        variant_state="doctrine_alpha=0.10 (firm_bounded opt)",
        params_toml=FIRM_BOUNDED_CONFIG,
    ),
    P1VariantSpec(
        aud_id="AUD-9",
        phase="P5",
        feature="decision_threshold",
        prod_state="decision_score_threshold=0.0",
        variant_state="decision_score_threshold=0.05",
        overlay_toml=SHADOW_DECISION_THR_005,
        use_milp_decision_path=True,
    ),
    P1VariantSpec(
        aud_id="AUD-10",
        phase="P6",
        feature="race_type_filter",
        prod_state="race_type_filter_enabled=false",
        variant_state="race_type_filter_enabled=true",
        overlay_toml=SHADOW_RACE_TYPE_FILTER,
    ),
)


def resolve_variant_params(spec: P1VariantSpec) -> PortfolioParams:
    """Shadow / 開発 TOML から PortfolioParams を解決する."""
    if spec.budget_profile_path is not None:
        return load_params_from_toml(spec.params_toml, budget_profile_path=spec.budget_profile_path)
    if spec.overlay_toml is not None:
        return load_params_from_toml(spec.overlay_toml)
    return load_params_from_toml(spec.params_toml)


def _extract_standard_roi(artifact: dict[str, object]) -> float | None:
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == PRESET_KEY_STANDARD:
            roi = block.get("roi")
            if isinstance(roi, (int, float)):
                return float(roi)
    return None


def _extract_all_preset_rois(artifact: dict[str, object]) -> dict[str, float | None]:
    lt = as_dict(artifact.get("longterm"))
    out: dict[str, float | None] = {}
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        key = str(block.get("key", ""))
        roi = block.get("roi")
        out[key] = float(roi) if isinstance(roi, (int, float)) else None
    return out


def _read_toml_scalar(path: Path, key: str, default: object = None) -> object:
    import tomllib

    if not path.is_file():
        return default
    with path.open("rb") as handle:
        payload = tomllib.load(handle)
    return payload.get(key, default)


def _params_snapshot(params: PortfolioParams, *, source_toml: Path | None = None) -> dict[str, object]:
    """比較用に主要キーのみ記録する."""
    doctrine_alpha = 0.0
    if source_toml is not None:
        raw = _read_toml_scalar(source_toml, "doctrine_alpha")
        if isinstance(raw, (int, float)):
            doctrine_alpha = float(raw)
    return {
        "staking_mode": params.staking_mode,
        "kelly_fraction": params.kelly_fraction,
        "zone_filter_enabled": params.zone_filter_enabled,
        "doctrine_alpha": doctrine_alpha,
        "decision_score_threshold": params.decision_score_threshold,
        "decision_model_path": params.decision_model_path,
        "race_type_filter_enabled": params.race_type_filter_enabled,
    }


def _run_pro_quint_variant_bt(
    *,
    window_paths: dict[str, Path],
    params: PortfolioParams,
    output_path: Path,
    label: str,
) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=SETTLEMENT_SUBDIR / label,
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_pro_quint_backtest_review_artifact(
        window_to_path=window_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        base_params=params,
        settlement_supplements=supplements,
        config=cfg,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    std_roi = _extract_standard_roi(cast(dict[str, object], artifact))
    return {
        "output_path": str(output_path),
        "standard_combined_roi": std_roi,
        "standard_combined_roi_pct": std_roi * 100.0 if std_roi is not None else None,
        "preset_rois": _extract_all_preset_rois(cast(dict[str, object], artifact)),
        "window_keys": list(window_paths.keys()),
    }


def _run_milp_decision_standard_bt(
    *,
    window_paths: dict[str, Path],
    params: PortfolioParams,
    output_path: Path,
) -> dict[str, object]:
    """AUD-9: MILP 経路 (simulate_window) で decision 閾値を評価する."""
    from vanguard.analysis.bet_type_calibrator import load_calibrators

    calibrators = load_calibrators(Path("models"))
    if calibrators is None:
        calibrators = load_calibrators(Path("artifacts/models"))

    all_tickets: list[pd.DataFrame] = []
    per_window: list[dict[str, object]] = []
    threshold = float(params.decision_score_threshold)
    model_path = Path(params.decision_model_path) if params.decision_model_path else DEFAULT_DECISION_SHADOW_MODEL_PATH

    for window_key, pred_path in window_paths.items():
        pred_df = _load_oof_predictions(pred_path)
        decision_scores: pd.DataFrame | None = None
        if threshold > 0.0 and model_path.is_file():
            decision_scores = load_race_decision_scores_for_portfolio(pred_df, model_path=model_path)
        result = simulate_window(
            window_key,
            pred_df,
            params,
            calibrators=calibrators,
            decision_scores=decision_scores,
            decision_score_threshold=threshold,
        )
        if not result.tickets.empty:
            all_tickets.append(result.tickets)
        summary = _summarize_simulation_tickets(result.tickets)
        per_window.append(
            {
                "window_key": window_key,
                "roi": summary.get("roi"),
                "n_bets": summary.get("n_bets"),
                "n_bet_races": summary.get("n_bet_races"),
            }
        )

    combined = pd.concat(all_tickets, ignore_index=True) if all_tickets else pd.DataFrame()
    combined_summary = _summarize_simulation_tickets(combined)
    roi = as_float(combined_summary.get("roi"))
    payload = {
        "approach": "milp_decision_standard",
        "decision_score_threshold": threshold,
        "decision_model_path": str(model_path),
        "per_window": per_window,
        "combined": combined_summary,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "output_path": str(output_path),
        "standard_combined_roi": roi,
        "standard_combined_roi_pct": roi * 100.0 if roi is not None else None,
        "preset_rois": {PRESET_KEY_STANDARD: roi},
        "window_keys": list(window_paths.keys()),
        "simulation_path": "milp_simulate_window",
    }


def _run_variant_bt(
    *,
    spec: P1VariantSpec,
    window_paths: dict[str, Path],
    output_root: Path,
) -> dict[str, object]:
    params = resolve_variant_params(spec)
    label = spec.aud_id.lower().replace("-", "")
    output_path = output_root / f"{label}_variant_bt.json"

    try:
        if spec.use_milp_decision_path:
            bt = _run_milp_decision_standard_bt(
                window_paths=window_paths,
                params=params,
                output_path=output_path,
            )
        else:
            bt = _run_pro_quint_variant_bt(
                window_paths=window_paths,
                params=params,
                output_path=output_path,
                label=label,
            )
        return {
            "aud_id": spec.aud_id,
            "phase": spec.phase,
            "feature": spec.feature,
            "prod_state": spec.prod_state,
            "variant_state": spec.variant_state,
            "params_snapshot": _params_snapshot(
                params,
                source_toml=spec.params_toml if spec.aud_id == "AUD-8" else spec.overlay_toml,
            ),
            "verdict": "BT_COMPLETE",
            "bt": bt,
        }
    except Exception as exc:
        logger.exception("p1_variant_bt_failed", aud_id=spec.aud_id, error=str(exc))
        return {
            "aud_id": spec.aud_id,
            "phase": spec.phase,
            "feature": spec.feature,
            "prod_state": spec.prod_state,
            "variant_state": spec.variant_state,
            "verdict": "ERROR",
            "error": str(exc),
        }


def run_phase_p1_unreflected_impl_bt(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    skip_baseline_if_exists: bool = False,
) -> PhaseP1Artifact:
    """AUD-6〜10 を baseline (本番相当) vs variant (Shadow) で eval BT する."""
    window_paths = materialize_t6_eval_oof_paths()
    output_root = json_path.parent / "p1_unreflected_impl_bt_runs"

    baseline_path = output_root / "baseline_pro_quint_bt.json"
    baseline_prod_params = load_params_from_toml(DEFAULT_PARAMS_TOML)

    if skip_baseline_if_exists and baseline_path.is_file():
        baseline_bt = json.loads(baseline_path.read_text(encoding="utf-8"))
        baseline_summary = {
            "output_path": str(baseline_path),
            "standard_combined_roi": _extract_standard_roi(baseline_bt),
            "reused_existing": True,
        }
        std_roi = baseline_summary["standard_combined_roi"]
        if isinstance(std_roi, (int, float)):
            baseline_summary["standard_combined_roi_pct"] = float(std_roi) * 100.0
    else:
        baseline_run = _run_pro_quint_variant_bt(
            window_paths=window_paths,
            params=baseline_prod_params,
            output_path=baseline_path,
            label="baseline",
        )
        baseline_summary = {
            **baseline_run,
            "params_snapshot": _params_snapshot(baseline_prod_params, source_toml=DEFAULT_PARAMS_TOML),
            "label": "production_equivalent",
        }

    baseline_std_roi = as_float(baseline_summary.get("standard_combined_roi"))
    variants: list[dict[str, object]] = []
    for spec in P1_VARIANTS:
        row = _run_variant_bt(spec=spec, window_paths=window_paths, output_root=output_root)
        variant_roi = as_float(as_dict(row.get("bt")).get("standard_combined_roi"))
        delta_pp: float | None = None
        if baseline_std_roi is not None and variant_roi is not None:
            delta_pp = (variant_roi - baseline_std_roi) * 100.0
        row["delta_vs_baseline_std_roi_pp"] = delta_pp
        variants.append(row)
        logger.info(
            "p1_variant_complete",
            aud_id=spec.aud_id,
            verdict=row.get("verdict"),
            variant_roi_pct=variant_roi * 100.0 if variant_roi is not None else None,
            delta_pp=delta_pp,
        )

    completed = sum(1 for v in variants if v.get("verdict") == "BT_COMPLETE")
    bt_status = "COMPLETE" if completed == len(P1_VARIANTS) else "PARTIAL"

    notes = [
        "eval 窓 = Phase T promoted L1 (t5 ext_a v2c top2 calibrated) · T6 materialize OOF。",
        "baseline = 本番相当 (DEFAULT_PARAMS + budget_profile ⅛ Kelly)。",
        "本番 TOML / flag は変更しない (開発 Shadow BT のみ)。",
        "AUD-9 は pro_quint 非対応のため MILP simulate_window (標準 preset 相当) で評価。",
        "結果は Gate 合議前の参考 BT。採用判断は execution-backlog / checklist を参照。",
    ]

    artifact = PhaseP1Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        bt_status=bt_status,
        oof_windows={k: str(v) for k, v in window_paths.items()},
        baseline=cast(dict[str, object], baseline_summary),
        variants=variants,
        notes=notes,
    )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_phase_p1_markdown(artifact, json_path=json_path), encoding="utf-8")
    return artifact


def render_phase_p1_markdown(artifact: PhaseP1Artifact, *, json_path: Path = DEFAULT_JSON) -> str:
    """P1 AUD-6〜10 evidence Markdown."""
    baseline = as_dict(artifact.get("baseline"))
    baseline_roi_pct = as_float(baseline.get("standard_combined_roi_pct"))
    baseline_roi_str = f"{baseline_roi_pct:.1f}%" if baseline_roi_pct is not None else "—"

    variant_lines: list[str] = []
    for row in artifact.get("variants") or []:
        block = as_dict(row)
        bt = as_dict(block.get("bt"))
        roi_pct = as_float(bt.get("standard_combined_roi_pct"))
        delta = as_float(block.get("delta_vs_baseline_std_roi_pp"))
        roi_str = f"{roi_pct:.1f}%" if roi_pct is not None else "—"
        delta_str = f"{delta:+.1f}pp" if delta is not None else "—"
        variant_lines.append(
            f"| **{block.get('aud_id')}** | {block.get('feature')} | {block.get('prod_state')} | "
            f"{block.get('variant_state')} | **{block.get('verdict')}** | {roi_str} | {delta_str} |"
        )

    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))

    completed_count = sum(1 for v in (artifact.get("variants") or []) if as_dict(v).get("verdict") == "BT_COMPLETE")
    variant_total = len(artifact.get("variants") or [])

    return f"""# P1 — 未反映実装 BT (AUD-6〜10)

- generated_at: `{artifact.get("generated_at")}`
- bt_status: **`{artifact.get("bt_status")}`**
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. 要点

| 項目 | 値 |
| --- | --- |
| **baseline (本番相当) 標準 ROI** | **{baseline_roi_str}** |
| **完了 variant 数** | **{completed_count} / {variant_total}** |
| **OOF** | Phase T promoted eval 窓 |

## 1. Variant 比較 (標準 preset 合算 ROI)

| ID | 機能 | 本番 | Shadow | 判定 | 標準 ROI | Δ baseline |
| --- | --- | --- | --- | --- | ---: | ---: |
{chr(10).join(variant_lines)}

## 2. baseline

- JSON: `{baseline.get("output_path", "—")}`
- 標準 ROI: **{baseline_roi_str}**

## 3. 注意

{note_lines}

JSON 正本: `{json_path}`
"""
