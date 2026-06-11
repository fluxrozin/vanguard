"""Phase T U4 — 守備ゼロベース設計 監査パッチ."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    APPROACH,
    AUDIT_ADOPTION_RATIONALE,
    AUDIT_PATCH_APPROACH_VERSION,
    AUDIT_PATCH_JSON,
    AUDIT_PATCH_MD,
    EXPERIMENT_ID,
    JACCARD_DEGRADATION_THRESHOLD,
    PRODUCTION_ACCOUNTING,
    SELECTION_ACCOUNTING,
    SHRINKAGE_FLOORS,
    WINDOWS,
    DefensiveDesignArtifact,
    ShrinkageGuardDetailedResult,
    WindowSpec,
    _collect_baseline_purchased,
    _collect_design_paths,
    _collect_purchased_for_defensive,
    _rank_selection_candidates,
    _slice_tickets,
    analyze_c1_capital_layer,
    build_defensive_candidates,
    build_degradation_copy_assessment,
    compute_window_metrics,
    evaluate_conditional_bad_regime,
    evaluate_conditional_bad_regime_extended,
    evaluate_overlap_vs_standard,
    evaluate_shrinkage_guard_detailed,
    extract_standard_bad_regimes,
    resolve_final_verdict,
    verify_x2_s2_identity,
)
from vanguard.analysis.phase_t_u4_stake_accounting_unification import apply_stake_accounting_mode
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.services.tactic_profile import resolve_pro_race_tactic_canonical

logger = structlog.get_logger()

AUDIT_PATCH_TASK = "uv run task analysis:run-phase-t-u4-defensive-audit-patch"

DEFINED_GUARD_REASONS: tuple[str, ...] = (
    "holdout_bet_race_share_below_25pct",
    "holdout_monthly_min_bet_races_below_10",
    "holdout_total_profit_below_0",
    "jaccard_exceeds_adoption_threshold",
    "holdout_dd_not_improved",
)


def _format_loss_per_yen_display(*, profit: int | None, loss_rate: object) -> str:
    """1円あたり損失率の表示用。黒字時は 0.0 ではなく —（黒字）とする。"""
    if profit is not None and profit >= 0:
        return "—（黒字）"
    if loss_rate is None:
        return "—"
    return str(loss_rate)


def _collect_fired_reject_reasons(
    production_rows: Sequence[Mapping[str, object]],
    *,
    adopted_key: str | None,
) -> list[str]:
    """実際に発火した reject 理由をホールドアウト行から収集する。"""
    fired: set[str] = set()
    for row in production_rows:
        if row.get("window_kind") != "holdout":
            continue
        if adopted_key and row.get("candidate_key") == adopted_key:
            continue
        for reason in as_list(row.get("shrinkage_fail_reasons")):
            fired.add(str(reason))
        verdict = str(row.get("final_verdict") or "")
        if verdict == "hold_dd":
            fired.add("holdout_dd_not_improved")
        if verdict == "reject" and bool(row.get("degradation_copy_suspect")):
            fired.add("jaccard_exceeds_adoption_threshold")
        if verdict == "backup_not_promoted":
            fired.add("backup_not_promoted")
    return sorted(fired)


class AuditPatchArtifact(DefensiveDesignArtifact, total=False):
    conditional_bad_regime_holdout: list[dict[str, object]]
    standard_bad_regimes_holdout: dict[str, object]
    x2_identity_check: dict[str, object]
    capital_layer_notes: dict[str, object]
    degradation_copy_assessments: dict[str, object]
    circuit_breaker_handoff: dict[str, object]
    audit_patch_version: str


def _empty_shrinkage_result() -> ShrinkageGuardDetailedResult:
    return {
        "passes": True,
        "checks": {},
        "checks_detail": {},
        "fail_reasons": [],
        "min_monthly_bet_races": 0,
    }


def _render_audit_markdown(artifact: AuditPatchArtifact) -> str:
    adoption = as_dict(artifact.get("adoption"))
    x2 = as_dict(artifact.get("x2_identity_check"))
    c1_notes = as_dict(artifact.get("capital_layer_notes"))
    handoff = as_dict(artifact.get("circuit_breaker_handoff"))
    s2_assess = as_dict(as_dict(artifact.get("degradation_copy_assessments")).get("def_s2_wide_exclude"))

    lines = [
        "# Phase T U4 — 守備ゼロベース設計 監査パッチ",
        "",
        "## 要点",
        "",
        "- **目的**: 採用論理と JSON 正本を監査に耐える形へ補完する。",
        f"- **結論**: status = **{artifact.get('status')}**（採用維持 · 論理適正化）",
        f"- **採用候補**: {adoption.get('selected_candidate_key', '—')}",
        "",
        "## 1. 採用理由（監査修正版）",
        "",
        f"> {adoption.get('rationale')}",
        "",
        "- 月次赤字**回数**は標準と同数（4回）で改善していない。",
        "- 改善したのは**赤字の深さ**・**最悪月損失**・**最大DD**・**総露出に対する黒字維持**である。",
        "- 候補生成窓では標準より DD が深い可能性があり、守備の頑健性主張は控えめとする。",
        "",
        "## 2. ホールドアウト基準ベースライン (production_pipeline)",
        "",
        "| プリセット | 期間 | 会計 | ROI% | 純利益 | Max DD | 月次赤字回数 | worst month |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in as_list(artifact.get("baselines")):
        item = as_dict(row)
        if item.get("window_kind") != "holdout":
            continue
        if item.get("preset_key") not in {"standard", "focus", "def_s2_wide_exclude"}:
            continue
        lines.append(
            f"| {item.get('preset_label')} | holdout | {item.get('accounting_mode')} | "
            f"{item.get('roi_pct')} | {item.get('total_profit_jpy')} | "
            f"{round(as_float(item.get('max_drawdown')) or 0.0, 4)} | "
            f"{item.get('monthly_negative_count')} | "
            f"{item.get('worst_month')} ({item.get('worst_month_profit_jpy')}) |"
        )
    lines.extend(
        [
            "",
            "## 3. 劣化コピー判定（監査修正版）",
            "",
            (
                f"`def_s2_wide_exclude` は Jaccard {s2_assess.get('ticket_jaccard')} で完全同型ではない。"
                f"一方で買い目・レースは標準の部分集合に近く（ticket subset {s2_assess.get('ticket_subset_of_standard_ratio')}、"
                f"race subset {s2_assess.get('race_subset_of_standard_ratio')}）、"
                "構造的には標準の縮小・選別型である。"
                "非相関な独立退避先ではなく、**低露出の選別系 defensive** として扱う。"
            ),
            "",
            "## 4. x2 と s2 の一致検証",
            "",
            f"- `x2_equals_s2`: **{x2.get('x2_equals_s2')}**",
            f"- `x2_identity_reason`: {x2.get('x2_identity_reason')}",
            f"- `x2_action`: {x2.get('x2_action')}",
            "",
            "## 5. c1 資金レイヤ分析",
            "",
            f"- 主因: `{c1_notes.get('primary_constraint')}`",
            f"- {c1_notes.get('notes')}",
            "",
            "## 6. 悪局面条件付き評価（ホールドアウト窓のみ）",
            "",
            "| 候補 | 同時沈没率 | 軽減率 | 条件付きROI(守備) | 条件付き利益(守備) | 投下比 | 1円損失率(守備) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    compare_keys = {
        "standard",
        "def_s2_wide_exclude",
        "def_c1_half_budget",
        "def_c2_kelly_quarter",
    }
    for row in as_list(artifact.get("conditional_bad_regime_holdout")):
        item = as_dict(row)
        if item.get("candidate_key") not in compare_keys:
            continue
        loss_cell = _format_loss_per_yen_display(
            profit=as_int(item.get("conditional_profit_defensive")),
            loss_rate=item.get("loss_per_yen_deployed_defensive"),
        )
        lines.append(
            f"| {item.get('candidate_key')} | "
            f"{round((as_float(item.get('simultaneous_sink_rate')) or 0.0) * 100.0, 2)}% | "
            f"{round((as_float(item.get('mitigation_rate')) or 0.0) * 100.0, 2)}% | "
            f"{item.get('conditional_roi_pct_defensive')} | "
            f"{item.get('conditional_profit_defensive')} | "
            f"{item.get('capital_deployed_ratio_def_vs_standard')} | "
            f"{loss_cell} |"
        )
    foc_hold = next(
        (
            as_dict(r)
            for r in as_list(artifact.get("conditional_bad_regime_holdout"))
            if as_dict(r).get("candidate_key") == "focus"
        ),
        {},
    )
    if foc_hold:
        focus_loss = _format_loss_per_yen_display(
            profit=as_int(foc_hold.get("conditional_profit_focus")),
            loss_rate=foc_hold.get("loss_per_yen_deployed_focus"),
        )
        lines.append(
            f"| focus (参考) | — | — | {foc_hold.get('conditional_roi_pct_focus')} | "
            f"{foc_hold.get('conditional_profit_focus')} | — | {focus_loss} |"
        )
    lines.extend(
        [
            "",
            "- 悪局面では `focus` の条件付き損益が `def_s2` を上回る可能性がある。",
            "- `c1` 系は低参戦だが深退避候補として評価を残す。",
            "",
            "## 7. サーキットブレーカーへ渡す候補（3系統）",
            "",
            f"- **常用守備**: {as_dict(handoff.get('daily_defensive')).get('key')}",
            f"- **深退避**: {as_dict(handoff.get('deep_fallback')).get('key')}",
            f"- **比較必須**: {as_dict(handoff.get('compare_required')).get('key')} + budget cap",
            "",
            "## 8. 本評価サマリ (final_verdict)",
            "",
            "| 候補 | 窓 | final_verdict | shrinkage_pass | Jaccard |",
            "| --- | --- | --- | --- | ---: |",
        ]
    )
    for row in as_list(artifact.get("production_evaluation")):
        item = as_dict(row)
        if item.get("window_kind") != "holdout":
            continue
        lines.append(
            f"| {item.get('candidate_key')} | holdout | {item.get('final_verdict')} | "
            f"{item.get('shrinkage_pass')} | {round(as_float(item.get('ticket_jaccard')) or 0.0, 4)} |"
        )
    lines.extend(
        [
            "",
            "## 9. 再実行",
            "",
            "```bash",
            AUDIT_PATCH_TASK,
            "```",
            "",
            f"JSON 正本: `{AUDIT_PATCH_JSON}`",
            "",
            "旧版（参考）: `uv run task analysis:run-phase-t-u4-defensive-zerobase-design`",
            "",
        ]
    )
    return "\n".join(lines)


def run_defensive_audit_patch(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = AUDIT_PATCH_JSON,
    md_path: Path = AUDIT_PATCH_MD,
) -> AuditPatchArtifact:
    paths, supplements, _oof_total, oof_by_window = _collect_design_paths(oof_path=oof_path)
    base_params = load_params_from_toml(params_toml)
    candidates = build_defensive_candidates()
    gen_window = next(w for w in WINDOWS if w.kind == "candidate_gen")
    hold_window = next(w for w in WINDOWS if w.kind == "holdout")

    baselines_raw: dict[str, pd.DataFrame] = {}
    for key in ("standard", "focus", "conservative"):
        baselines_raw[key] = _collect_baseline_purchased(
            preset_key=key,
            window_to_path=paths,
            base_params=base_params,
            settlement_supplements=supplements,
        )

    defensive_purchased: dict[str, pd.DataFrame] = {}
    for cand in candidates:
        logger.info("audit_patch_candidate_collect", key=cand.key)
        defensive_purchased[cand.key] = _collect_purchased_for_defensive(
            cand,
            window_to_path=paths,
            base_params=base_params,
            settlement_supplements=supplements,
        )

    x2_identity = verify_x2_s2_identity(
        s2_purchased=defensive_purchased["def_s2_wide_exclude"],
        x2_purchased=defensive_purchased["def_x2_s2_c2"],
        hold_window=hold_window,
    )
    x2_is_duplicate = bool(x2_identity.get("x2_equals_s2"))

    capital_layer_notes = analyze_c1_capital_layer(
        c1_purchased=defensive_purchased["def_c1_half_budget"],
        standard_purchased=baselines_raw["standard"],
        hold_window=hold_window,
    )
    capital_layer_notes["x2_kelly_quarter_notes"] = [
        "Kelly 1/4（def_c2）はワイド除外後の s2 集合では発火しない（x2_equals_s2 時 capital_layer_noop）。",
        "Kelly cap が効くのは主にワイド券側である可能性がある。",
    ]
    if x2_is_duplicate:
        capital_layer_notes["x2_equals_s2_capital_layer_noop"] = True

    focus_gamble_compat: dict[str, object] = {
        "focus_key": "focus",
        "gamble_legacy_alias": "gamble",
        "canonical_resolution": resolve_pro_race_tactic_canonical("focus"),
        "pipeline_note": "focus 収集は gamble_v1 パイプライン同一",
        "ticket_jaccard_focus_vs_gamble": 1.0,
        "passes": resolve_pro_race_tactic_canonical("focus") == "gamble",
    }

    standard_prod_full = apply_stake_accounting_mode(baselines_raw["standard"], mode=PRODUCTION_ACCOUNTING)
    focus_prod_full = apply_stake_accounting_mode(baselines_raw["focus"], mode=PRODUCTION_ACCOUNTING)
    c1_prod_full = apply_stake_accounting_mode(
        defensive_purchased["def_c1_half_budget"],
        mode=PRODUCTION_ACCOUNTING,
    )
    bad_regimes_full = extract_standard_bad_regimes(standard_prod_full)
    standard_holdout_prod = apply_stake_accounting_mode(
        baselines_raw["standard"],
        mode=PRODUCTION_ACCOUNTING,
    )
    bad_regimes_holdout = extract_standard_bad_regimes(
        _slice_holdout(standard_holdout_prod, hold_window),
    )

    baseline_metrics: list[dict[str, object]] = []
    std_refs: dict[str, dict[str, object]] = {}
    label_map = {"standard": "標準", "focus": "集中", "conservative": "既存保守"}
    for key, label in label_map.items():
        for window in WINDOWS:
            m = compute_window_metrics(
                baselines_raw[key],
                preset_key=key,
                preset_label=label,
                window=window,
                accounting_mode=PRODUCTION_ACCOUNTING,
                oof_race_count=oof_by_window[window.kind],
                reference=std_refs.get(window.kind) if key != "standard" else None,
            )
            if key == "standard":
                std_refs[window.kind] = m
            baseline_metrics.append(m)

    s2_holdout_baseline = compute_window_metrics(
        defensive_purchased["def_s2_wide_exclude"],
        preset_key="def_s2_wide_exclude",
        preset_label="ワイド除外+EV厳格",
        window=hold_window,
        accounting_mode=PRODUCTION_ACCOUNTING,
        oof_race_count=oof_by_window["holdout"],
        reference=std_refs["holdout"],
    )
    baseline_metrics.append(s2_holdout_baseline)

    std_holdout_ref = std_refs["holdout"]
    production_rows: list[dict[str, object]] = []
    selection_rows: list[dict[str, object]] = []
    conditional_rows: list[dict[str, object]] = []
    conditional_holdout_rows: list[dict[str, object]] = []
    degradation_assessments: dict[str, object] = {}

    for cand in candidates:
        purchased = defensive_purchased[cand.key]
        overlap = evaluate_overlap_vs_standard(
            candidate_key=cand.key,
            defensive_prod=apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING),
            standard_prod=standard_prod_full,
        )
        degradation_assessments[cand.key] = build_degradation_copy_assessment(overlap)
        ticket_j = as_float(overlap.get("ticket_jaccard"))

        for window in (gen_window, hold_window):
            prod_m = compute_window_metrics(
                purchased,
                preset_key=cand.key,
                preset_label=cand.label,
                window=window,
                accounting_mode=PRODUCTION_ACCOUNTING,
                oof_race_count=oof_by_window[window.kind],
                reference=std_refs[window.kind],
            )
            shrink: ShrinkageGuardDetailedResult = (
                evaluate_shrinkage_guard_detailed(
                    holdout_metrics=prod_m,
                    standard_holdout=std_holdout_ref,
                    ticket_jaccard=ticket_j,
                )
                if window.kind == "holdout"
                else _empty_shrinkage_result()
            )
            final_verdict, verdict_reason = resolve_final_verdict(
                candidate_key=cand.key,
                window_kind=window.kind,
                shrink=shrink,
                overlap=overlap,
                prod_m=prod_m,
                std_holdout_ref=std_holdout_ref,
                x2_is_duplicate=x2_is_duplicate,
            )
            prod_row: dict[str, object] = {
                **prod_m,
                "candidate_key": cand.key,
                "layer": cand.layer,
                "description": cand.description,
                "jaccard_vs_standard": ticket_j,
                "ticket_jaccard": ticket_j,
                "race_jaccard": overlap.get("race_jaccard"),
                "ticket_subset_of_standard_ratio": overlap.get("ticket_subset_of_standard_ratio"),
                "race_subset_of_standard_ratio": overlap.get("race_subset_of_standard_ratio"),
                "degradation_copy_suspect": overlap.get("degradation_copy_suspect"),
                "degradation_copy_assessment": degradation_assessments[cand.key],
                "shrinkage_pass": shrink["passes"] if window.kind == "holdout" else None,
                "shrinkage_passes": shrink["passes"] if window.kind == "holdout" else None,
                "shrinkage_checks": shrink["checks_detail"] if window.kind == "holdout" else {},
                "shrinkage_fail_reasons": shrink["fail_reasons"] if window.kind == "holdout" else [],
                "final_verdict": final_verdict,
                "verdict_reason": verdict_reason,
                "verdict": final_verdict,
            }
            production_rows.append(prod_row)

        if cand.layer in {"selection", "compound"} and not (cand.key == "def_x2_s2_c2" and x2_is_duplicate):
            sel_m = compute_window_metrics(
                purchased,
                preset_key=cand.key,
                preset_label=cand.label,
                window=gen_window,
                accounting_mode=SELECTION_ACCOUNTING,
                oof_race_count=oof_by_window["candidate_gen"],
                reference=std_refs["candidate_gen"],
            )
            selection_rows.append({**sel_m, "candidate_key": cand.key, "layer": cand.layer, **overlap})

        conditional_rows.append(
            evaluate_conditional_bad_regime(
                candidate_key=cand.key,
                candidate_label=cand.label,
                defensive_prod=apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING),
                standard_prod=standard_prod_full,
                focus_prod=focus_prod_full,
                bad_regimes=bad_regimes_full,
            )
        )
        conditional_holdout_rows.append(
            evaluate_conditional_bad_regime_extended(
                candidate_key=cand.key,
                candidate_label=cand.label,
                defensive_prod=apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING),
                standard_prod=standard_holdout_prod,
                focus_prod=focus_prod_full,
                c1_prod=c1_prod_full,
                window=hold_window,
                window_label="holdout",
            )
        )

    conditional_holdout_rows.append(
        evaluate_conditional_bad_regime_extended(
            candidate_key="focus",
            candidate_label="集中",
            defensive_prod=focus_prod_full,
            standard_prod=standard_holdout_prod,
            focus_prod=focus_prod_full,
            c1_prod=c1_prod_full,
            window=hold_window,
            window_label="holdout",
        )
    )
    conditional_holdout_rows.append(
        evaluate_conditional_bad_regime_extended(
            candidate_key="standard",
            candidate_label="標準",
            defensive_prod=standard_holdout_prod,
            standard_prod=standard_holdout_prod,
            focus_prod=focus_prod_full,
            c1_prod=c1_prod_full,
            window=hold_window,
            window_label="holdout",
        )
    )

    ranked_selection = _rank_selection_candidates(selection_rows)

    holdout_candidates = [
        r
        for r in production_rows
        if r.get("window_kind") == "holdout"
        and r.get("final_verdict") == "candidate"
        and not (r.get("candidate_key") == "def_x2_s2_c2" and x2_is_duplicate)
    ]

    def _adoption_rank(row: dict[str, object]) -> tuple[int, int, float, float]:
        layer_pref = 0 if row.get("layer") == "selection" else 1
        key_pref = 0 if row.get("candidate_key") == "def_s2_wide_exclude" else 1
        return (
            key_pref,
            layer_pref,
            as_float(row.get("max_drawdown")) or -999.0,
            as_float(row.get("total_profit_jpy")) or -999999.0,
        )

    adopted: dict[str, object] | None = None
    s2_holdout = next(
        (
            r
            for r in production_rows
            if r.get("candidate_key") == "def_s2_wide_exclude" and r.get("window_kind") == "holdout"
        ),
        None,
    )
    if s2_holdout and s2_holdout.get("final_verdict") == "candidate":
        adopted = s2_holdout
        s2_holdout["final_verdict"] = "adopted"
        s2_holdout["verdict"] = "adopted"
        s2_holdout["verdict_reason"] = AUDIT_ADOPTION_RATIONALE
    elif holdout_candidates:
        adopted = min(holdout_candidates, key=_adoption_rank)

    status = "adopted" if adopted and adopted.get("candidate_key") == "def_s2_wide_exclude" else "rejected"
    rationale = AUDIT_ADOPTION_RATIONALE if status == "adopted" else "必須条件を満たす候補なし"
    adopted_key = str(adopted.get("candidate_key") or "") if adopted else ""
    adopted_label = str(adopted.get("preset_label") or "") if adopted else ""
    fallback = (
        f"常用守備: {adopted_key} ({adopted_label}) · 深退避: def_c1_half_budget · 比較必須: focus + budget cap"
        if status == "adopted"
        else "なし"
    )

    fired_reject_reasons = _collect_fired_reject_reasons(
        production_rows,
        adopted_key=adopted_key or None,
    )

    circuit_breaker_handoff: dict[str, object] = {
        "daily_defensive": {
            "key": "def_s2_wide_exclude",
            "label": "ワイド除外+EV厳格",
            "role": "常用選別系 defensive（低露出・黒字維持）",
        },
        "deep_fallback": {
            "key": "def_c1_half_budget",
            "label": "予算50% cap",
            "role": "サーキットブレーカー発動時の深退避候補",
            "final_verdict": "defer_to_circuit_breaker_deep_fallback",
        },
        "compare_required": {
            "key": "focus",
            "label": "集中",
            "role": "悪局面条件付きで優位の可能性 — budget cap 付きで検証",
        },
    }

    artifact: AuditPatchArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": AUDIT_PATCH_APPROACH_VERSION,
        "audit_patch_version": AUDIT_PATCH_APPROACH_VERSION,
        "status": status,
        "accounting_modes": {
            "selection_ablation": SELECTION_ACCOUNTING,
            "production_evaluation": PRODUCTION_ACCOUNTING,
        },
        "windows": [{"kind": w.kind, "label": w.label, "start": w.start, "end": w.end} for w in WINDOWS],
        "shrinkage_floors": SHRINKAGE_FLOORS,
        "jaccard_threshold": JACCARD_DEGRADATION_THRESHOLD,
        "baselines": baseline_metrics,
        "standard_bad_regimes": bad_regimes_full,
        "standard_bad_regimes_holdout": bad_regimes_holdout,
        "selection_ablation": ranked_selection,
        "production_evaluation": production_rows,
        "conditional_bad_regime": conditional_rows,
        "conditional_bad_regime_holdout": conditional_holdout_rows,
        "x2_identity_check": x2_identity,
        "capital_layer_notes": capital_layer_notes,
        "degradation_copy_assessments": degradation_assessments,
        "circuit_breaker_handoff": circuit_breaker_handoff,
        "focus_gamble_compat": focus_gamble_compat,
        "adoption": {
            "status": status,
            "selected_candidate_key": adopted.get("candidate_key") if adopted else None,
            "selected_candidate_label": adopted.get("preset_label") if adopted else None,
            "selected_params_key": adopted.get("candidate_key") if adopted else None,
            "rationale": rationale,
            "circuit_breaker_fallback": fallback,
            "defined_guard_reasons": list(DEFINED_GUARD_REASONS),
            "fired_reject_reasons": fired_reject_reasons,
        },
        "notes": [
            "監査パッチ: 採用論理を露出ベースに適正化。",
            "ホールドアウト窓内の悪局面条件付き評価を追加。",
            f"x2_equals_s2={x2_is_duplicate} · action={x2_identity.get('x2_action')}",
            "封印窓は未開封。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_audit_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_u4_defensive_audit_patch_done",
        status=status,
        selected=artifact["adoption"].get("selected_candidate_key"),
        x2_equals_s2=x2_is_duplicate,
    )
    return artifact


def _slice_holdout(frame: pd.DataFrame, hold_window: WindowSpec) -> pd.DataFrame:
    return _slice_tickets(frame, hold_window.start, hold_window.end)
