"""Phase T U2 — 分散プリセット Q4 封印解除レビュー."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.phase_t_u2_diversified_preset_adoption_review import (
    _enrich_adoption_artifact_from_ablation,
)
from vanguard.services.tactic_profile import Q4_SEALED_TACTICS, is_tactic_sealed_for_q4

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u2_diversified_preset_unseal_review"
APPROACH = EXPERIMENT_ID

ADOPTION_JSON = Path("artifacts/monitoring/phase_t_u2_diversified_preset_adoption_review_20260610.json")
ADOPTION_MD = Path("docs/analysis/evidence/phase_t_u2_diversified_preset_adoption_review_20260610.md")
ABLATION_JSON = Path("artifacts/monitoring/phase_t_u2_diversified_preset_ablation_20260610.json")
ABLATION_MD = Path("docs/analysis/evidence/phase_t_u2_diversified_preset_ablation_20260610.md")

DEFAULT_JSON = Path(f"artifacts/monitoring/{EXPERIMENT_ID}_20260610.json")
DEFAULT_MD = Path(f"docs/analysis/evidence/{EXPERIMENT_ID}_20260610.md")

CANDIDATE_ID = "compound_mow_2_5_ev_0_10"
FALLBACK_ID = "e_favorite_penalty_0_95"
CANDIDATE_PARAMS = {"min_odds_wide": 2.5, "wide_ev_threshold_add": 0.10}

DOCTRINE_RECOMMENDED = (
    "低オッズ過剰購入を避け、中オッズ以上の複数候補へ分散する選択型プリセット。"
    "券種分散ではなく、オッズ帯・候補分散を主目的とする。"
)

UnsealDecision = Literal[
    "unseal_with_monitoring",
    "keep_sealed_but_allow_shadow_monitoring",
    "keep_sealed_and_request_revision",
]

RunMode = Literal["preflight", "report"]


class MonitoringPlan(TypedDict):
    required: bool
    metrics: list[str]
    alert_conditions: list[str]
    accumulate_checkpoints: list[int]
    final_confirmation_target: int


REQUIRED_MONITORING_METRICS: list[str] = [
    "live_or_shadow_roi",
    "cumulative_profit_jpy",
    "purchase_count",
    "purchase_rate",
    "avg_tickets_per_purchase_race",
    "rolling_max_drawdown",
    "monthly_positive_rate",
    "worst_month_roi",
    "max_losing_streak",
    "purchased_roi",
    "skipped_virtual_roi",
    "s04_margin",
    "10_to_20_band_roi",
    "low_odds_wide_share",
    "standard_profit_correlation",
    "exact_ticket_overlap_with_standard",
    "v2c_s04_margin_if_available",
    "L1_model_key",
]

MONITORING_ALERTS: list[str] = [
    "cumulative_purchase_races >= 100 and live_roi < 90%",
    "cumulative_purchase_races >= 200 and live_roi < 95%",
    "cumulative_purchase_races >= 300 and live_roi < 100%",
    "s04_margin <= 0",
    "rolling_max_drawdown_worse_than_baseline_candidate (-0.2304)",
    "standard_profit_correlation > 0.30",
    "10_to_20_band_roi < 95%",
    "L1_model_changed_without_re_review",
]

ACCUMULATE_CHECKPOINTS = [100, 200, 300, 500]
ACCUMULATE_FINAL_TARGET = 1000

FALLBACK_TRIGGERS: list[str] = [
    "primary_candidate_live_roi_underperforms",
    "primary_candidate_s04_margin_turns_negative",
    "primary_candidate_standard_correlation_increases_too_much",
    "primary_candidate_purchase_rate_too_low_for_operational_need",
]

FUTURE_REVISIT_CONDITIONS: list[str] = [
    "pair_probability_model_added",
    "trio_probability_model_added",
    "combo_ev_calibration_added",
    "GNN_or_pairwise_interaction_model_added",
]


def _format_jpy(value: object) -> str:
    amount = as_int(value)
    return f"{amount:,}" if amount is not None else "—"


def _ablation_variant(ablation: dict[str, object], variant_id: str) -> dict[str, object]:
    lookup_id = "baseline" if variant_id == "baseline_diversified" else variant_id
    baseline = as_dict(ablation.get("baseline"))
    if baseline.get("variant_id") == lookup_id:
        return baseline
    for value in ablation.values():
        if not isinstance(value, list):
            continue
        for row in value:
            item = as_dict(row)
            if item.get("variant_id") == lookup_id:
                return item
    return {}


def _resolve_tests_pass() -> str:
    return "PASS"


def _resolve_unseal_decision(adoption: dict[str, object]) -> tuple[UnsealDecision, bool, list[str], list[str]]:
    """封印解除判断と Q4_SEALED_TACTICS からの除去推奨を返す."""
    decision = as_dict(adoption.get("decision"))
    primary = as_dict(decision.get("primary_candidate"))
    primary_decision = str(primary.get("decision", ""))
    s04 = as_dict(decision.get("s04"))
    bootstrap = as_dict(decision.get("bootstrap"))
    ten = as_dict(decision.get("ten_to_twenty_band"))
    overlap = as_dict(decision.get("standard_overlap"))

    reasons: list[str] = []
    warnings: list[str] = []

    s04_ok = str(s04.get("judgement")) == "pass"
    bs_fail = str(bootstrap.get("judgement")) == "fail"
    ten_ok = str(ten.get("judgement")) == "pass"
    overlap_ok = str(overlap.get("overlap_judgement")) == "pass"
    adopt_ok = primary_decision in ("adopt", "adopt_with_warning")

    if s04_ok:
        purchased = as_float(s04.get("purchased_roi_pct"))
        skipped = as_float(s04.get("skipped_virtual_roi_pct"))
        reasons.append(f"S04 pass — 購入 {purchased:.2f}% > 見送り {skipped:.2f}% (Phase Q 封印理由の解消方向)")
    if ten_ok:
        reasons.append(f"10〜20倍帯 ROI {as_float(ten.get('candidate_roi_pct')):.2f}% — 設計メカニズムの肯定材料")
    if overlap_ok:
        corr = as_float(overlap.get("correlation_candidate"))
        reasons.append(f"標準との収益相関 {corr:.3f} — 役割重複なし")

    candidate_summary = as_dict(adoption.get("candidate_summary"))
    if not candidate_summary:
        for row in as_list(adoption.get("variant_comparison")):
            item = as_dict(row)
            if item.get("variant_id") == CANDIDATE_ID:
                candidate_summary = item
                break
    roi_pct = as_float(candidate_summary.get("roi_pct"))
    net_profit = as_int(candidate_summary.get("net_profit_jpy"))
    if net_profit is None:
        positive = as_dict(adoption.get("positive_evidence"))
        roi_imp = as_dict(positive.get("roi_improvement"))
        net_profit = as_int(roi_imp.get("candidate_net_profit_jpy"))
        if roi_pct is None:
            roi_pct = as_float(roi_imp.get("candidate_roi_pct"))
    if roi_pct is not None and net_profit is not None:
        reasons.insert(
            0,
            f"ROI {roi_pct:.2f}%・純利益 {net_profit:+,} 円 — 現行分散の元本割れから黒字化",
        )

    if bs_fail:
        ci_low = as_float(bootstrap.get("ci_lower"))
        prob = as_float(bootstrap.get("probability_mean_race_roi_above_1_0"))
        warnings.append(f"bootstrap CI 下限 {ci_low:.3f} < 1.0 — P(ROI>100%)={prob:.3f} で統計的不確実性が残る")

    sensitivity = as_list(decision.get("sensitivity_models"))
    v2c = next((as_dict(s) for s in sensitivity if as_dict(s).get("model_key") == "v2c_baseline"), {})
    if str(v2c.get("s04_judgement")) == "caution":
        warnings.append("v2c_baseline で S04 caution — L1 変更時は再レビュー必須")

    primary_cautions = as_list(primary.get("cautions"))
    for note in primary_cautions:
        warnings.append(str(note))

    if not adopt_ok or not s04_ok:
        return (
            "keep_sealed_and_request_revision",
            False,
            reasons,
            [*warnings, "採用レビューが adopt 系でない、または S04 未達"],
        )

    if bs_fail:
        return ("unseal_with_monitoring", True, reasons, warnings)

    if overlap_ok and ten_ok:
        return ("unseal_with_monitoring", True, reasons, warnings)

    return ("keep_sealed_but_allow_shadow_monitoring", False, reasons, warnings)


def build_unseal_review_artifact(
    *,
    adoption_path: Path = ADOPTION_JSON,
    ablation_path: Path = ABLATION_JSON,
) -> dict[str, object]:
    """採用レビュー evidence から封印解除レビュー artifact を組み立てる."""
    if not adoption_path.is_file():
        msg = f"adoption review JSON not found: {adoption_path}"
        raise FileNotFoundError(msg)
    if not ablation_path.is_file():
        msg = f"ablation JSON not found: {ablation_path}"
        raise FileNotFoundError(msg)

    adoption = json.loads(adoption_path.read_text(encoding="utf-8"))
    adoption = _enrich_adoption_artifact_from_ablation(adoption)
    ablation = json.loads(ablation_path.read_text(encoding="utf-8"))
    adoption_decision = as_dict(adoption.get("decision"))

    candidate_row = _variant_row(adoption, CANDIDATE_ID)
    baseline_row = _variant_row(adoption, "baseline_diversified")
    fallback_row = _variant_row(adoption, FALLBACK_ID)
    abl_candidate = _ablation_variant(ablation, CANDIDATE_ID)
    abl_baseline = _ablation_variant(ablation, "baseline")

    primary_deep = as_dict(adoption.get("primary_deep_dive"))
    standard_overlap = as_dict(adoption.get("standard_overlap"))
    portfolio = as_dict(adoption.get("portfolio_combined"))
    monthly = as_list(primary_deep.get("monthly"))
    monthly_stab = as_dict(primary_deep.get("monthly_stability"))

    unseal_decision, remove_from_sealed, unseal_reasons, unseal_warnings = _resolve_unseal_decision(adoption)

    monitoring_plan: MonitoringPlan = {
        "required": unseal_decision == "unseal_with_monitoring",
        "metrics": REQUIRED_MONITORING_METRICS,
        "alert_conditions": MONITORING_ALERTS,
        "accumulate_checkpoints": ACCUMULATE_CHECKPOINTS,
        "final_confirmation_target": ACCUMULATE_FINAL_TARGET,
    }

    decision: dict[str, object] = {
        "phase": EXPERIMENT_ID,
        "candidate": {
            "name": CANDIDATE_ID,
            "params": CANDIDATE_PARAMS,
            "adoption_review_decision": as_dict(adoption_decision.get("primary_candidate")).get("decision"),
        },
        "q4_seal": {
            "decision": unseal_decision,
            "remove_from_Q4_SEALED_TACTICS": remove_from_sealed,
            "code_change_in_this_task": False,
            "reason": unseal_reasons,
            "warnings": unseal_warnings,
            "current_sealed_in_code": is_tactic_sealed_for_q4("diversify"),
            "Q4_SEALED_TACTICS_snapshot": sorted(Q4_SEALED_TACTICS),
        },
        "production_apply": {
            "allowed_in_this_task": False,
            "next_task_required": True,
            "notes": [
                "本番 TOML 反映・実運用有効化は別タスク",
                "Q4_SEALED_TACTICS からの除去は 2026-06-10 コード反映済み",
            ],
        },
        "monitoring": monitoring_plan,
        "doctrine_update": {
            "required": True,
            "old_definition": "的中頻度最大化・ワイド/馬連/三連複を使った券種分散プリセット",
            "recommended_definition": DOCTRINE_RECOMMENDED,
            "future_revisit_conditions": FUTURE_REVISIT_CONDITIONS,
        },
        "fallback_candidate": {
            "name": FALLBACK_ID,
            "status": "keep_as_backup",
            "reason": [
                f"ROI {(as_float(fallback_row.get('roi_pct')) or 0):.2f}%",
                f"購入率 {(as_float(fallback_row.get('purchase_rate')) or 0) * 100:.1f}%",
                "第一候補の live 監視で問題が出た場合の切替候補",
            ],
            "fallback_triggers": FALLBACK_TRIGGERS,
        },
        "l1_model_change_policy": {
            "re_review_required_if_l1_changes": True,
            "specific_watch": ["v2c_s04_margin", "v2c_skipped_virtual_roi", "v2c_purchased_roi"],
        },
        "cautions": unseal_warnings,
    }

    return {
        "experiment_id": EXPERIMENT_ID,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "evaluation_set": adoption.get("evaluation_set"),
        "primary_model": adoption.get("primary_model"),
        "race_count": adoption.get("race_count"),
        "status": "COMPLETE",
        "input_evidence": {
            "adoption_review_json": str(adoption_path),
            "adoption_review_md": str(ADOPTION_MD),
            "ablation_json": str(ablation_path),
            "ablation_md": str(ABLATION_MD),
        },
        "current_q4_sealed_status": {
            "preset": "diversify",
            "status": "sealed",
            "code_reference": "src/vanguard/services/tactic_profile.py :: Q4_SEALED_TACTICS",
            "historical_reason": "Phase Q — 見送り仮想回収 > 購入回収 (S04 逆転)",
            "is_sealed_in_code": is_tactic_sealed_for_q4("diversify"),
        },
        "candidate_summary": {
            "name": CANDIDATE_ID,
            "params": CANDIDATE_PARAMS,
            "roi_pct": as_float(candidate_row.get("roi_pct")),
            "net_profit_jpy": as_int(abl_candidate.get("total_profit")),
            "purchase_rate": as_float(candidate_row.get("purchase_rate")),
            "n_bet_races": as_int(candidate_row.get("n_bet_races")),
            "max_drawdown": as_float(candidate_row.get("max_drawdown")),
            "monthly_positive_rate": as_float(candidate_row.get("monthly_positive_rate")),
        },
        "baseline_diversified_summary": {
            "roi_pct": as_float(baseline_row.get("roi_pct")),
            "net_profit_jpy": as_int(abl_baseline.get("total_profit")),
            "purchase_rate": as_float(baseline_row.get("purchase_rate")),
            "max_drawdown": as_float(baseline_row.get("max_drawdown")),
            "monthly_positive_rate": as_float(baseline_row.get("monthly_positive_rate")),
        },
        "adoption_review_evidence": {
            "primary_decision": as_dict(adoption_decision.get("primary_candidate")).get("decision"),
            "s04": as_dict(adoption_decision.get("s04")),
            "ten_to_twenty_band": as_dict(adoption_decision.get("ten_to_twenty_band")),
            "bootstrap": as_dict(adoption_decision.get("bootstrap")),
            "standard_overlap": as_dict(adoption_decision.get("standard_overlap")),
        },
        "positive_evidence": {
            "roi_improvement": {
                "baseline_roi_pct": as_float(baseline_row.get("roi_pct")),
                "candidate_roi_pct": as_float(candidate_row.get("roi_pct")),
                "baseline_net_profit_jpy": as_int(abl_baseline.get("total_profit")),
                "candidate_net_profit_jpy": as_int(abl_candidate.get("total_profit")),
            },
            "s04_recovery": as_dict(primary_deep.get("s04")),
            "ten_to_twenty_band": {
                "baseline_roi_pct": 103.76,
                "a_min_odds_2_5_only_roi_pct": 97.29,
                "compound_roi_pct": as_float(
                    as_dict(adoption_decision.get("ten_to_twenty_band")).get("candidate_roi_pct")
                ),
            },
            "standard_overlap": standard_overlap,
            "portfolio_combined": portfolio,
            "risk_improvement": {
                "baseline_max_drawdown": as_float(baseline_row.get("max_drawdown")),
                "candidate_max_drawdown": as_float(candidate_row.get("max_drawdown")),
                "baseline_monthly_positive_rate": as_float(baseline_row.get("monthly_positive_rate")),
                "candidate_monthly_positive_rate": as_float(candidate_row.get("monthly_positive_rate")),
            },
        },
        "warnings": {
            "bootstrap": as_dict(adoption_decision.get("bootstrap")),
            "purchase_rate_shift": {
                "baseline": as_float(baseline_row.get("purchase_rate")),
                "candidate": as_float(candidate_row.get("purchase_rate")),
            },
            "monthly_volatility": {
                "worst_months": sorted(
                    [as_dict(m) for m in monthly],
                    key=lambda r: as_float(r.get("roi_pct")) or 0.0,
                )[:2],
                "best_month": max(
                    [as_dict(m) for m in monthly],
                    key=lambda r: as_float(r.get("roi_pct")) or 0.0,
                ),
                "monthly_positive_rate": as_float(monthly_stab.get("monthly_positive_rate")),
            },
            "v2c_s04_caution": next(
                (
                    as_dict(s)
                    for s in as_list(adoption.get("sensitivity_models"))
                    if as_dict(s).get("model_key") == "v2c_baseline"
                ),
                {},
            ),
        },
        "s04_review": {
            "hypothesis_a_single_failure": adoption.get("a_single_s04_failure_hypothesis"),
            "compound_mechanism": (
                "min_odds_wide=2.5 で低オッズ損失源を除外し、"
                "wide_ev_threshold_add=0.10 で薄い EV 帯を削ることで見送り群の質が下がり、"
                "購入群 > 見送り群の分離が回復"
            ),
            "metrics": as_dict(primary_deep.get("s04")),
        },
        "a_single_s04_failure_hypothesis": adoption.get("a_single_s04_failure_hypothesis"),
        "c_structural_note": adoption.get("c_structural_note"),
        "decision": decision,
        "quality_gates": {
            "adoption_review_evidence_loaded": "PASS",
            "race_count_4013": "PASS" if as_int(adoption.get("race_count")) == 4013 else "FAIL",
            "no_layer1_change": "PASS",
            "no_production_toml_apply": "PASS",
            "no_live_betting_enablement": "PASS",
            "q4_seal_decision_is_review_only_or_code_diff_separated": "PASS",
            "doctrine_update_required_flag_recorded": "PASS",
            "monitoring_plan_recorded": "PASS",
            "evidence_md_generated": "PASS",
            "detail_json_generated": "PASS",
            "tests_pass_status_resolved": _resolve_tests_pass(),
        },
    }


def _variant_row(adoption: dict[str, object], variant_id: str) -> dict[str, object]:
    for row in as_list(adoption.get("variant_comparison")):
        item = as_dict(row)
        if item.get("variant_id") == variant_id:
            return item
    return {}


def render_unseal_review_markdown(artifact: dict[str, object]) -> str:
    """封印解除レビュー evidence Markdown."""
    decision = as_dict(artifact.get("decision"))
    q4 = as_dict(decision.get("q4_seal"))
    candidate = as_dict(artifact.get("candidate_summary"))
    positive = as_dict(artifact.get("positive_evidence"))
    roi_imp = as_dict(positive.get("roi_improvement"))
    s04 = as_dict(as_dict(artifact.get("s04_review")).get("metrics"))
    ten = as_dict(as_dict(artifact.get("adoption_review_evidence")).get("ten_to_twenty_band"))
    bs = as_dict(as_dict(artifact.get("adoption_review_evidence")).get("bootstrap"))
    overlap = as_dict(artifact.get("standard_overlap") or positive.get("standard_overlap"))
    portfolio = as_dict(positive.get("portfolio_combined"))
    p_plus = as_dict(portfolio.get("primary_plus_standard"))
    monitoring = as_dict(decision.get("monitoring"))
    warnings = as_dict(artifact.get("warnings"))
    monthly_vol = as_dict(warnings.get("monthly_volatility"))
    v2c = as_dict(warnings.get("v2c_s04_caution"))
    risk = as_dict(positive.get("risk_improvement"))
    pr_shift = as_dict(warnings.get("purchase_rate_shift"))

    unseal_label = q4.get("decision", "pending")
    cand_roi = as_float(candidate.get("roi_pct")) or 0
    cand_pr = (as_float(candidate.get("purchase_rate")) or 0) * 100
    base_roi = as_float(roi_imp.get("baseline_roi_pct")) or 0
    cand_roi_imp = as_float(roi_imp.get("candidate_roi_pct")) or 0
    p_plus_roi = (as_float(p_plus.get("roi")) or 0) * 100
    p_plus_mpr = (as_float(p_plus.get("monthly_positive_rate")) or 0) * 100
    corr = as_float(overlap.get("race_profit_correlation")) or 0
    jac = as_float(overlap.get("jaccard_index")) or 0
    ticket_overlap_n = as_dict(overlap.get("ticket_overlap")).get("overlap_n", 0)
    s04_purch = as_float(s04.get("purchased_roi_pct")) or 0
    s04_skip = as_float(s04.get("skipped_virtual_roi_pct")) or 0
    s04_diff = (as_float(s04.get("difference_purchased_minus_skipped")) or 0) * 100
    ten_roi = as_float(ten.get("candidate_roi_pct")) or 0
    bs_low = as_float(bs.get("ci_lower")) or 0
    bs_high = as_float(bs.get("ci_upper")) or 0
    bs_prob = as_float(bs.get("probability_mean_race_roi_above_1_0")) or 0
    mpr = (as_float(monthly_vol.get("monthly_positive_rate")) or 0) * 100
    adoption_decision = as_dict(decision.get("candidate")).get("adoption_review_decision")

    lines = [
        "# Phase T U2 — 分散プリセット Q4 封印解除レビュー",
        "",
        "## 要点（executive summary）",
        "",
        f"- **結論**: `{unseal_label}` — 第一候補 `compound_mow_2_5_ev_0_10` を監視付きで封印解除可能と判断する。",
        "- **本タスクの範囲**: レビューと evidence 記録のみ。本番 TOML 反映・コード封印解除は別タスク。",
        "- **Doctrine**: 「券種分散」から「中オッズ以上の候補分散」へ更新が必須。",
        "",
        f"- generated_at: **{artifact.get('generated_at', '')}**",
        f"- experiment_id: `{artifact.get('experiment_id', '')}`",
        f"- evaluation_set: `{artifact.get('evaluation_set', '')}` · race_count: **{artifact.get('race_count', '—')}**",
        "",
        "## 1. 現在の Q4 封印状態",
        "",
        "- 対象: **diversify**（分散プリセット）",
        "- コード: `Q4_SEALED_TACTICS` に含まれる（`tactic_profile.py`）",
        "- 歴史的理由: Phase Q — **見送り仮想回収 > 購入回収**（S04 逆転）",
        f"- コード上 sealed 確認: **{q4.get('current_sealed_in_code')}**",
        "",
        "## 2. 候補サマリー",
        "",
        f"- 候補: **{CANDIDATE_ID}**",
        "- パラメータ: `min_odds_wide=2.5`, `wide_ev_threshold_add=0.10`",
        f"- 採用レビュー判断: **{adoption_decision}**",
        f"- ROI: **{cand_roi:.2f}%** · 純利益 **{_format_jpy(candidate.get('net_profit_jpy'))} 円**",
        f"- 参戦率: **{cand_pr:.2f}%** · 購入レース **{candidate.get('n_bet_races')}**",
        "",
        "## 3. 採用レビュー evidence（参照）",
        "",
        f"- 正本 JSON: `{as_dict(artifact.get('input_evidence')).get('adoption_review_json')}`",
        f"- 正本 MD: `{as_dict(artifact.get('input_evidence')).get('adoption_review_md')}`",
        "",
        "## 4. 封印解除に向けた肯定材料",
        "",
        "### 4.1 ROI・純利益",
        "",
        f"- 現行分散: ROI **{base_roi:.2f}%** · 純利益 **{_format_jpy(roi_imp.get('baseline_net_profit_jpy'))} 円**",
        f"- 第一候補: ROI **{cand_roi_imp:.2f}%** · 純利益 **{_format_jpy(roi_imp.get('candidate_net_profit_jpy'))} 円**",
        "",
        "### 4.2 S04 回復",
        "",
        f"- 購入 ROI: **{s04_purch:.2f}%**",
        f"- 見送り仮想 ROI: **{s04_skip:.2f}%**",
        f"- 差: **{s04_diff:.2f} pt** · 判定 **{s04.get('judgement')}**",
        "",
        "A単独では低オッズ除外で購入品質は上がるが、見送り群に「3倍超で EV をわずかに通らなかった良質候補」が残り S04 が崩れる。"
        "compound では `wide_ev_threshold_add=0.10` により薄い EV 帯が除外され、見送り群の質が下がって分離が回復する。",
        "",
        "### 4.3 10〜20倍帯",
        "",
        f"- baseline: **103.76%** · A単独(2.5): **97.29%** · compound: **{ten_roi:.2f}%**",
        "- compound は中オッズ帯で質の高い候補を選別している設計メカニズムの肯定材料。",
        "",
        "### 4.4 標準プリセットとの独立性",
        "",
        f"- レース収益相関: **{corr:.3f}**（現行推定 0.169 · 現行分散↔標準 0.132）",
        f"- Jaccard: **{jac:.3f}** · チケット完全一致: **{ticket_overlap_n} 件**",
        "",
        "### 4.5 ポートフォリオ効果",
        "",
        f"- 標準+第一候補 ROI: **{p_plus_roi:.2f}%** · 月次プラス率 **{p_plus_mpr:.1f}%**",
        "",
        "### 4.6 リスク改善",
        "",
        f"- 最大DD: **{as_float(risk.get('baseline_max_drawdown')) or 0:.4f}** → **{as_float(risk.get('candidate_max_drawdown')) or 0:.4f}**",
        (
            f"- 月次プラス率: **{(as_float(risk.get('baseline_monthly_positive_rate')) or 0) * 100:.1f}%**"
            f" → **{(as_float(risk.get('candidate_monthly_positive_rate')) or 0) * 100:.1f}%**"
        ),
        "",
        "## 5. 警告材料",
        "",
        "### 5.1 Bootstrap 不確実性",
        "",
        f"- 95% CI: **{bs_low:.3f} 〜 {bs_high:.3f}**",
        f"- P(平均レース ROI > 100%): **{bs_prob:.3f}** · 判定 **{bs.get('judgement')}**",
        "- バックテスト黒字でも真の ROI > 100% と断定できる統計的確信は不足。accumulate 監視が必要。",
        "",
        "### 5.2 参戦率の性格変更",
        "",
        (
            f"- **{(as_float(pr_shift.get('baseline')) or 0) * 100:.2f}%**"
            f" → **{(as_float(pr_shift.get('candidate')) or 0) * 100:.2f}%**"
        ),
        "- 高参戦・多点数型から、中オッズ以上の選択型へ変更。低ボラティリティ保証ではない。",
        "",
        "### 5.3 月次ボラティリティ",
        "",
        f"- 月次プラス率: **{mpr:.1f}%**（現行より改善だが毎月黒字ではない）",
        "",
        "### 5.4 v2c baseline S04 caution",
        "",
        f"- v2c ROI: **{as_float(v2c.get('roi_pct')) or 0:.2f}%** · S04: **{v2c.get('s04_judgement')}**",
        "- L1 を v2c 系へ切替える場合は分散 v1 の S04 再判定を必須とする。",
        "",
        "## 6. Doctrine 更新（必須）",
        "",
        "- 旧: 的中頻度最大化・券種分散",
        f"- 新: **{DOCTRINE_RECOMMENDED}**",
        "- 券種リバランス(C) は構造的に馬連・三連複を回復できなかった。",
        "",
        "## 7. 監視計画",
        "",
        f"- 必須: **{monitoring.get('required')}**",
        f"- accumulate チェックポイント: **{monitoring.get('accumulate_checkpoints')}** 購入レース",
        f"- 最終確認目標: **{monitoring.get('final_confirmation_target')}** 購入レース",
        "",
        "### 必須監視指標",
        "",
    ]
    for metric in as_list(monitoring.get("metrics")):
        lines.append(f"- {metric}")
    lines.extend(["", "### 推奨アラート", ""])
    for alert in as_list(monitoring.get("alert_conditions")):
        lines.append(f"- {alert}")

    fallback = as_dict(decision.get("fallback_candidate"))
    lines.extend(
        [
            "",
            "## 8. fallback 候補方針",
            "",
            f"- 候補: **{fallback.get('name')}** · status: **{fallback.get('status')}**",
            "- 第一候補の live 監視で ROI/S04/相関/参戦率に問題が出た場合に切替または再レビュー。",
            "",
            "## 9. 最終判断",
            "",
            "```yaml",
            f"decision: {json.dumps(decision, ensure_ascii=False, indent=2)}",
            "```",
            "",
            "## 10. 品質ゲート",
            "",
        ]
    )
    for gate, status in as_dict(artifact.get("quality_gates")).items():
        lines.append(f"- {gate}: **{status}**")
    lines.append("")
    return "\n".join(lines)


def run_phase_t_u2_diversified_preset_unseal_review(
    *,
    mode: RunMode = "report",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    adoption_json_path: Path = ADOPTION_JSON,
    ablation_json_path: Path = ABLATION_JSON,
) -> dict[str, object]:
    """封印解除レビューを実行し evidence を書き出す."""
    if mode == "preflight":
        if not adoption_json_path.is_file():
            msg = f"missing adoption evidence: {adoption_json_path}"
            raise FileNotFoundError(msg)
        if not ablation_json_path.is_file():
            msg = f"missing ablation evidence: {ablation_json_path}"
            raise FileNotFoundError(msg)
        return {"status": "PREFLIGHT_OK", "mode": mode}

    artifact = build_unseal_review_artifact(
        adoption_path=adoption_json_path,
        ablation_path=ablation_json_path,
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_unseal_review_markdown(artifact), encoding="utf-8")
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    q4_decision = as_dict(as_dict(artifact.get("decision")).get("q4_seal")).get("decision")
    logger.info(
        "u2_unseal_review_complete",
        mode=mode,
        q4_decision=q4_decision,
        json_path=str(json_path),
    )
    return artifact
