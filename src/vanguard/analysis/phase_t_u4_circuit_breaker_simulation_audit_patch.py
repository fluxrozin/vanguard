"""Phase T U4 — サーキットブレーカー シミュレーション監査パッチ."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_dict, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_circuit_breaker_design import (
    CAUSE_FALLBACK_MAP,
    DEFAULT_UI_SPEC,
    HOLDOUT_END,
    HOLDOUT_START,
    PRODUCTION_ACCOUNTING,
    STATE_MACHINE_SPEC,
    _apply_focus_budget_cap,
    _build_stream_lookup,
    _compute_timeline_metrics,
    _prepare_ticket_timeline,
    _write_ui_api_spec,
    build_breaker_state_example,
    build_ui_api_contract,
)
from vanguard.analysis.phase_t_u4_circuit_breaker_design import (
    DEFAULT_JSON as LEGACY_JSON,
)
from vanguard.analysis.phase_t_u4_circuit_breaker_simulation_engine import (
    REGISTERED_TRIGGERS_V2,
    SIMULATION_ENGINE_VERSION,
    SIMULATION_RECOVERY_APPROVAL_MODEL,
    THRESHOLD_VERSION_V2,
    build_metric_definitions,
    build_monitor_only_definition,
    build_recovery_conditions_with_measured_on,
    enrich_timeline_with_drift_proxy,
    evaluate_trigger_eligibility,
    run_reference_simulation_v2,
)
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    _collect_baseline_purchased,
    _collect_design_paths,
    _collect_purchased_for_defensive,
    build_defensive_candidates,
)
from vanguard.analysis.phase_t_u4_stake_accounting_unification import apply_stake_accounting_mode
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_circuit_breaker_simulation_audit_patch"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_cb_sim_audit_patch_v1"

PATCH_JSON = Path("artifacts/monitoring/phase_t_u4_circuit_breaker_simulation_audit_patch_20260611.json")
PATCH_MD = Path("docs/analysis/evidence/phase_t_u4_circuit_breaker_simulation_audit_patch_20260611.md")
UI_SPEC_PATCH = Path("docs/history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_patch_20260611.md")


class SimulationAuditPatchArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    recommended_policy: dict[str, object]
    recommended_implementation_mode: str
    simulation_engine_version: str
    threshold_version: str
    registered_triggers: list[dict[str, object]]
    trigger_eligibility_checks: list[dict[str, object]]
    state_transition_log: list[dict[str, object]]
    trigger_episodes: list[dict[str, object]]
    policy_comparison_fixed: list[dict[str, object]]
    policy_comparison_legacy: list[dict[str, object]]
    metric_definitions: dict[str, object]
    recovery_conditions_with_measured_on: list[dict[str, object]]
    monitor_only_definition: dict[str, object]
    simulation_limitations: list[str]
    simulation_recovery_approval_model: str
    next_implementation_recommendation: list[str]
    legacy_design_path: str
    ui_api_spec_path: str
    ui_api_spec_patch_path: str
    state_machine: dict[str, object]
    cause_fallback_map: dict[str, object]
    breaker_state_example: dict[str, object]
    integrity_checks: dict[str, object]
    notes: list[str]


def _slice_holdout_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = (dates >= pd.Timestamp(HOLDOUT_START)) & (dates <= pd.Timestamp(HOLDOUT_END))
    return frame.loc[mask].copy()


def _collect_holdout_streams(
    *,
    oof_path: Path,
    params_toml: Path,
) -> tuple[
    pd.DataFrame,
    dict[str, pd.DataFrame],
    list[dict[str, object]],
    pd.DataFrame,
    dict[str, dict[str, tuple[float, float]]],
]:
    """ホールドアウト窓のストリームとタイムラインを収集する。"""
    paths, supplements, _oof_total, _oof_by = _collect_design_paths(oof_path=oof_path)
    base_params = load_params_from_toml(params_toml)
    candidates = build_defensive_candidates()
    candidate_by_key = {c.key: c for c in candidates}

    standard_raw = _collect_baseline_purchased(
        preset_key="standard",
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
    )
    focus_raw = _collect_baseline_purchased(
        preset_key="focus",
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
    )
    streams_raw: dict[str, pd.DataFrame] = {
        "standard": apply_stake_accounting_mode(standard_raw, mode=PRODUCTION_ACCOUNTING),
        "focus_cap": _apply_focus_budget_cap(
            apply_stake_accounting_mode(focus_raw, mode=PRODUCTION_ACCOUNTING),
            cap_jpy=1500,
        ),
    }
    for key in ("def_s2_wide_exclude", "def_c1_half_budget"):
        spec = candidate_by_key[key]
        purchased = _collect_purchased_for_defensive(
            spec,
            window_to_path=paths,
            base_params=base_params,
            settlement_supplements=supplements,
        )
        streams_raw[key] = apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING)

    holdout_standard = _slice_holdout_frame(streams_raw["standard"])
    holdout_streams = {k: _slice_holdout_frame(df) for k, df in streams_raw.items()}
    timeline = enrich_timeline_with_drift_proxy(_compute_timeline_metrics(holdout_standard))
    work = _prepare_ticket_timeline(holdout_standard)
    race_order = work.drop_duplicates("race_key", keep="first")
    lookups = _build_stream_lookup(holdout_streams)
    return holdout_standard, holdout_streams, timeline, race_order, lookups


def _first_episode_start(episodes: list[dict[str, object]]) -> int | None:
    if not episodes:
        return None
    return as_int(episodes[0].get("start_ticket_index"))


def _episodes_respect_minimum_observation(
    episodes: list[dict[str, object]],
    timeline: list[dict[str, object]],
) -> tuple[bool, list[str]]:
    """各エピソードの発火トリガーが minimum_observation_count を満たすか検証する。"""
    trigger_map = {t.trigger_id: t for t in REGISTERED_TRIGGERS_V2}
    violations: list[str] = []
    for ep in episodes:
        start = as_int(ep.get("start_ticket_index")) or 0
        metrics = next((t for t in timeline if as_int(t.get("ticket_index")) == start), {})
        for tid in as_list(ep.get("trigger_ids")):
            trigger_id = str(tid)
            trig = trigger_map.get(trigger_id)
            if trig is None:
                continue
            elig = evaluate_trigger_eligibility(trig, ticket_index=start, metrics=metrics)
            if not elig.get("eligible"):
                violations.append(
                    f"{trigger_id}@ticket{start}: obs={elig.get('observation_count')} required={elig.get('required')}"
                )
    return len(violations) == 0, violations


def _auto_halt_ledger_consistent(policy_rows: list[dict[str, object]]) -> bool:
    """auto_halt_reference の標準損益が標準ストリームと一致するか。"""
    standard_row = next((r for r in policy_rows if r.get("policy_key") == "monitor_only"), None)
    auto_row = next((r for r in policy_rows if r.get("policy_key") == "auto_halt_reference"), None)
    if standard_row is None or auto_row is None:
        return False
    std_profit = as_int(standard_row.get("standard_total_profit_jpy"))
    halt_std = as_int(auto_row.get("standard_total_profit_jpy"))
    return std_profit is not None and std_profit == halt_std


def _render_audit_patch_markdown(artifact: SimulationAuditPatchArtifact) -> str:
    legacy_policies = as_list(artifact.get("policy_comparison_legacy"))
    fixed_policies = as_list(artifact.get("policy_comparison_fixed"))
    episodes = as_list(artifact.get("trigger_episodes")) if "trigger_episodes" in artifact else []
    ref = as_dict(artifact.get("recommended_policy"))
    monitor = as_dict(artifact.get("monitor_only_definition"))

    lines = [
        "# Phase T U4 — サーキットブレーカー シミュレーション監査パッチ",
        "",
        "## 要点",
        "",
        f"- **status**: `{artifact.get('status')}`",
        f"- **推奨実装モード**: `{artifact.get('recommended_implementation_mode')}`（自動切替は有効化しない）",
        f"- **シミュレーションエンジン**: `{artifact.get('simulation_engine_version')}`",
        "",
        "設計思想（状態機械・UI/API・閾値事前登録）は採用可能である。",
        "一方、v1 シミュレーションには監査上の欠陥があり、本パッチで正本を修正した。",
        "",
        "## 1. 採用可能な設計部分",
        "",
        "- breaker_state 常時表示の運用状態モデル",
        "- 5状態（NORMAL / WATCH / DEFENSIVE / DEEP / RECOVERY_PENDING）",
        "- 守る方向自動・戻す方向は人間承認",
        "- 原因別退避マップとシャドウ比較",
        "- auto_halt / kill switch との分離",
        "",
        "## 2. v1 シミュレーション欠陥",
        "",
        "- `minimum_observation_count` 未遵守（第1エピソードが ticket_index=1 付近で発火）",
        "- `cooldown` 未実装",
        "- 退避前の標準区間損益が計上されていない",
        "- 全ポリシーで max_drawdown が標準と同一（ポリシー別エクイティ未計算）",
        "- `trigger_episodes`（23件）と `activation_count`（1回）の不整合",
        "- `auto_halt_reference` の帳簿不整合",
        "- `recommended_policy: no_breaker` が表の数値と自己矛盾",
        "",
        "## 3. v2 修正仕様",
        "",
        "- トリガー eligibility / cooldown を厳守",
        "- 発火前=標準、発火後=退避先、復帰=RECOVERY_PENDING→（シミュでは自動承認）→NORMAL",
        "- ポリシー別エクイティカーブで DD 再計算",
        "- エピソード検出とポリシー実行を単一状態機械に統合",
        "- 復帰条件は `shadow_standard` 系で測定（`measured_on` 明記）",
        "- 派生指標に definition / sign_convention を付与",
        "- `hit_z_drift_proxy` へ改名（旧 psi_proxy）",
        "",
        "## 4. 修正後ポリシー比較（ホールドアウト）",
        "",
        "| ポリシー | 発動 | 純利益 | Max DD | 標準DD | 回避損失 | 逸失利益 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in fixed_policies:
        item = as_dict(row)
        if not item.get("available"):
            continue
        lines.append(
            f"| {item.get('policy_key')} | {item.get('activation_count')} | "
            f"{item.get('total_profit_jpy')} | {item.get('max_drawdown')} | "
            f"{item.get('standard_max_drawdown')} | {item.get('avoided_loss_vs_standard_jpy')} | "
            f"{item.get('foregone_gain_vs_standard_jpy')} |"
        )
    lines.extend(
        [
            "",
            "## 5. monitor_only 推奨理由",
            "",
        ]
    )
    for reason in as_list(monitor.get("rationale")):
        lines.append(f"- {reason}")
    lines.extend(
        [
            "",
            "## 6. 復帰条件測定ストリーム",
            "",
            "| id | measured_on |",
            "| --- | --- |",
        ]
    )
    for cond in as_list(artifact.get("recovery_conditions_with_measured_on")):
        c = as_dict(cond)
        lines.append(f"| {c.get('id')} | {c.get('measured_on')} |")
    lines.extend(
        [
            "",
            "## 7. 派生指標定義",
            "",
            "正本 JSON の `metric_definitions` を参照。",
            "",
            "## 8. 自動切替をまだ有効化しない理由",
            "",
        ]
    )
    for lim in as_list(artifact.get("simulation_limitations")):
        lines.append(f"- {lim}")
    lines.extend(
        [
            "",
            "## 9. 次実装フェーズ",
            "",
        ]
    )
    for step in as_list(artifact.get("next_implementation_recommendation")):
        lines.append(f"- {step}")
    lines.extend(
        [
            "",
            "## 10. 再実行",
            "",
            "```bash",
            "uv run task analysis:run-phase-t-u4-circuit-breaker-simulation-audit-patch",
            "```",
            "",
        ]
    )
    _ = episodes, legacy_policies, ref
    return "\n".join(lines)


def _write_ui_spec_patch(path: Path) -> None:
    """UI/API 仕様の型修正パッチを書き出す。"""
    contract = build_ui_api_contract()
    lines = [
        "# Phase T U4 — サーキットブレーカー UI/API 仕様パッチ",
        "",
        "正本: `docs/spec/api-and-data-contract.md` §4.16 · アーカイブ: `docs/history/design/phase_t_u4/phase_t_u4_circuit_breaker_ui_api_spec_20260611.md`",
        "",
        "## 型修正（プレースホルダ廃止）",
        "",
        "| フィールド | 型 |",
        "| --- | --- |",
        "| `breaker_state` | `BreakerState` |",
        "| `state_label_ja` | `string` |",
        "| `severity` | `'info' \\| 'watch' \\| 'defensive' \\| 'deep' \\| 'recovery'` |",
        "| `reason_summary` | `string` |",
        "| `trigger_distance_gauges` | `TriggerDistanceGauge[]` |",
        "| `original_requested_preset` | `PresetKey \\| null` |",
        "| `effective_preset` | `PresetKey \\| 'all_stop' \\| null` |",
        "| `fallback_mode` | `'defensive' \\| 'deep' \\| 'stop' \\| 'none'` |",
        "| `recovery_checklist` | `RecoveryChecklistItem[]`（`measured_on` 必須） |",
        "| `shadow_comparison_summary` | `ShadowComparisonSummary` |",
        "| `manual_override_status` | `ManualOverrideStatus \\| null` |",
        "",
        "## `active_preset` 廃止",
        "",
        "- `active_preset` は廃止する。",
        "- UI ハイライトは `effective_preset` を用いる。",
        "- ユーザー選択の保持は `original_requested_preset` のみ。",
        "",
        "## `RecoveryChecklistItem`",
        "",
        "```typescript",
        "type RecoveryChecklistItem = {",
        "  id: string;",
        "  label: string;",
        "  measured_on: 'shadow_standard' | 'shadow_standard_equity' | 'actual_fallback_stream' | 'model_input_stream';",
        "  threshold: number;",
        "  current?: number;",
        "  met: boolean;",
        "};",
        "```",
        "",
        f"エンドポイント: `{contract.get('endpoint')}`",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def run_circuit_breaker_simulation_audit_patch(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = PATCH_JSON,
    md_path: Path = PATCH_MD,
    ui_spec_path: Path = DEFAULT_UI_SPEC,
    ui_spec_patch_path: Path = UI_SPEC_PATCH,
    legacy_json_path: Path = LEGACY_JSON,
) -> SimulationAuditPatchArtifact:
    """シミュレーション監査パッチを実行する。"""
    holdout_standard, holdout_streams, timeline, race_order, lookups = _collect_holdout_streams(
        oof_path=oof_path,
        params_toml=params_toml,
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

    eligibility_sample: list[dict[str, object]] = []
    for trig in REGISTERED_TRIGGERS_V2:
        for m in timeline[:120]:
            ticket_index = as_int(m.get("ticket_index")) or 0
            elig = evaluate_trigger_eligibility(trig, ticket_index=ticket_index, metrics=m)
            if not elig.get("eligible") and ticket_index <= trig.minimum_observation_count:
                eligibility_sample.append(elig)
                break

    legacy_policies: list[dict[str, object]] = []
    if legacy_json_path.is_file():
        legacy = json.loads(legacy_json_path.read_text(encoding="utf-8"))
        legacy_policies = [as_dict(r) for r in as_list(legacy.get("policy_comparison"))]

    first_start = _first_episode_start(episodes)
    min_obs_ok, min_obs_violations = _episodes_respect_minimum_observation(episodes, timeline)
    monitor_row = next((r for r in policy_rows if r.get("policy_key") == "monitor_only"), {})
    ref_activation = as_int(monitor_row.get("activation_count")) or 0
    auto_halt_ok = _auto_halt_ledger_consistent(policy_rows)

    limitations = [
        "ホールドアウト窓で守備候補を選び、同じ窓で退避先を評価する循環論法リスクがある。",
        "実効発動数が少なく、発動ポリシー比較の標本が不足している可能性がある。",
        "閾値 v2 は monitor_only 蓄積後に本番校正が必要である。",
        "v1 シミュレーション結果はポリシー採用根拠として使用しない。",
    ]

    next_steps = [
        "/api/v2/dashboard/breaker-state の monitor_only 実装",
        "ダッシュボード最上部 breaker_state 常時表示",
        "WATCH 距離ゲージ",
        "復帰チェックリスト UI（measured_on 表示）",
        "シャドウ比較表示",
        "監査ログ",
        "手動解除 UI",
        "feature flag による自動切替 OFF 維持",
        "運用データ蓄積後の自動切替ポリシー再評価",
    ]

    recommended = {
        "policy_key": "monitor_only",
        "label": "monitor_only（自動切替なし）",
        "rationale": limitations,
        "legacy_recommended_policy": "no_breaker",
        "activation_count": ref_activation,
        "episode_count": len(episodes),
    }

    # UI 正本を v2 契約で上書き
    _write_ui_api_spec(ui_spec_path)
    _write_ui_spec_patch(ui_spec_patch_path)

    artifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "adopted_design_pending_simulation_fix",
        "recommended_policy": recommended,
        "recommended_implementation_mode": "monitor_only",
        "simulation_engine_version": SIMULATION_ENGINE_VERSION,
        "simulation_recovery_approval_model": SIMULATION_RECOVERY_APPROVAL_MODEL,
        "threshold_version": THRESHOLD_VERSION_V2,
        "registered_triggers": [t.to_dict() for t in REGISTERED_TRIGGERS_V2],
        "trigger_eligibility_checks": eligibility_sample,
        "state_machine": STATE_MACHINE_SPEC,
        "cause_fallback_map": CAUSE_FALLBACK_MAP,
        "state_transition_log": transition_log,
        "trigger_episodes": episodes,
        "policy_comparison_fixed": policy_rows,
        "policy_comparison_legacy": legacy_policies,
        "metric_definitions": build_metric_definitions(),
        "recovery_conditions_with_measured_on": build_recovery_conditions_with_measured_on(),
        "monitor_only_definition": build_monitor_only_definition(),
        "simulation_limitations": limitations,
        "next_implementation_recommendation": next_steps,
        "legacy_design_path": str(legacy_json_path),
        "ui_api_spec_path": str(ui_spec_path),
        "ui_api_spec_patch_path": str(ui_spec_patch_path),
        "breaker_state_example": build_breaker_state_example(),
        "integrity_checks": {
            "first_episode_start_ticket_index": first_start,
            "minimum_observation_respected": min_obs_ok,
            "minimum_observation_violations": min_obs_violations,
            "activation_count": ref_activation,
            "episode_count": len(episodes),
            "activation_matches_episodes": ref_activation == len(episodes),
            "state_transition_log_length": len(transition_log),
            "auto_halt_ledger_consistent": auto_halt_ok,
        },
        "notes": [
            "設計思想は維持。シミュレーション正本のみ v2 へ更新。",
            (
                f"第1エピソード開始 ticket_index={first_start}。"
                "トリガー別 minimum_observation_count を満たすまで発火しない。"
            ),
            "recommended_policy は monitor_only。自動切替は feature flag OFF。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_audit_patch_markdown(cast(SimulationAuditPatchArtifact, artifact)), encoding="utf-8")
    logger.info(
        "phase_t_u4_circuit_breaker_simulation_audit_patch_done",
        status=artifact.get("status"),
        first_episode_start=first_start,
        activations=ref_activation,
        episodes=len(episodes),
    )
    return cast(SimulationAuditPatchArtifact, artifact)
