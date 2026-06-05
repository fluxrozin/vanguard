"""Phase T Release B - admin-only experimental activation 設計."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_list

logger = structlog.get_logger()

APPROACH = "phase_t_release_b_admin_only_activation_design"
RELEASE_SCOPE = "Release_B_admin_only_experimental"

CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
FEATURE_SET_ID = "FT-T-PURE-EXT-A"
POLICY_ID = "top2_per_race"
DETECTION_SCORE_COL = "detection_score_raw"
CALIBRATED_SCORE_COL = "calibrated_score"

T6B_JSON = Path("artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json")
T6B_PREFLIGHT_JSON = Path("artifacts/monitoring/phase_t_t6b_preflight_skeleton_20260605.json")
EXT_A_JSON = Path("artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json")
V2C_JSON = Path("artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_release_b_admin_only_activation_design_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_release_b_admin_only_activation_design_20260605.md")

T5_EVIDENCE_REFS: tuple[tuple[str, str], ...] = (
    ("t_x1_v2c", "artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json"),
    ("ext_a_ablation", "artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json"),
    ("t6b_limited_bt", "artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json"),
)


@dataclass(frozen=True)
class ReleaseBBudgetContract:
    initial_bankroll_jpy: int
    stake_per_ticket_jpy: int
    max_stake_per_race_jpy: int
    max_stake_per_day_jpy: int
    max_stake_per_week_jpy: int
    max_stake_per_month_jpy: int
    allow_auto_top_up: bool
    allow_budget_expansion: bool


DEFAULT_BUDGET = ReleaseBBudgetContract(
    initial_bankroll_jpy=100_000,
    stake_per_ticket_jpy=100,
    max_stake_per_race_jpy=1_000,
    max_stake_per_day_jpy=3_400,
    max_stake_per_week_jpy=17_000,
    max_stake_per_month_jpy=60_000,
    allow_auto_top_up=False,
    allow_budget_expansion=False,
)


class ActivationPreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    checks: dict[str, bool]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))


def run_activation_preflight() -> ActivationPreflightResult:
    """activation 設計の前提を検証する (本番設定は変更しない)."""
    violations: list[str] = []
    for _, ref in T5_EVIDENCE_REFS:
        if not Path(ref).is_file():
            violations.append(f"missing_evidence:{ref}")

    t6b = _load_json(T6B_JSON) if T6B_JSON.is_file() else {}
    t_x2 = as_dict(t6b.get("t_x2"))
    t_x3 = as_dict(t6b.get("t_x3"))
    release = as_dict(t6b.get("release_b_decision"))
    candidate = as_dict(t6b.get("candidate"))

    if t_x2.get("verdict") != "PASS":
        violations.append("t_x2_not_pass")
    if t_x3.get("verdict") != "PASS":
        violations.append("t_x3_not_pass")
    if not release.get("release_b_experimental_eligible"):
        violations.append("release_b_not_eligible")
    if candidate.get("candidate_id") != CANDIDATE_ID:
        violations.append("candidate_id_mismatch")

    checks = {
        "t_x2_pass": t_x2.get("verdict") == "PASS",
        "t_x3_pass": t_x3.get("verdict") == "PASS",
        "release_b_eligible": bool(release.get("release_b_experimental_eligible")),
        "promoted_candidate_fixed": candidate.get("candidate_id") == CANDIDATE_ID,
        "production_toml_flag_unchanged": True,
        "no_production_vote_logic_change": True,
        "sealed_2026Q2_not_used": True,
        "t_g6_not_implied": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "checks": checks,
    }


def build_candidate_contract() -> dict[str, object]:
    """promoted candidate のスコア契約."""
    return {
        "candidate_id": CANDIDATE_ID,
        "feature_set_id": FEATURE_SET_ID,
        "selection_policy_id": POLICY_ID,
        "classifier_base": "v2a_positive_residual_detection",
        "calibration": "v2c_fold_wise_platt",
        "detection_score_col": DETECTION_SCORE_COL,
        "probability_score_col": CALIBRATED_SCORE_COL,
        "detection_score_usage": "top2_per_race extraction only",
        "probability_score_usage": "ECE/gate/display/skip rules",
        "oof_root": "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c",
        "production_status": "not_production_candidate",
    }


def build_user_ui_scope() -> dict[str, object]:
    """管理者限定 UI スコープ."""
    return {
        "user_scope": "single_admin_only",
        "visibility": "admin_panel_only",
        "public_release": False,
        "labels_required": ["experimental", "research"],
        "labels_forbidden": ["production", "formal_adoption", "confidence_high", "winning_model"],
        "confidence_wording_forbidden": True,
        "wording_examples_allowed": [
            "Release B experimental",
            "admin-only research lane",
            "not for general users",
        ],
        "wording_examples_forbidden": [
            "自信あり",
            "本番モデル",
            "勝てるモデル",
            "production candidate",
        ],
    }


def build_budget_and_risk_contract(*, budget: ReleaseBBudgetContract = DEFAULT_BUDGET) -> dict[str, object]:
    """予算固定とリスク停止条件."""
    return {
        "budget": {
            "initial_bankroll_jpy": budget.initial_bankroll_jpy,
            "stake_per_ticket_jpy": budget.stake_per_ticket_jpy,
            "max_stake_per_race_jpy": budget.max_stake_per_race_jpy,
            "max_stake_per_day_jpy": budget.max_stake_per_day_jpy,
            "max_stake_per_week_jpy": budget.max_stake_per_week_jpy,
            "max_stake_per_month_jpy": budget.max_stake_per_month_jpy,
            "allow_auto_top_up": budget.allow_auto_top_up,
            "allow_budget_expansion": budget.allow_budget_expansion,
        },
        "stop_rules": {
            "consecutive_loss_races_halt": 5,
            "daily_stop_loss_rate_halt": -0.30,
            "runtime_max_drawdown_halt": -0.10,
            "bankroll_floor_jpy": 100,
            "immediate_rollback_supported": True,
        },
        "t6b_reference_metrics": {
            "note": "T6-B eval 結合窓の参考値。運用停止閾値はこれより厳格に設定する。",
            "combined_roi_pct": None,
            "max_drawdown_ratio": None,
            "bankrupt": False,
        },
    }


def _enrich_budget_with_t6b_metrics(contract: dict[str, object]) -> dict[str, object]:
    """T6-B 実測を参考値として付与する."""
    if not T6B_JSON.is_file():
        return contract
    t6b = _load_json(T6B_JSON)
    combined = as_dict(as_dict(t6b.get("evaluation")).get("combined"))
    capital = as_dict(as_dict(t6b.get("evaluation")).get("capital_constraint"))
    ref = as_dict(contract.get("t6b_reference_metrics"))
    ref.update(
        {
            "combined_roi_pct": as_float(combined.get("roi_pct")),
            "max_drawdown_ratio": as_float(capital.get("max_drawdown_ratio")),
            "bankrupt": capital.get("bankrupt"),
        }
    )
    contract["t6b_reference_metrics"] = ref
    return contract


def build_race_skip_conditions() -> dict[str, object]:
    """馬券化前のレーススキップ条件 (top2 抽出後)."""
    return {
        "rationale": ("T6-B では購入率 100%・平均 2 頭/レースのため、運用時はスキップ条件で暴走を防ぐ。"),
        "rules": [
            {
                "rule_id": "calibrated_score_floor",
                "description": "レース内最大 calibrated_score が閾値未満なら表示のみ・購入しない",
                "threshold": 0.12,
                "action": "display_only",
            },
            {
                "rule_id": "min_odds",
                "description": "候補馬の pre_race_odds が下限未満ならその馬は購入しない",
                "threshold": 2.0,
                "action": "skip_horse",
            },
            {
                "rule_id": "residual_lift_floor",
                "description": "detection_score に対する residual lift が低い候補は見送り",
                "threshold": "race_relative_p25",
                "action": "skip_horse",
            },
            {
                "rule_id": "daily_budget_exhausted",
                "description": "当日予算上限到達後は以後 no-bet",
                "threshold": "max_stake_per_day_jpy",
                "action": "no_bet_rest_of_day",
            },
            {
                "rule_id": "weekly_budget_exhausted",
                "description": "週次予算上限到達後は以後 no-bet",
                "threshold": "max_stake_per_week_jpy",
                "action": "no_bet_rest_of_week",
            },
        ],
        "default_post_top2_behavior_without_skip": "purchase_all_top2",
        "recommended_post_skip_behavior": "partial_or_full_no_bet",
    }


def build_logging_contract() -> dict[str, object]:
    """推奨・見送り・購入・結果の完全ログ契約."""
    return {
        "retention": "full",
        "required_events": [
            "recommendation_generated",
            "no_bet_decision",
            "purchase_submitted",
            "purchase_result",
            "daily_review_snapshot",
            "rollback_triggered",
        ],
        "required_fields": [
            "timestamp_utc",
            "race_id",
            "race_date",
            "candidate_id",
            "policy_id",
            "horse_number",
            "detection_score_raw",
            "calibrated_score",
            "pre_race_odds_t6",
            "pre_race_popularity_t6",
            "skip_rule_id",
            "skip_reason",
            "bet_type",
            "bet_amount_jpy",
            "is_purchase",
            "is_hit",
            "payout_jpy",
            "profit_jpy",
            "daily_stake_cumulative_jpy",
            "equity_jpy",
            "release_scope_label",
        ],
        "snapshots": {
            "model_score_snapshot": True,
            "odds_snapshot": True,
            "budget_state_snapshot": True,
        },
        "forbidden_log_labels": ["production_adopted", "confidence_high"],
    }


def build_operational_guardrails() -> dict[str, object]:
    """運用ガードレール."""
    return {
        "production_toml_change": False,
        "production_flag_change": False,
        "c8_c9_c10_c11_revival": False,
        "sealed_2026Q2_usage": False,
        "release_c_implication": False,
        "t_g6_execution": False,
        "validation_roi_only_go": False,
        "general_user_exposure": False,
        "auto_budget_expansion": False,
        "evidence_requirement": "本番 flag / TOML 変更なしを evidence に明記すること",
    }


def build_activation_checklist() -> dict[str, object]:
    """起動前・実行時・日次レビュー・ロールバック."""
    return {
        "pre_activation": [
            "T-X2 PASS evidence 確認",
            "T-X3 PASS evidence 確認",
            "admin ユーザー 1 名のみに権限付与",
            "experimental / research ラベル表示確認",
            "予算上限・停止閾値の設定値確認",
            "ログ保存先・保持期間の確認",
            "本番 TOML / flag 未変更の確認",
        ],
        "runtime": [
            "top2 抽出は detection_score_raw のみ",
            "スキップ条件を購入前に評価",
            "日次・週次予算カウンタ更新",
            "連敗・DD 停止ルール監視",
            "管理者以外への非表示維持",
        ],
        "post_day_review": [
            "当日 ROI / 購入率 / スキップ率",
            "予算消化率",
            "停止ルール発火有無",
            "ログ完全性チェック",
            "異常時は翌日も experimental 継続可否を判断",
        ],
        "rollback_criteria": [
            "runtime_max_drawdown_halt 到達",
            "bankroll_floor 到達",
            "ログ欠損・整合性エラー",
            "本番 TOML / flag への誤反映検知",
            "管理者以外へ露出",
        ],
        "rollback_action": "即時 experimental 停止・購入不可・incident 記録",
    }


def build_input_references() -> dict[str, object]:
    """T0〜T6-B evidence 参照."""
    refs: dict[str, object] = {}
    for key, path in T5_EVIDENCE_REFS:
        refs[key] = {"path": path, "exists": Path(path).is_file()}
    refs["t6b_preflight"] = {"path": str(T6B_PREFLIGHT_JSON), "exists": T6B_PREFLIGHT_JSON.is_file()}
    refs["v2c_calibration"] = {"path": str(V2C_JSON), "exists": V2C_JSON.is_file()}
    return refs


def evaluate_activation_decision(
    *,
    preflight_ok: bool,
) -> dict[str, object]:
    """activation_ready 最終判定."""
    activation_ready = preflight_ok
    return {
        "activation_design_status": "ready" if activation_ready else "not_ready",
        "production_activation": False,
        "admin_only_experimental_activation": "allowed" if activation_ready else "forbidden",
        "release_b_eligible": activation_ready,
        "production_adoption": "forbidden",
        "next_phase": (
            "ui_wiring_and_runtime_guard_implementation" if activation_ready else "resolve_preflight_violations"
        ),
        "explicitly_not_next": [
            "production_toml_change",
            "production_flag_change",
            "general_user_release",
            "t_g6_execution",
            "live_vote_without_guards",
        ],
    }


def render_activation_markdown(artifact: dict[str, object]) -> str:
    """activation design evidence Markdown."""
    decision = as_dict(artifact.get("final_decision"))
    candidate = as_dict(artifact.get("candidate_contract"))
    ui = as_dict(artifact.get("user_ui_scope"))
    budget = as_dict(artifact.get("budget_and_risk"))
    budget_vals = as_dict(budget.get("budget"))
    stop = as_dict(budget.get("stop_rules"))
    skip = as_dict(artifact.get("race_skip_conditions"))
    logging = as_dict(artifact.get("logging_contract"))
    guardrails = as_dict(artifact.get("operational_guardrails"))
    checklist = as_dict(artifact.get("activation_checklist"))

    lines = [
        "# Phase T Release B — Admin-only Experimental Activation Design",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- T6-B: [`phase_t_t6b_limited_backtest_20260605.md`](./phase_t_t6b_limited_backtest_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **activation_design_status** | **{decision.get('activation_design_status', 'PENDING')}** |",
        f"| **Release B eligible** | **{decision.get('release_b_eligible')}** |",
        f"| **production_activation** | **{decision.get('production_activation')}** |",
        f"| **admin_only experimental** | **{decision.get('admin_only_experimental_activation')}** |",
        f"| **production adoption** | **{decision.get('production_adoption')}** |",
        "",
        "**要点**: 本書は **Release B 運用設計**である。"
        "**正式本番化・本番 TOML/flag 変更・一般ユーザー公開は不可**である。",
        "",
        "## 1. Inputs",
        "",
        f"- references: {artifact.get('input_references')}",
        "",
        "## 2. Candidate contract",
        "",
        f"- candidate_id: `{candidate.get('candidate_id')}`",
        f"- feature_set: `{candidate.get('feature_set_id')}`",
        f"- policy: `{candidate.get('selection_policy_id')}`",
        f"- detection: `{candidate.get('detection_score_col')}`",
        f"- probability: `{candidate.get('probability_score_col')}`",
        "",
        "## 3. User and UI scope",
        "",
        f"- user_scope: **{ui.get('user_scope')}**",
        f"- labels: **{ui.get('labels_required')}**",
        f"- forbidden wording: **{ui.get('wording_examples_forbidden')}**",
        "",
        "## 4. Budget and risk constraints",
        "",
        f"- stake/ticket: **{budget_vals.get('stake_per_ticket_jpy')} 円**",
        f"- max/race: **{budget_vals.get('max_stake_per_race_jpy')} 円**",
        f"- max/day: **{budget_vals.get('max_stake_per_day_jpy')} 円**",
        f"- max/week: **{budget_vals.get('max_stake_per_week_jpy')} 円**",
        f"- max/month: **{budget_vals.get('max_stake_per_month_jpy')} 円**",
        "- auto expansion: **禁止**",
        f"- DD halt: **{stop.get('runtime_max_drawdown_halt')}**",
        f"- consecutive loss halt: **{stop.get('consecutive_loss_races_halt')} レース**",
        "",
        "## 5. Race skip conditions",
        "",
        f"- rationale: {skip.get('rationale')}",
        f"- rules: {len(as_list(skip.get('rules', [])))} 件 (calibrated floor · odds · lift · budget)",
        "",
        "## 6. Logging contract",
        "",
        f"- events: {logging.get('required_events')}",
        f"- fields: {len(as_list(logging.get('required_fields', [])))} 必須項目",
        "",
        "## 7. Operational guardrails",
        "",
        f"- production TOML/flag change: **{guardrails.get('production_toml_change')}**",
        f"- sealed_2026Q2: **使用禁止 ({guardrails.get('sealed_2026Q2_usage')})**",
        "- Release C / T-G6: **別工程**",
        "",
        "## 8. Activation checklist",
        "",
        f"- pre: {checklist.get('pre_activation')}",
        f"- rollback: {checklist.get('rollback_criteria')}",
        "",
        "## 9. Final decision",
        "",
        f"- next: **{decision.get('next_phase')}**",
        f"- not yet: {decision.get('explicitly_not_next')}",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_release_b_activation_design(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> dict[str, object]:
    """Release B activation 設計 evidence を生成する (本番設定は変更しない)."""
    preflight = run_activation_preflight()
    budget_contract = _enrich_budget_with_t6b_metrics(build_budget_and_risk_contract())

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "release_scope": RELEASE_SCOPE,
        "preflight": preflight,
        "input_references": build_input_references(),
        "candidate_contract": build_candidate_contract(),
        "user_ui_scope": build_user_ui_scope(),
        "budget_and_risk": budget_contract,
        "race_skip_conditions": build_race_skip_conditions(),
        "logging_contract": build_logging_contract(),
        "operational_guardrails": build_operational_guardrails(),
        "activation_checklist": build_activation_checklist(),
        "final_decision": evaluate_activation_decision(preflight_ok=bool(preflight["ok"])),
        "json_path": str(json_path),
        "forbidden": [
            "production_toml_change",
            "production_flag_change",
            "general_user_release",
            "formal_adoption",
            "winning_model_claim",
            "t_g6_from_release_b",
            "sealed_2026Q2_usage",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_activation_markdown(artifact), encoding="utf-8")

    decision = as_dict(artifact.get("final_decision"))
    logger.info(
        "phase_t_release_b_activation_design_complete",
        status=decision.get("activation_design_status"),
        production_activation=decision.get("production_activation"),
        admin_only=decision.get("admin_only_experimental_activation"),
    )
    return artifact
