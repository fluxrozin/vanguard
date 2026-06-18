"""Phase T U4 — サーキットブレーカー 実装前仕様パッチ."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_circuit_breaker_design import (
    CAUSE_FALLBACK_MAP,
    DEFAULT_UI_SPEC,
    STATE_MACHINE_SPEC,
    _write_ui_api_spec,
    build_breaker_state_example,
    build_ui_api_contract,
)
from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_audit_patch import (
    _auto_halt_ledger_consistent,
    _collect_holdout_streams,
    _episodes_respect_minimum_observation,
    _first_episode_start,
)
from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import (
    REGISTERED_TRIGGERS_V2,
    SIMULATION_ENGINE_VERSION,
    SIMULATION_RECOVERY_APPROVAL_MODEL,
    TERMINAL_STATUS,
    THRESHOLD_VERSION_V2,
    build_daily_loss_jpy_scale_note,
    build_flapping_definition,
    build_future_auto_switch_adoption_criteria,
    build_metric_definitions,
    build_monitor_only_definition,
    build_post_recovery_cooldown_spec,
    build_recovery_conditions_with_measured_on,
    run_reference_simulation_v2,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_circuit_breaker_pre_implementation_spec_patch"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_cb_pre_impl_spec_patch_v1"

PATCH_JSON = Path("artifacts/monitoring/phase_t_u4_circuit_breaker_pre_implementation_spec_patch_20260611.json")
PATCH_MD = Path("docs/analysis/evidence/phase_t_u4_circuit_breaker_pre_implementation_spec_patch_20260611.md")
UI_SPEC_PRE_IMPL_PATCH = Path(
    "docs/history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_pre_impl_patch_20260611.md"
)
AUDIT_PATCH_JSON = Path("artifacts/monitoring/phase_t_u4_circuit_breaker_simulation_audit_patch_20260611.json")


class PreImplementationSpecPatchArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    status_meaning: str
    recommended_implementation_mode: str
    auto_switch_enabled: bool
    simulation_engine_version: str
    threshold_version: str
    post_recovery_cooldown: dict[str, object]
    recovery_additional_conditions: list[dict[str, object]]
    flapping_definition: dict[str, object]
    flapping_count: int | None
    auto_halt_reference_findings: dict[str, object]
    future_auto_switch_adoption_criteria: dict[str, object]
    daily_loss_jpy_scale_note: dict[str, object]
    ui_api_spec_updates: dict[str, object]
    registered_triggers: list[dict[str, object]]
    state_transition_log: list[dict[str, object]]
    trigger_episodes: list[dict[str, object]]
    policy_comparison: list[dict[str, object]]
    metric_definitions: dict[str, object]
    monitor_only_definition: dict[str, object]
    simulation_limitations: list[str]
    breaker_state_example: dict[str, object]
    quality_checks: dict[str, object]
    next_implementation_recommendation: list[str]
    ui_api_spec_path: str
    ui_api_spec_pre_impl_patch_path: str
    notes: list[str]


def _same_ticket_recovery_refire(transition_log: list[dict[str, object]]) -> bool:
    """同一 ticket で RECOVERY_PENDING→NORMAL 直後に DEFENSIVE 再発火が無説明で起きていないか。"""
    for i, entry in enumerate(transition_log):
        if entry.get("to_state") != "NORMAL" or entry.get("from_state") != "RECOVERY_PENDING":
            continue
        ticket = as_int(entry.get("ticket_index"))
        if ticket is None:
            continue
        for later in transition_log[i + 1 :]:
            if as_int(later.get("ticket_index")) != ticket:
                break
            if later.get("to_state") == "DEFENSIVE":
                return True
    return False


def _extract_auto_halt_findings(policy_rows: list[dict[str, object]]) -> dict[str, object]:
    auto_row = next((r for r in policy_rows if r.get("policy_key") == "auto_halt_reference"), {})
    monitor_row = next((r for r in policy_rows if r.get("policy_key") == "monitor_only"), {})
    breaker_rows = [
        r
        for r in policy_rows
        if r.get("policy_key") not in {"auto_halt_reference", "monitor_only", "no_breaker"} and r.get("available")
    ]
    auto_profit = as_int(auto_row.get("total_profit_jpy")) or 0
    beats_all_breaker = all((as_int(r.get("total_profit_jpy")) or -(10**9)) < auto_profit for r in breaker_rows)
    return {
        "auto_halt_total_profit_jpy": auto_profit,
        "monitor_only_total_profit_jpy": as_int(monitor_row.get("total_profit_jpy")),
        "beats_all_circuit_breaker_policies_on_profit": beats_all_breaker,
        "activation_count": as_int(auto_row.get("activation_count")),
        "max_drawdown": auto_row.get("max_drawdown"),
        "metric_applicability": auto_row.get("metric_applicability"),
        "interpretation": (
            "v2シミュレーションでは、既存の auto_halt_reference が利益面で全ブレーカーポリシーを上回った。"
            "精緻な段階ブレーカーが既存の単純停止機構を上回ることをまだ示せていない。"
            "したがって初期実装は monitor_only とし、自動切替は有効化しない。"
        ),
    }


def _render_pre_impl_markdown(artifact: PreImplementationSpecPatchArtifact) -> str:
    monitor = as_dict(artifact.get("monitor_only_definition"))
    auto_findings = as_dict(artifact.get("auto_halt_reference_findings"))
    quality = as_dict(artifact.get("quality_checks"))
    policies = as_list(artifact.get("policy_comparison"))

    lines = [
        "# Phase T U4 — サーキットブレーカー 実装前仕様パッチ",
        "",
        "## 要点",
        "",
        f"- **status**: `{artifact.get('status')}`",
        f"- **意味**: {artifact.get('status_meaning')}",
        f"- **推奨実装モード**: `{artifact.get('recommended_implementation_mode')}`",
        f"- **auto_switch_enabled**: `{artifact.get('auto_switch_enabled')}`",
        "",
        "設計・v2シミュレーション監査は完了済み。",
        "本パッチは monitor_only API/UI 実装前の最終仕様整合である。",
        "",
        "## 1. 終端ステータス",
        "",
        "- 設計は採用済み",
        "- monitor_only 実装は承認可能",
        "- 自動プリセット切替は保留",
        "",
        "## 2. 復帰直後フラッピング防止",
        "",
        "- `all_triggers_below_fire_threshold` を復帰承認の必須条件に追加",
        "- `post_recovery_cooldown`（10買い目）で同一 ticket/race 再発火を抑制",
        f"- monitor_only flapping_count: {quality.get('monitor_only_flapping_count')}",
        "",
        "## 3. auto_halt_reference の位置づけ",
        "",
        str(auto_findings.get("interpretation")),
        "",
        f"- auto_halt 利益: {auto_findings.get('auto_halt_total_profit_jpy')} 円",
        f"- 全ブレーカーポリシー超え: {auto_findings.get('beats_all_circuit_breaker_policies_on_profit')}",
        "",
        "## 4. 将来の自動切替採用基準",
        "",
        "no_breaker に勝つだけでは不十分。auto_halt_reference に対する総合優位が必要。",
        "",
        "## 5. 修正後ポリシー比較",
        "",
        "| ポリシー | 発動 | 純利益 | Max DD | フラッピング |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in policies:
        item = as_dict(row)
        if not item.get("available"):
            continue
        lines.append(
            f"| {item.get('policy_key')} | {item.get('activation_count')} | "
            f"{item.get('total_profit_jpy')} | {item.get('max_drawdown')} | "
            f"{item.get('flapping_count')} |"
        )
    lines.extend(
        [
            "",
            "## 6. UI/API 仕様更新",
            "",
            "- サンプル JSON を v2（`hit_z_drift_proxy`, `u4_cb_thresholds_v2`）へ統一",
            "- `measured_on` / `post_recovery_cooldown` / `all_triggers_below_fire_threshold` を反映",
            "- `auto_switch_enabled: false` を明示",
            "- `daily_loss_jpy` スケール注意を追記",
            "",
            "## 7. 次実装フェーズ",
            "",
        ]
    )
    for step in as_list(artifact.get("next_implementation_recommendation")):
        lines.append(f"- {step}")
    for reason in as_list(monitor.get("rationale")):
        lines.append(f"- （monitor_only 理由）{reason}")
    lines.extend(
        [
            "",
            "## 8. 再実行",
            "",
            "```bash",
            "uv run task analysis:run-phase-t-u4-circuit-breaker-pre-implementation-spec-patch",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _write_ui_spec_pre_impl_patch(path: Path) -> None:
    contract = build_ui_api_contract()
    example = build_breaker_state_example()
    lines = [
        "# Phase T U4 — サーキットブレーカー UI/API 実装前仕様パッチ",
        "",
        "正本: `docs/spec/api-and-data-contract.md` §4.16 · アーカイブ: `docs/history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_20260611.md`",
        "",
        "## v2 化（旧名廃止）",
        "",
        "| 旧 | 新 |",
        "| --- | --- |",
        "| psi_proxy_hit_z_drift | hit_z_drift_proxy |",
        "| psi_proxy | hit_z_drift_proxy |",
        "| PSI 代理 | hit-z ドリフト代理 |",
        "| u4_cb_thresholds_v1 | u4_cb_thresholds_v2 |",
        "",
        "## 追加フィールド",
        "",
        "- `measured_on`（RecoveryChecklistItem 必須）",
        "- `all_triggers_below_fire_threshold`",
        "- `post_recovery_cooldown`",
        "- `auto_switch_enabled: false`",
        "- `registered_threshold_version: u4_cb_thresholds_v2`",
        "",
        "## active_preset 廃止",
        "",
        "`original_requested_preset` / `effective_preset` の2軸のみ。",
        "",
        f"エンドポイント: `{contract.get('endpoint')}`",
        "",
        "## サンプル JSON（抜粋）",
        "",
        "```json",
        json.dumps(
            {
                "status": example.get("status"),
                "auto_switch_enabled": example.get("auto_switch_enabled"),
                "registered_threshold_version": example.get("registered_threshold_version"),
                "post_recovery_cooldown": example.get("post_recovery_cooldown"),
            },
            ensure_ascii=False,
            indent=2,
        ),
        "```",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def run_circuit_breaker_pre_implementation_spec_patch(
    *,
    json_path: Path = PATCH_JSON,
    md_path: Path = PATCH_MD,
    ui_spec_path: Path = DEFAULT_UI_SPEC,
    ui_spec_pre_impl_patch_path: Path = UI_SPEC_PRE_IMPL_PATCH,
) -> PreImplementationSpecPatchArtifact:
    """実装前仕様パッチを実行する。"""
    holdout_standard, holdout_streams, timeline, race_order, lookups = _collect_holdout_streams(
        oof_path=V2C_CALIBRATED_OOF,
        params_toml=DEFAULT_PARAMS_TOML,
    )

    sim_out = run_reference_simulation_v2(
        standard=holdout_standard,
        streams=holdout_streams,
        timeline=timeline,
        race_order=race_order,
        lookups=lookups,
    )

    policy_rows = [as_dict(r) for r in as_list(sim_out.get("policy_comparison_fixed"))]
    episodes = [as_dict(e) for e in as_list(sim_out.get("trigger_episodes"))]
    transition_log = [as_dict(t) for t in as_list(sim_out.get("state_transition_log"))]

    monitor_row = next((r for r in policy_rows if r.get("policy_key") == "monitor_only"), {})
    ref_flapping = as_int(monitor_row.get("flapping_count"))
    min_obs_ok, min_obs_violations = _episodes_respect_minimum_observation(episodes, timeline)
    same_ticket_refire = _same_ticket_recovery_refire(transition_log)
    auto_halt_ok = _auto_halt_ledger_consistent(policy_rows)
    auto_halt_findings = _extract_auto_halt_findings(policy_rows)

    limitations = [
        "ホールドアウト窓で守備候補を選び、同じ窓で退避先を評価する循環論法リスクがある。",
        str(auto_halt_findings.get("interpretation")),
        "閾値 v2 は monitor_only 蓄積後に本番校正が必要である。",
        "自動プリセット切替は feature flag OFF のまま維持する。",
    ]

    next_steps = [
        "/api/v2/dashboard/breaker-state の monitor_only 実装",
        "ダッシュボード最上部 breaker_state 常時表示",
        "WATCH 距離ゲージ",
        "復帰チェックリスト（measured_on 表示）",
        "シャドウ比較表示",
        "監査ログ",
        "手動解除 UI",
        "auto_switch feature flag OFF 維持",
    ]

    _write_ui_api_spec(ui_spec_path)
    _write_ui_spec_pre_impl_patch(ui_spec_pre_impl_patch_path)

    recovery_additional = [
        c for c in build_recovery_conditions_with_measured_on() if c.get("id") == "all_triggers_below_fire_threshold"
    ]

    flapping_zero_note = (
        "ホールドアウト窓内で RECOVERY_PENDING→NORMAL が未成立"
        "（all_triggers_below_fire_threshold 未充足）のため、"
        "復帰直後再発火・post_recovery_cooldown 違反は観測されなかった。"
        if (ref_flapping or 0) == 0
        else None
    )

    quality_checks = {
        "minimum_observation_respected": min_obs_ok,
        "minimum_observation_violations": min_obs_violations,
        "same_ticket_recovery_refire_unexplained": same_ticket_refire,
        "auto_halt_ledger_consistent": auto_halt_ok,
        "monitor_only_flapping_count": ref_flapping,
        "flapping_count_zero_explanation": flapping_zero_note,
        "activation_matches_episodes": (as_int(monitor_row.get("activation_count")) or 0) == len(episodes),
        "first_episode_start_ticket_index": _first_episode_start(episodes),
        "auto_halt_episode_metrics_null": (
            next((r for r in policy_rows if r.get("policy_key") == "auto_halt_reference"), {}).get(
                "avoided_loss_vs_standard_jpy"
            )
            is None
        ),
    }

    artifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": TERMINAL_STATUS,
        "status_meaning": "設計は採用済み。monitor_only 実装は承認。自動プリセット切替は保留。",
        "recommended_implementation_mode": "monitor_only",
        "auto_switch_enabled": False,
        "simulation_engine_version": SIMULATION_ENGINE_VERSION,
        "simulation_recovery_approval_model": SIMULATION_RECOVERY_APPROVAL_MODEL,
        "threshold_version": THRESHOLD_VERSION_V2,
        "registered_triggers": [t.to_dict() for t in REGISTERED_TRIGGERS_V2],
        "post_recovery_cooldown": build_post_recovery_cooldown_spec(),
        "recovery_additional_conditions": recovery_additional,
        "flapping_definition": build_flapping_definition(),
        "flapping_count": ref_flapping,
        "flapping_count_zero_explanation": flapping_zero_note,
        "state_machine": STATE_MACHINE_SPEC,
        "cause_fallback_map": CAUSE_FALLBACK_MAP,
        "state_transition_log": transition_log,
        "trigger_episodes": episodes,
        "policy_comparison": policy_rows,
        "metric_definitions": build_metric_definitions(),
        "monitor_only_definition": build_monitor_only_definition(),
        "auto_halt_reference_findings": auto_halt_findings,
        "future_auto_switch_adoption_criteria": build_future_auto_switch_adoption_criteria(),
        "daily_loss_jpy_scale_note": build_daily_loss_jpy_scale_note(),
        "simulation_limitations": limitations,
        "ui_api_spec_updates": {
            "threshold_version": THRESHOLD_VERSION_V2,
            "drift_metric_renamed_to": "hit_z_drift_proxy",
            "removed_legacy_names": ["psi_proxy", "psi_proxy_hit_z_drift", "u4_cb_thresholds_v1"],
            "added_fields": [
                "measured_on",
                "all_triggers_below_fire_threshold",
                "post_recovery_cooldown",
                "auto_switch_enabled",
            ],
            "active_preset": "deprecated",
        },
        "breaker_state_example": build_breaker_state_example(),
        "quality_checks": quality_checks,
        "next_implementation_recommendation": next_steps,
        "ui_api_spec_path": str(ui_spec_path),
        "ui_api_spec_pre_impl_patch_path": str(ui_spec_pre_impl_patch_path),
        "audit_patch_json_path": str(AUDIT_PATCH_JSON),
        "notes": [
            "v2 シミュレーション修正完了を前提とした実装前最終パッチ。",
            "ticket 154 復帰即再発火は all_triggers_below_fire_threshold + post_recovery_cooldown で処理。",
            "auto_halt_reference の派生指標は null（N/A）とする。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_pre_impl_markdown(cast(PreImplementationSpecPatchArtifact, artifact)), encoding="utf-8")
    logger.info(
        "phase_t_u4_circuit_breaker_pre_implementation_spec_patch_done",
        status=artifact.get("status"),
        flapping=ref_flapping,
        same_ticket_refire=same_ticket_refire,
    )
    return cast(PreImplementationSpecPatchArtifact, artifact)
