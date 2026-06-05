"""Phase T T5 v2a threshold / top-k policy sweep."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd
import structlog
from sklearn.metrics import brier_score_loss

from vanguard.analysis.layer1_t6_i3_calibration import (
    _compute_ece,
    _popularity_band_series,
    _safe_roc_auc,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t5_dual_metric import EVAL_WINDOWS
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    DEFAULT_OOF_ROOT as V2A_OOF_ROOT,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
    _safe_odds_band_series,
    attach_positive_residual_flag,
)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2a_threshold_topk_policy"
CANDIDATE_ID = "t5_ft_pure_core_positive_residual_v2a"
V2A_PILOT_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_positive_residual_pilot_20260605.json")
DEFAULT_OOF = V2A_OOF_ROOT / "oof_predictions_full.csv"
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_threshold_topk_policy_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2a_threshold_topk_policy_20260605.md")

RHO_SCORE_POP_MAX = 0.75
RHO_POP_COPY_REJECT = 0.85
RELEASE_B_AVG_CANDIDATES_MAX = 2.5
RELEASE_B_RACE_COVERAGE_MIN = 0.3
RECALL_COLLAPSE_RATIO_MIN = 0.5

SCORE_COL = "pred_score"
POSITIVE_COL = TARGET_COL


@dataclass(frozen=True)
class PolicySpec:
    policy_id: str
    description: str
    top_k: int | None = None
    score_threshold: float | None = None
    allowed_popularity_bands: frozenset[str] | None = None


POLICY_SPECS: tuple[PolicySpec, ...] = (
    PolicySpec("top1_per_race", "各レース score 最大1頭", top_k=1),
    PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2),
    PolicySpec("top3_per_race", "各レース score 上位3頭 (v2a raw 基準)", top_k=3),
    PolicySpec("threshold_0.5", "score >= 0.5", score_threshold=0.5),
    PolicySpec("threshold_0.6", "score >= 0.6", score_threshold=0.6),
    PolicySpec("threshold_0.7", "score >= 0.7", score_threshold=0.7),
    PolicySpec("threshold_0.5_top2", "score >= 0.5 かつレース内 top2", score_threshold=0.5, top_k=2),
    PolicySpec("threshold_0.6_top2", "score >= 0.6 かつレース内 top2", score_threshold=0.6, top_k=2),
    PolicySpec(
        "band_gated_top2",
        "人気帯 4-6/7-9/10+ のみでレース内 top2",
        top_k=2,
        allowed_popularity_bands=frozenset({"4-6", "7-9", "10+"}),
    ),
)


class PolicyMetrics(TypedDict, total=False):
    policy_id: str
    description: str
    n_rows: int
    n_races: int
    n_selected: int
    precision: float
    recall: float
    race_recall: float
    lift_vs_base_rate: float
    base_positive_rate: float
    race_coverage: float
    avg_candidates_per_race: float
    spearman_score_popularity: float
    popularity_band_lift: list[dict[str, object]]
    odds_band_lift: list[dict[str, object]]
    release_b_budget_ok: bool


def _apply_policy_selection(work: pd.DataFrame, spec: PolicySpec) -> pd.Series:
    """policy に従い selected フラグを返す."""
    selected = pd.Series(False, index=work.index)

    for _race_id, group in work.groupby("race_id", observed=True):
        pool = group
        if spec.allowed_popularity_bands is not None:
            bands = _popularity_band_series(pool)
            mask = bands.isin(spec.allowed_popularity_bands)
            pool = pool.loc[mask]
            if pool.empty:
                continue

        pool_score = pd.to_numeric(pool[SCORE_COL], errors="coerce").fillna(0.0)
        pick_idx: pd.Index

        if spec.score_threshold is not None and spec.top_k is not None:
            passed = pool_score >= spec.score_threshold
            filtered = pool.loc[passed]
            if filtered.empty:
                continue
            pick_idx = filtered.nlargest(spec.top_k, SCORE_COL).index
        elif spec.score_threshold is not None:
            pick_idx = pool.loc[pool_score >= spec.score_threshold].index
        elif spec.top_k is not None:
            pick_idx = pool.nlargest(spec.top_k, SCORE_COL).index
        else:
            continue

        selected.loc[pick_idx] = True

    return selected


def _band_lift_for_selection(
    work: pd.DataFrame,
    *,
    selected: pd.Series,
    band_series: pd.Series,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    work = work.copy()
    work["_band"] = band_series
    work["_selected"] = selected
    positive = work[POSITIVE_COL].astype(int)
    for band, grp in work.groupby("_band", observed=True):
        base = float(positive.loc[grp.index].mean())
        sel = grp.loc[grp["_selected"]]
        sel_rate = 0.0 if sel.empty else float(positive.loc[sel.index].mean())
        rows.append(
            {
                "band": str(band),
                "n": len(grp),
                "baseline_positive_rate": base,
                "selected_positive_rate": sel_rate,
                "lift_vs_base": (sel_rate / base) if base > 0 else None,
                "lift_pp": (sel_rate - base) * 100.0,
            }
        )
    return rows


def evaluate_policy(
    frame: pd.DataFrame,
    spec: PolicySpec,
    *,
    residual_threshold: float = UNDERPRICED_R_THRESHOLD,
) -> PolicyMetrics:
    """1 policy の検出品質指標を算出する."""
    work = attach_positive_residual_flag(frame, threshold=residual_threshold)
    selected = _apply_policy_selection(work, spec)
    y_pos = work[POSITIVE_COL].astype(int)
    score = pd.to_numeric(work[SCORE_COL], errors="coerce")
    pop = pd.to_numeric(work["popularity"], errors="coerce")

    n_selected = int(selected.sum())
    tp = int((selected & (y_pos == 1)).sum())
    fn = int((~selected & (y_pos == 1)).sum())

    precision = float(tp / n_selected) if n_selected > 0 else 0.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    base_rate = float(y_pos.mean())
    lift = (precision / base_rate) if base_rate > 0 else None

    race_recalls: list[float] = []
    candidates_per_race: list[int] = []
    races_with_candidate = 0
    n_races = 0
    for _, group in work.groupby("race_id", observed=True):
        n_races += 1
        sel = selected.loc[group.index]
        n_cand = int(sel.sum())
        candidates_per_race.append(n_cand)
        if n_cand > 0:
            races_with_candidate += 1
        if not (group[POSITIVE_COL].astype(int) == 1).any():
            continue
        race_recalls.append(float((sel & (group[POSITIVE_COL].astype(int) == 1)).any()))

    race_recall = float(np.mean(race_recalls)) if race_recalls else 0.0
    race_coverage = float(races_with_candidate / n_races) if n_races > 0 else 0.0
    avg_candidates = float(np.mean(candidates_per_race)) if candidates_per_race else 0.0
    rho = float(score.corr(pop, method="spearman")) if score.notna().sum() > 10 else None

    pop_bands = _popularity_band_series(work)
    odds_bands = _safe_odds_band_series(work)
    budget_ok = avg_candidates <= RELEASE_B_AVG_CANDIDATES_MAX and race_coverage >= RELEASE_B_RACE_COVERAGE_MIN

    return {
        "policy_id": spec.policy_id,
        "description": spec.description,
        "n_rows": len(work),
        "n_races": n_races,
        "n_selected": n_selected,
        "precision": precision,
        "recall": recall,
        "race_recall": race_recall,
        "lift_vs_base_rate": lift,
        "base_positive_rate": base_rate,
        "race_coverage": race_coverage,
        "avg_candidates_per_race": avg_candidates,
        "spearman_score_popularity": rho,
        "popularity_band_lift": _band_lift_for_selection(work, selected=selected, band_series=pop_bands),
        "odds_band_lift": _band_lift_for_selection(work, selected=selected, band_series=odds_bands),
        "release_b_budget_ok": budget_ok,
    }


def _eval_slice(frame: pd.DataFrame) -> pd.DataFrame:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = pd.Series(False, index=frame.index)
    for _, start, end in EVAL_WINDOWS:
        mask |= (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return frame.loc[mask]


def _calibration_block(frame: pd.DataFrame) -> dict[str, object]:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    implied = pd.to_numeric(frame["implied_prob_norm"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    auc = _safe_roc_auc(y, p)
    auc_implied = _safe_roc_auc(y, implied)
    return {
        "auc": auc,
        "auc_implied_norm": auc_implied,
        "delta_auc_vs_implied_norm": (auc - auc_implied) if auc is not None and auc_implied is not None else None,
        "brier": float(brier_score_loss(y, p)),
        "brier_implied_norm": float(brier_score_loss(y, implied)),
        "ece": _compute_ece(y, p),
    }


def _load_v2a_baseline() -> dict[str, float]:
    if not V2A_PILOT_JSON.is_file():
        return {"top3_precision": 0.2127, "top3_race_recall": 0.6382, "recall_at_0_5": 0.8716}
    data = json.loads(V2A_PILOT_JSON.read_text(encoding="utf-8"))
    horse = as_dict(as_dict(data.get("evaluation")).get("combined_eval")).get("horse_level")
    horse = as_dict(horse)
    top3_prec = as_dict(as_dict(horse.get("topk_race_precision")).get("top3"))
    top3_rec = as_dict(as_dict(horse.get("topk_race_recall")).get("top3"))
    return {
        "top3_precision": as_float(top3_prec.get("precision"), default=0.2127),
        "top3_race_recall": as_float(top3_rec.get("race_recall"), default=0.6382),
        "recall_at_0_5": as_float(horse.get("positive_residual_recall_at_0_5"), default=0.8716),
    }


def _policy_passes(
    metrics: PolicyMetrics,
    *,
    baseline: dict[str, float],
    raw_top3: PolicyMetrics,
) -> dict[str, object]:
    precision = as_float(metrics.get("precision"))
    race_recall = as_float(metrics.get("race_recall"))
    lift = as_float(metrics.get("lift_vs_base_rate"))
    rho = as_float(metrics.get("spearman_score_popularity"))
    budget_ok = bool(metrics.get("release_b_budget_ok"))

    precision_improved = precision is not None and precision > as_float(raw_top3.get("precision"), default=0.0) + 1e-9
    recall_ok = race_recall is not None and race_recall >= baseline["top3_race_recall"] * RECALL_COLLAPSE_RATIO_MIN
    lift_ok = lift is not None and lift > 1.2
    rho_ok = rho is None or abs(rho) <= RHO_POP_COPY_REJECT

    return {
        "precision_improved_vs_raw_top3": precision_improved,
        "recall_not_collapsed": recall_ok,
        "lift_above_base": lift_ok,
        "not_popularity_copy": rho_ok,
        "release_b_budget_ok": budget_ok,
        "policy_pass": precision_improved and recall_ok and lift_ok and rho_ok and budget_ok,
    }


def _rank_policies(results: list[PolicyMetrics]) -> list[str]:
    """precision x sqrt(race_recall) / avg_candidates でランク."""

    def score(m: PolicyMetrics) -> float:
        p = as_float(m.get("precision"), default=0.0)
        r = as_float(m.get("race_recall"), default=0.0)
        avg = max(as_float(m.get("avg_candidates_per_race"), default=1.0), 0.1)
        return p * (r**0.5) / avg

    return [str(m.get("policy_id")) for m in sorted(results, key=score, reverse=True)]


def evaluate_policy_sweep(
    oof: pd.DataFrame,
    *,
    specs: tuple[PolicySpec, ...] = POLICY_SPECS,
) -> dict[str, object]:
    """eval 窓で policy sweep を実行する."""
    eval_df = _eval_slice(oof)
    calibration = _calibration_block(eval_df)
    baseline = _load_v2a_baseline()

    metrics_list: list[PolicyMetrics] = [evaluate_policy(eval_df, spec) for spec in specs]
    raw_top3 = next(m for m in metrics_list if m["policy_id"] == "top3_per_race")
    per_policy: list[dict[str, object]] = [
        {**metrics, "gates": _policy_passes(metrics, baseline=baseline, raw_top3=raw_top3)} for metrics in metrics_list
    ]

    ranking = _rank_policies(metrics_list)
    passing = [
        str(row.get("policy_id"))
        for row in per_policy
        if as_dict(row.get("gates")).get("policy_pass")
    ]
    recommended = passing[0] if passing else ranking[0]

    any_precision_improved = any(as_dict(r.get("gates")).get("precision_improved_vs_raw_top3") for r in per_policy)

    return {
        "n_eval_rows": len(eval_df),
        "v2a_baseline": baseline,
        "calibration_inherited": calibration,
        "policies": per_policy,
        "ranking": ranking,
        "recommended_policy_id": recommended,
        "passing_policy_ids": passing,
        "design_gates": {
            "any_precision_improved_vs_raw_top3": any_precision_improved,
            "at_least_one_policy_pass": len(passing) > 0,
            "recommended_in_passing": recommended in passing,
        },
    }


def evaluate_policy_design_verdict(sweep: dict[str, object]) -> dict[str, object]:
    """policy 設計 PASS / 要再設計 判定."""
    gates = as_dict(sweep.get("design_gates"))
    recommended = str(sweep.get("recommended_policy_id", ""))
    passing = as_list(sweep.get("passing_policy_ids"))

    structural_ok = True
    precision_improved = bool(gates.get("any_precision_improved_vs_raw_top3"))
    at_least_one_pass = bool(gates.get("at_least_one_policy_pass"))

    if at_least_one_pass and precision_improved:
        verdict = "policy_design_pass"
        next_actions = ["v2b_residual_ranking_ablation", "ext_a_after_policy_stable"]
    elif precision_improved:
        verdict = "policy_design_partial"
        next_actions = ["threshold_strengthen_or_band_gate", "v2b_residual_ranking_ablation"]
    else:
        verdict = "policy_design_revisit"
        next_actions = ["revisit_target_threshold", "v2b_residual_ranking"]

    return {
        "verdict": verdict,
        "structural_ok": structural_ok,
        "recommended_policy_id": recommended,
        "passing_policy_ids": passing,
        "t6_b_eligible": False,
        "next_actions": next_actions,
    }


def render_policy_markdown(artifact: dict[str, object]) -> str:
    """policy evidence Markdown."""
    sweep = as_dict(artifact.get("policy_sweep"))
    verdict = as_dict(artifact.get("policy_verdict"))
    baseline = as_dict(sweep.get("v2a_baseline"))
    cal = as_dict(sweep.get("calibration_inherited"))
    policies = as_list(sweep.get("policies"))

    lines = [
        "# Phase T T5-v2a Threshold / Top-k Policy",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- v2a pilot: [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`]"
        "(./phase_t_t5_v2a_positive_residual_pilot_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **policy design** | **{verdict.get('verdict', 'PENDING')}** |",
        f"| **推奨 policy** | `{verdict.get('recommended_policy_id', '')}` |",
        "| **T6-B 送客** | **保留** |",
        "",
        "**要点**: v2a は拾えることを示した。次は **precision と候補数のバランス**を固定する。",
        "",
        "## 1. v2a raw 基準",
        "",
        f"- top3 precision: **{as_float(baseline.get('top3_precision')):.2%}**",
        f"- top3 race recall: **{as_float(baseline.get('top3_race_recall')):.1%}**",
        f"- recall@0.5: **{as_float(baseline.get('recall_at_0_5')):.1%}**",
        "",
        "## 2. Policy sweep (eval 結合)",
        "",
        "| policy | precision | race recall | lift | coverage | avg cand/race | budget OK | pass |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in policies:
        r = as_dict(row)
        g = as_dict(r.get("gates"))
        lines.append(
            f"| {r.get('policy_id')} | {as_float(r.get('precision')):.2%} | "
            f"{as_float(r.get('race_recall')):.1%} | {as_float(r.get('lift_vs_base_rate')):.2f}x | "
            f"{as_float(r.get('race_coverage')):.1%} | {as_float(r.get('avg_candidates_per_race')):.2f} | "
            f"{'Y' if r.get('release_b_budget_ok') else 'N'} | "
            f"{'Y' if g.get('policy_pass') else 'N'} |"
        )

    lines.extend(
        [
            "",
            "## 3. Calibration (policy 非依存 · v2a 継承)",
            "",
            f"- AUC delta vs implied: **{as_float(cal.get('delta_auc_vs_implied_norm')):+.4f}**",
            f"- ECE: **{as_float(cal.get('ece')):.4f}** (M4 NG 継続)",
            "",
            "## 4. Ranking / next",
            "",
            f"- ranking: {sweep.get('ranking')}",
            f"- passing: {verdict.get('passing_policy_ids')}",
            f"- next: {verdict.get('next_actions')}",
            "",
            f"JSON 正本: `{artifact.get('json_path')}`",
        ]
    )
    return "\n".join(lines) + "\n"


def run_and_save_policy_design(
    *,
    oof_path: Path = DEFAULT_OOF,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> dict[str, object]:
    """OOF から policy sweep を実行し evidence を保存する."""
    if not oof_path.is_file():
        msg = f"OOF が無い: {oof_path}"
        raise FileNotFoundError(msg)

    oof = pd.read_csv(oof_path)
    sweep = evaluate_policy_sweep(oof)
    policy_verdict = evaluate_policy_design_verdict(sweep)

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate_id": CANDIDATE_ID,
        "oof_path": str(oof_path),
        "v2a_pilot_reference": str(V2A_PILOT_JSON),
        "residual_threshold": UNDERPRICED_R_THRESHOLD,
        "policy_specs": [
            {
                "policy_id": s.policy_id,
                "description": s.description,
                "top_k": s.top_k,
                "score_threshold": s.score_threshold,
                "allowed_popularity_bands": sorted(s.allowed_popularity_bands) if s.allowed_popularity_bands else None,
            }
            for s in POLICY_SPECS
        ],
        "release_b_budget_constraints": {
            "avg_candidates_per_race_max": RELEASE_B_AVG_CANDIDATES_MAX,
            "race_coverage_min": RELEASE_B_RACE_COVERAGE_MIN,
        },
        "policy_sweep": sweep,
        "policy_verdict": policy_verdict,
        "json_path": str(json_path),
        "forbidden": ["t6_b_promotion_from_policy_only", "sealed_2026Q2_fit_tuning"],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_policy_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_v2a_policy_complete",
        verdict=policy_verdict.get("verdict"),
        recommended=policy_verdict.get("recommended_policy_id"),
        json_path=str(json_path),
    )
    return artifact
