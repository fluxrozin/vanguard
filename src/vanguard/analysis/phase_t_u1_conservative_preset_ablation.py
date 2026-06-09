"""Phase T U1 — 保守プリセット再設計 ablation (A/B/C 優先順)."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.guide_backtest_metrics import (
    compute_advanced_risk_metrics,
    compute_rolling_roi_metrics,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_u0_three_model_full_comparison import (
    EVAL_SET_FULL,
    prepare_pro_quint_oof,
    write_eval_set_oof_window,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_backtest_review import _preset_guide_analysis, _skip_metrics
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    build_extended_preset_metrics,
    count_oof_races_in_path,
)

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u1_conservative_preset_ablation"
APPROACH = EXPERIMENT_ID
EVAL_KEY = EVAL_SET_FULL.key

V2C_CALIBRATED_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
    "/oof_predictions_full.csv"
)

DEFAULT_JSON = Path(f"artifacts/monitoring/{EXPERIMENT_ID}_20260610.json")
DEFAULT_MD = Path(f"docs/analysis/evidence/{EXPERIMENT_ID}_20260610.md")

AblationPhase = Literal["baseline", "A", "B", "C", "all"]
RunMode = Literal["preflight", "evaluate", "full", "report"]

ABLATION_A_MIN_ODDS_WIDE: tuple[float, ...] = (2.5, 3.0, 3.5, 4.0)
ABLATION_B_FAVORITE_PENALTY: tuple[float, ...] = (0.95, 0.90, 0.85, 0.80)
ABLATION_C_LOW_ODDS_PENALTY: tuple[float, ...] = (0.95, 0.90, 0.85, 0.80)

SIDE_EFFECT_PRESET_KEYS: tuple[str, ...] = ("standard", "diversified", "aggressive", "gamble")


class VariantSpec(TypedDict):
    variant_id: str
    phase: str
    label: str
    param_overrides: dict[str, float | bool]


class AdoptionVerdict(TypedDict):
    meets_minimum: bool
    meets_ideal: bool
    notes: list[str]


@dataclass(frozen=True)
class ConservativeVariantResult:
    spec: VariantSpec
    metrics: dict[str, object]
    guide_analysis: dict[str, object]
    side_effect_roi_delta: dict[str, float | None]


def _date_mask(frame: pd.DataFrame, start: str, end: str) -> pd.Series:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))


def load_v2c_eval_oof(*, oof_path: Path = V2C_CALIBRATED_OOF) -> pd.DataFrame:
    """v2c baseline 正本 OOF を eval 期間で切り出す."""
    if not oof_path.is_file():
        msg = f"v2c calibrated OOF が無い: {oof_path}"
        raise FileNotFoundError(msg)
    raw = pd.read_csv(oof_path)
    scoped = raw.loc[_date_mask(raw, EVAL_SET_FULL.start, EVAL_SET_FULL.end)].copy()
    if scoped.empty:
        msg = f"eval 期間にレースが無い: {EVAL_SET_FULL.start}〜{EVAL_SET_FULL.end}"
        raise ValueError(msg)
    return prepare_pro_quint_oof(scoped, window_key=EVAL_KEY)


def build_ablation_variants(*, phases: Sequence[AblationPhase]) -> list[VariantSpec]:
    """優先順 A → B → C の variant 一覧を返す."""
    want_all = "all" in phases
    ablation_phases = {"A", "B", "C"}
    requested_ablation = want_all or any(p in phases for p in ablation_phases)
    variants: list[VariantSpec] = []
    if "baseline" in phases or want_all or requested_ablation:
        variants.append(
            {
                "variant_id": "baseline",
                "phase": "baseline",
                "label": "現行保守 (U1前・除外なし)",
                "param_overrides": {"wide_min_odds_exclude_enabled": False},
            }
        )
    if "A" in phases or want_all:
        for value in ABLATION_A_MIN_ODDS_WIDE:
            variants.append(
                {
                    "variant_id": f"a_min_odds_wide_{value:.1f}".replace(".", "_"),
                    "phase": "A",
                    "label": f"min_odds_wide={value} (除外)",
                    "param_overrides": {
                        "min_odds_wide": value,
                        "wide_min_odds_exclude_enabled": True,
                    },
                }
            )
    if "B" in phases or want_all:
        for value in ABLATION_B_FAVORITE_PENALTY:
            variants.append(
                {
                    "variant_id": f"b_favorite_penalty_{value:.2f}".replace(".", "_"),
                    "phase": "B",
                    "label": f"favorite_included_wide_ev_penalty={value}",
                    "param_overrides": {"favorite_included_wide_ev_penalty": value},
                }
            )
    if "C" in phases or want_all:
        for value in ABLATION_C_LOW_ODDS_PENALTY:
            variants.append(
                {
                    "variant_id": f"c_low_odds_penalty_{value:.2f}".replace(".", "_"),
                    "phase": "C",
                    "label": f"low_odds_wide_ev_penalty={value} (odds<=3.0)",
                    "param_overrides": {
                        "low_odds_wide_ev_penalty": value,
                        "low_odds_wide_ev_penalty_max_odds": 3.0,
                    },
                }
            )
    return variants


def _make_conservative_resolver(
    overrides: Mapping[str, float | bool],
) -> Callable[[PortfolioParams], PortfolioParams]:
    def _resolve(base: PortfolioParams) -> PortfolioParams:
        params = portfolio_params_for_preset_milp(base, "conservative")
        if overrides:
            params = params.model_copy(update=dict(overrides))
        return params

    return _resolve


def _conservative_spec(overrides: Mapping[str, float | bool]) -> ExperimentPresetRunSpec:
    return ExperimentPresetRunSpec(
        key="conservative",
        label="保守",
        pro_race_tactic="conservative",
        resolve_params=_make_conservative_resolver(overrides),
    )


def _preset_spec_for_key(preset_key: str) -> ExperimentPresetRunSpec:
    from vanguard.analysis.preset_experiment_pipeline import build_experiment_preset_specs

    by_key = {s.key: s for s in build_experiment_preset_specs(include_candidate=False)}
    if preset_key not in by_key:
        msg = f"未知 preset_key: {preset_key}"
        raise KeyError(msg)
    return by_key[preset_key]


def _run_single_preset_metrics(
    *,
    spec: ExperimentPresetRunSpec,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path],
    cfg: LongtermRunConfig,
) -> tuple[dict[str, object], dict[str, object], pd.DataFrame]:
    purchased, skipped, audit_counters = collect_preset_audit_frames(
        spec=spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
    )
    params = spec.resolve_params(base_params)
    if cfg.normalize_budget_jpy is not None:
        from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget

        params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    oof_total = sum(count_oof_races_in_path(p) for p in window_to_path.values())
    n_bet = int(purchased["race_id"].nunique()) if not purchased.empty and "race_id" in purchased.columns else 0
    _skip_metrics(
        n_bet_races=n_bet,
        oof_race_count=oof_total,
        skipped_df=skipped,
        audit_counters=audit_counters,
    )
    guide = _preset_guide_analysis(purchased=purchased, skipped=skipped)
    metrics = build_extended_preset_metrics(
        spec=spec,
        tickets=purchased,
        race_budget_jpy=race_budget,
        target_tickets_min=cfg.target_tickets_min,
        target_tickets_max=cfg.target_tickets_max,
        oof_race_count_total=oof_total,
        oof_race_counts={k: count_oof_races_in_path(p) for k, p in window_to_path.items()},
        selector_mode=str(params.single_race_selector_mode),
    )
    metrics["key"] = spec.key
    metrics["label"] = spec.label
    metrics["risk_advanced"] = compute_advanced_risk_metrics(
        purchased,
        total_profit=as_int(metrics.get("total_profit")),
        max_drawdown_ratio=as_float(metrics.get("max_drawdown")),
    )
    metrics["rolling_roi"] = compute_rolling_roi_metrics(purchased)
    return metrics, guide, purchased


def evaluate_adoption(
    *,
    variant: Mapping[str, object],
    baseline: Mapping[str, object],
) -> AdoptionVerdict:
    """U1 entry §12 の最低/理想条件を判定する."""
    roi = as_float(variant.get("roi"))
    baseline_roi = as_float(baseline.get("roi"))
    purchase_rate = as_float(variant.get("purchase_rate"))
    baseline_purchase = as_float(baseline.get("purchase_rate"))
    max_dd = as_float(variant.get("max_drawdown"))
    baseline_dd = as_float(baseline.get("max_drawdown"))
    monthly_pos = as_float(variant.get("monthly_positive_rate"))
    baseline_monthly = as_float(baseline.get("monthly_positive_rate"))

    roi_pp_delta = (roi - baseline_roi) * 100.0 if roi is not None and baseline_roi is not None else None
    notes: list[str] = []
    meets_roi = roi is not None and (roi >= 1.0 or (roi_pp_delta is not None and roi_pp_delta >= 5.0))
    meets_purchase = (
        purchase_rate is not None and baseline_purchase is not None and purchase_rate < baseline_purchase - 0.01
    )
    meets_dd = max_dd is not None and baseline_dd is not None and max_dd >= baseline_dd - 1e-6
    meets_monthly = monthly_pos is not None and baseline_monthly is not None and monthly_pos >= baseline_monthly - 1e-6

    if not meets_roi:
        notes.append("回収率100%未満かつ現行比+5pp未満")
    if not meets_purchase:
        notes.append("購入率が現行比で明確に低下していない")
    if not meets_dd:
        notes.append("最大DDが悪化")
    if not meets_monthly:
        notes.append("月次プラス率が悪化")

    meets_minimum = meets_roi and meets_purchase and meets_dd and meets_monthly
    meets_ideal = (
        roi is not None
        and roi >= 1.05
        and purchase_rate is not None
        and 0.15 <= purchase_rate <= 0.40
        and monthly_pos is not None
        and monthly_pos >= 0.50
        and meets_dd
    )
    return {"meets_minimum": meets_minimum, "meets_ideal": meets_ideal, "notes": notes}


def _roi_pct(roi: float | None) -> str:
    if roi is None:
        return "—"
    return f"{roi * 100.0:.2f}%"


def run_conservative_ablation_variant(
    *,
    variant: VariantSpec,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path],
    cfg: LongtermRunConfig,
    baseline_side_effect_roi: dict[str, float | None] | None = None,
    check_side_effects: bool = False,
) -> ConservativeVariantResult:
    """1 variant の保守 BT + (任意) 他プリセット副作用."""
    spec = _conservative_spec(variant["param_overrides"])
    metrics, guide, _ = _run_single_preset_metrics(
        spec=spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        cfg=cfg,
    )
    side_effect: dict[str, float | None] = {}
    if check_side_effects and baseline_side_effect_roi is not None:
        for preset_key in SIDE_EFFECT_PRESET_KEYS:
            other_spec = _preset_spec_for_key(preset_key)
            other_metrics, _, _ = _run_single_preset_metrics(
                spec=other_spec,
                window_to_path=window_to_path,
                base_params=base_params,
                settlement_supplements=settlement_supplements,
                cfg=cfg,
            )
            other_roi = as_float(other_metrics.get("roi"))
            base_roi = baseline_side_effect_roi.get(preset_key)
            if other_roi is not None and base_roi is not None:
                side_effect[preset_key] = other_roi - base_roi
            else:
                side_effect[preset_key] = None
    return ConservativeVariantResult(
        spec=variant,
        metrics=metrics,
        guide_analysis=guide,
        side_effect_roi_delta=side_effect,
    )


def render_ablation_markdown(artifact: dict[str, object]) -> str:
    """evidence Markdown を生成する."""
    lines = [
        "# Phase T U1 — 保守プリセット再設計 ablation",
        "",
        "## 要点",
        "",
        "- **この文書の目的**: 保守プリセット再設計 ablation (A→B→C) の結果を記録する。",
        "- **読者が取る判断**: 採用候補があるか、次 phase に進むか。",
        f"- **いま関係あること**: 正本 eval `{EVAL_KEY}` · モデル v2c baseline。",
        "",
        f"- generated_at: **{artifact.get('generated_at', '')}**",
        f"- experiment_id: `{artifact.get('experiment_id', '')}`",
        f"- phases_run: {artifact.get('phases_run')}",
        "",
        "## 1. ベースライン (現行保守)",
        "",
    ]
    baseline = as_dict(artifact.get("baseline"))
    lines.extend(
        [
            f"- ROI: **{_roi_pct(as_float(baseline.get('roi')))}**",
            f"- 購入率: **{as_float(baseline.get('purchase_rate')) * 100.0:.2f}%**"
            if baseline.get("purchase_rate") is not None
            else "- 購入率: —",
            f"- 最大DD: **{as_float(baseline.get('max_drawdown')):.4f}**"
            if baseline.get("max_drawdown") is not None
            else "- 最大DD: —",
            "",
        ]
    )
    for phase_key, title in (
        ("phase_a_results", "2. Ablation A — min_odds_wide 除外"),
        ("phase_b_results", "3. Ablation B — 1番人気ワイド EV ペナルティ"),
        ("phase_c_results", "4. Ablation C — 低オッズワイド EV ペナルティ"),
    ):
        lines.append(f"## {title}")
        lines.append("")
        rows = as_list(artifact.get(phase_key))
        if not rows:
            lines.append("- (未実行)")
            lines.append("")
            continue
        lines.append("| variant | ROI | 購入率 | 最大DD | 最低条件 | 理想 |")
        lines.append("| --- | ---: | ---: | ---: | --- | --- |")
        for row_obj in rows:
            row = as_dict(row_obj)
            verdict = as_dict(row.get("adoption"))
            lines.append(
                "| {label} | {roi} | {pr:.2f}% | {dd:.4f} | {min_ok} | {ideal} |".format(
                    label=row.get("label", ""),
                    roi=_roi_pct(as_float(row.get("roi"))),
                    pr=(as_float(row.get("purchase_rate")) or 0.0) * 100.0,
                    dd=as_float(row.get("max_drawdown")) or 0.0,
                    min_ok="OK" if verdict.get("meets_minimum") else "NG",
                    ideal="OK" if verdict.get("meets_ideal") else "—",
                )
            )
        lines.append("")
    recommendation = as_dict(artifact.get("recommendation"))
    lines.extend(
        [
            "## 5. 推奨",
            "",
            f"- next_phase: **{recommendation.get('next_phase', 'pending')}**",
            f"- best_variant: **{recommendation.get('best_variant_id', 'none')}**",
            "",
        ]
    )
    for note in as_list(recommendation.get("narrative")):
        lines.append(f"- {note}")
    lines.append("")
    return "\n".join(lines)


def _summarize_variant_row(result: ConservativeVariantResult, *, baseline: dict[str, object]) -> dict[str, object]:
    metrics = result.metrics
    verdict = evaluate_adoption(variant=metrics, baseline=baseline)
    return {
        "variant_id": result.spec["variant_id"],
        "phase": result.spec["phase"],
        "label": result.spec["label"],
        "param_overrides": result.spec["param_overrides"],
        "roi": metrics.get("roi"),
        "purchase_rate": metrics.get("purchase_rate"),
        "max_drawdown": metrics.get("max_drawdown"),
        "monthly_positive_rate": metrics.get("monthly_positive_rate"),
        "n_bet_races": metrics.get("n_bet_races"),
        "mean_tickets_per_bet_race": metrics.get("mean_tickets_per_bet_race"),
        "guide_analysis": result.guide_analysis,
        "side_effect_roi_delta": result.side_effect_roi_delta,
        "adoption": verdict,
    }


def run_phase_t_u1_conservative_preset_ablation(
    *,
    mode: RunMode = "full",
    phases: Sequence[AblationPhase] = ("all",),
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    max_races_per_window: int = 0,
    oof_path: Path = V2C_CALIBRATED_OOF,
) -> dict[str, object]:
    """保守プリセット ablation を優先順 A→B→C で実行する."""
    variant_specs = build_ablation_variants(phases=phases)
    artifact: dict[str, object] = {
        "experiment_id": EXPERIMENT_ID,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "evaluation_set": EVAL_KEY,
        "model": "v2c_baseline",
        "oof_path": str(oof_path),
        "phases_run": list(phases),
        "variants_planned": [v["variant_id"] for v in variant_specs],
    }

    if mode == "preflight":
        load_v2c_eval_oof(oof_path=oof_path)
        artifact["status"] = "PREFLIGHT_OK"
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return artifact

    if mode == "report":
        if not json_path.is_file():
            msg = f"ablation JSON が無い: {json_path}"
            raise FileNotFoundError(msg)
        loaded = json.loads(json_path.read_text(encoding="utf-8"))
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_ablation_markdown(loaded), encoding="utf-8")
        loaded["report_regenerated_at"] = datetime.now(tz=UTC).isoformat()
        return loaded

    existing: dict[str, object] = {}
    if json_path.is_file():
        existing = json.loads(json_path.read_text(encoding="utf-8"))

    running_phases: set[str] = {"baseline", "A", "B", "C"} if "all" in phases else set(phases)

    oof = load_v2c_eval_oof(oof_path=oof_path)
    tmp_root = Path(f"artifacts/baseline_phase_t/u1_conservative_ablation_{EVAL_KEY}")
    window_to_path = write_eval_set_oof_window(oof, output_root=tmp_root, eval_key=EVAL_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=Path(f"artifacts/settlement_supplements/u1_conservative_ablation_{EVAL_KEY}"),
        export_missing=True,
    )
    cfg = LongtermRunConfig(
        params_toml=DEFAULT_PARAMS_TOML,
        normalize_budget_jpy=3000,
        max_races_per_window=max_races_per_window,
    )
    base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)

    baseline_row: dict[str, object] | None = (
        as_dict(existing.get("baseline")) if existing.get("baseline") is not None else None
    )
    baseline_side_roi: dict[str, float | None] = {
        str(k): as_float(v) for k, v in as_dict(existing.get("baseline_side_effect_roi")).items()
    }
    phase_a: list[dict[str, object]] = (
        [as_dict(x) for x in as_list(existing.get("phase_a_results"))] if "A" not in running_phases else []
    )
    phase_b: list[dict[str, object]] = (
        [as_dict(x) for x in as_list(existing.get("phase_b_results"))] if "B" not in running_phases else []
    )
    phase_c: list[dict[str, object]] = (
        [as_dict(x) for x in as_list(existing.get("phase_c_results"))] if "C" not in running_phases else []
    )

    for variant in variant_specs:
        phase = variant["phase"]
        if phase == "baseline" and baseline_row is not None and "baseline" not in running_phases:
            continue
        if phase == "A" and phase_a and "A" not in running_phases:
            continue
        if phase == "B" and phase_b and "B" not in running_phases:
            continue
        if phase == "C" and phase_c and "C" not in running_phases:
            continue
        logger.info("u1_ablation_start", variant=variant["variant_id"], phase=variant["phase"])
        check_side = variant["phase"] == "baseline"
        result = run_conservative_ablation_variant(
            variant=variant,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=supplements,
            cfg=cfg,
            baseline_side_effect_roi=baseline_side_roi if not check_side else None,
            check_side_effects=check_side,
        )
        row = _summarize_variant_row(result, baseline=baseline_row or result.metrics)
        if variant["phase"] == "baseline":
            baseline_row = row
            for preset_key in SIDE_EFFECT_PRESET_KEYS:
                other_spec = _preset_spec_for_key(preset_key)
                other_metrics, _, _ = _run_single_preset_metrics(
                    spec=other_spec,
                    window_to_path=window_to_path,
                    base_params=base_params,
                    settlement_supplements=supplements,
                    cfg=cfg,
                )
                baseline_side_roi[preset_key] = as_float(other_metrics.get("roi"))
            artifact["baseline_side_effect_roi"] = baseline_side_roi
        elif baseline_row is not None:
            row = _summarize_variant_row(result, baseline=baseline_row)

        target = {"A": phase_a, "B": phase_b, "C": phase_c}.get(variant["phase"])
        if target is not None:
            target.append(row)
        logger.info(
            "u1_ablation_done",
            variant=variant["variant_id"],
            roi=row.get("roi"),
            purchase_rate=row.get("purchase_rate"),
        )

    assert baseline_row is not None
    all_variants = phase_a + phase_b + phase_c
    passing = [v for v in all_variants if as_dict(v.get("adoption")).get("meets_minimum")]
    best = max(all_variants, key=lambda v: as_float(v.get("roi")) or 0.0, default=None)
    next_phase = "conservative_preset_adoption_review" if passing else "conservative_preset_redesign_continue"
    narrative: list[str] = []
    if passing:
        narrative.append(f"最低条件を満たす variant が {len(passing)} 件ある。")
    else:
        narrative.append("A/B/C いずれも最低条件未達。次は compound 案または EV 閾値再設計を検討。")
    if best is not None:
        narrative.append(f"ROI 最大: {best.get('label')} ({_roi_pct(as_float(best.get('roi')))})。")

    phases_run = sorted(running_phases | set(as_list(existing.get("phases_run"))))
    artifact.update(
        {
            "status": "COMPLETE",
            "baseline": baseline_row,
            "phase_a_results": phase_a,
            "phase_b_results": phase_b,
            "phase_c_results": phase_c,
            "phases_run": phases_run,
            "recommendation": {
                "next_phase": next_phase,
                "best_variant_id": best.get("variant_id") if best else None,
                "passing_variant_ids": [v.get("variant_id") for v in passing],
                "narrative": narrative,
            },
        }
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_ablation_markdown(artifact), encoding="utf-8")
    return artifact
