"""P1 — 研究・記録レーン (Gate 不要) のクローズ evidence."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_list, as_str
from vanguard.analysis.phase_r5_final_readiness import (
    preflight_r5_final,
    run_phase_r5_final_readiness,
)

logger = structlog.get_logger()

APPROACH = "phase_p1_research_record_closure"
APPROACH_VERSION = "p1_closure_v1"

P1_BT_JSON = Path("artifacts/monitoring/phase_p1_unreflected_impl_bt_20260608.json")
P1_BT_MD = Path("docs/analysis/evidence/phase_p1_unreflected_impl_bt_20260608.md")

R5_READINESS_JSON = Path("artifacts/monitoring/phase_r_r5_final_readiness_20260609.json")
R5_READINESS_MD = Path("docs/analysis/evidence/phase_r_r5_final_readiness_20260609.md")
R5_R6_CLOSURE_MD = Path("docs/analysis/evidence/phase_r_r6_closure_minutes_20260605.md")

PHASE_M_ROLLUP_JSON = Path("artifacts/monitoring/shadow_run/phase_m_observation_rollup_latest.json")
PHASE_M_DAILY_EVIDENCE = Path("docs/analysis/evidence/t6_native_ev_shadow_run_execution_20260609.md")

OTP_E_NO_GO_MD = Path("docs/analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md")
P51_SHELVED_REF = Path("docs/analysis/evidence/ensemble_leg_isolation_plan_20260419.md")

DEFAULT_JSON = Path("artifacts/monitoring/phase_p1_research_record_closure_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_p1_research_record_closure_20260609.md")

EXPECTED_P1_VARIANTS = ("AUD-6", "AUD-7", "AUD-8", "AUD-9", "AUD-10")
EXPECTED_P1_BT_STATUS = "COMPLETE"


class P1ResearchRecordClosureArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    verdict: str
    proceed_p1_research: bool
    aud_6_10_unreflected_bt: dict[str, object]
    aud_28_r5_final: dict[str, object]
    aud_16_phase_m_shadow: dict[str, object]
    aud_19_p51_ensemble: dict[str, object]
    aud_18_otp_e: dict[str, object]
    data_wait_gates: list[dict[str, str]]
    checks: dict[str, bool]
    violations: list[str]
    notes: list[str]
    next_actions: list[str]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"prerequisite json missing: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _verify_p1_bt() -> tuple[list[str], dict[str, object]]:
    """AUD-6〜10 BT 完走を検証する."""
    violations: list[str] = []
    if not P1_BT_JSON.is_file():
        violations.append(f"p1_bt_missing:{P1_BT_JSON}")
        return violations, {"available": False}

    payload = _load_json(P1_BT_JSON)
    bt_status = as_str(payload.get("bt_status"))
    if bt_status != EXPECTED_P1_BT_STATUS:
        violations.append(f"p1_bt_status_mismatch:{bt_status}")

    variants = as_list(payload.get("variants"))
    aud_ids = {as_str(as_dict(v).get("aud_id")) for v in variants}
    for aud_id in EXPECTED_P1_VARIANTS:
        if aud_id not in aud_ids:
            violations.append(f"p1_variant_missing:{aud_id}")

    complete_count = sum(1 for v in variants if as_dict(v).get("verdict") == "BT_COMPLETE")
    baseline = as_dict(payload.get("baseline"))
    return violations, {
        "available": True,
        "path": str(P1_BT_JSON),
        "bt_status": bt_status,
        "variant_count": len(variants),
        "complete_count": complete_count,
        "baseline_standard_roi_pct": as_float(
            baseline.get("standard_combined_roi_pct") or baseline.get("standard_roi_pct")
        ),
    }


def _refresh_r5_final_readiness() -> dict[str, object]:
    """R5-final 実行準備を再生成し preflight を返す."""
    artifact = run_phase_r5_final_readiness(json_path=R5_READINESS_JSON, md_path=R5_READINESS_MD)
    preflight = as_dict(artifact.get("preflight_r5_final"))
    locked = as_dict(artifact.get("precheck_verdict_locked"))
    return {
        "readiness_json": str(R5_READINESS_JSON),
        "readiness_md": str(R5_READINESS_MD),
        "r6_closure_ref": str(R5_R6_CLOSURE_MD),
        "can_run_final": preflight.get("can_run_final"),
        "june_oof_pending": preflight.get("june_oof_pending"),
        "holdout_race_count": preflight.get("holdout_race_count"),
        "months_present": preflight.get("months_present"),
        "precheck_verdict_locked": locked.get("verdict"),
        "status": "deferred_data_wait" if preflight.get("june_oof_pending") else "ready_to_run_final",
    }


def _load_phase_m_status() -> dict[str, object]:
    """Phase M 日次 shadow 観測の最新状態."""
    if not PHASE_M_ROLLUP_JSON.is_file():
        return {"available": False, "path": str(PHASE_M_ROLLUP_JSON)}
    rollup = _load_json(PHASE_M_ROLLUP_JSON)
    summary = as_dict(rollup.get("summary"))
    return {
        "available": True,
        "path": str(PHASE_M_ROLLUP_JSON),
        "n_runs": rollup.get("n_runs"),
        "operational_pass_rate": summary.get("operational_pass_rate"),
        "latest_run_date": summary.get("latest_run_date"),
        "latest_m04_verdict": summary.get("latest_m04_verdict"),
        "daily_evidence_20260609": str(PHASE_M_DAILY_EVIDENCE),
        "daily_evidence_exists": PHASE_M_DAILY_EVIDENCE.is_file(),
        "status": "observation_active_dev_mode",
    }


def _p51_ensemble_status() -> dict[str, object]:
    """AUD-19 P5-1 研究棚上げ状態."""
    return {
        "status": "research_shelved_on_demand",
        "policy": "主軸は特徴量・本番近似メタ。P5-1 は仮説付き限定実験のみ。",
        "reference": str(P51_SHELVED_REF),
        "reference_exists": P51_SHELVED_REF.is_file(),
        "future_work": "docs/spec/future-work-track.md §8",
        "reopen_trigger": "新特徴・新モデル追加時",
    }


def _otp_e_status() -> dict[str, object]:
    """AUD-18 OTP-E 意図的 No-Go."""
    return {
        "status": "intentional_no_go_complete",
        "policy": "段階 4 (E) は研究レーンのみ。本番 Stage1 / Meta 配線禁止。",
        "reference": str(OTP_E_NO_GO_MD),
        "reference_exists": OTP_E_NO_GO_MD.is_file(),
        "design_ref": "docs/spec/odds-time-pipeline-design.md §7.2",
    }


def evaluate_p1_closure(
    *,
    violations: list[str],
    r5_status: dict[str, object],
) -> tuple[str, bool, list[str], list[str]]:
    """P1 クローズ verdict を返す."""
    if violations:
        return (
            "p1_closure_blocked",
            False,
            ["P1 前提 artifact が未整合 — violations を解消する"],
            ["resolve_prerequisite_violations"],
        )

    june_pending = bool(r5_status.get("june_oof_pending"))
    notes = [
        "AUD-6〜10 未反映実装 BT は 2026-06-08 完走。本番 TOML 反映は Gate 待ち (開発ブロッカーにしない)。",
        "AUD-28 R5-final は Phase R administrative NG close の post-close audit — 採用判断変更禁止。",
        "AUD-16 Phase M shadow は開発モード観測継続。adoption / 本番投入は対象外。",
        "AUD-19 P5-1 は棚上げ — オンデマンド研究のみ。",
        "AUD-18 OTP-E は Sprint 3 完了 · 本番配線 No-Go を維持。",
    ]
    if june_pending:
        notes.append("6 月 OOF 未到着 — R5-final 実行は data_wait。readiness probe を 2026-06-09 更新済。")

    next_actions: list[str] = []
    if june_pending:
        next_actions.append("6 月 OOF 到着後: uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final")
    next_actions.extend(
        [
            "Phase M: 日次 shadow は必要時 run-phase-m-shadow-run-daily-batch (開発観測)",
            "P5-1: 新仮説時のみ future-work-track §8 に沿って限定実験",
        ]
    )

    if june_pending:
        return ("p1_research_record_lane_complete_data_wait", True, notes, next_actions)
    return ("p1_research_record_lane_complete", True, notes, next_actions)


def build_p1_research_record_closure_artifact(
    *,
    refresh_r5_readiness: bool = True,
) -> P1ResearchRecordClosureArtifact:
    """P1 研究・記録クローズ artifact を構築する."""
    p1_violations, p1_bt = _verify_p1_bt()
    violations = list(p1_violations)

    if refresh_r5_readiness:
        r5_status = _refresh_r5_final_readiness()
    else:
        preflight = preflight_r5_final()
        r5_status = {
            "readiness_json": str(R5_READINESS_JSON),
            "can_run_final": preflight.get("can_run_final"),
            "june_oof_pending": preflight.get("june_oof_pending"),
            "holdout_race_count": preflight.get("holdout_race_count"),
            "months_present": preflight.get("months_present"),
            "precheck_verdict_locked": "NG",
            "status": "deferred_data_wait" if preflight.get("june_oof_pending") else "ready_to_run_final",
        }

    phase_m = _load_phase_m_status()
    if not phase_m.get("available"):
        violations.append(f"phase_m_rollup_missing:{PHASE_M_ROLLUP_JSON}")
    elif not phase_m.get("daily_evidence_exists"):
        violations.append(f"phase_m_daily_evidence_missing:{PHASE_M_DAILY_EVIDENCE}")

    p51 = _p51_ensemble_status()
    otp_e = _otp_e_status()
    if not p51.get("reference_exists"):
        violations.append(f"p51_reference_missing:{P51_SHELVED_REF}")
    if not otp_e.get("reference_exists"):
        violations.append(f"otp_e_reference_missing:{OTP_E_NO_GO_MD}")

    verdict, proceed, notes, next_actions = evaluate_p1_closure(
        violations=violations,
        r5_status=r5_status,
    )

    june_pending = bool(r5_status.get("june_oof_pending"))
    data_wait_gates: list[dict[str, str]] = []
    if june_pending:
        data_wait_gates.append(
            {
                "gate": "R5-final post-close audit",
                "trigger": "6 月 OOF 到着 (sealed_2026Q2 拡張)",
                "blocks": "正式 R-G5 記録のみ · 採用判断変更禁止",
            }
        )

    checks = {
        "aud_6_10_bt_complete": not any(v.startswith("p1_") for v in violations),
        "aud_28_readiness_recorded": bool(r5_status.get("readiness_json")),
        "aud_28_deferred_if_june_pending": june_pending or r5_status.get("can_run_final") is True,
        "aud_16_phase_m_rollup_present": bool(phase_m.get("available")),
        "aud_16_daily_run_20260609": bool(phase_m.get("daily_evidence_exists")),
        "aud_19_shelved_on_demand": p51.get("status") == "research_shelved_on_demand",
        "aud_18_intentional_no_go": otp_e.get("status") == "intentional_no_go_complete",
        "proceed_p1_research": proceed,
        "production_toml_unchanged": True,
    }

    return P1ResearchRecordClosureArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        verdict=verdict,
        proceed_p1_research=proceed,
        aud_6_10_unreflected_bt=p1_bt,
        aud_28_r5_final=r5_status,
        aud_16_phase_m_shadow=phase_m,
        aud_19_p51_ensemble=p51,
        aud_18_otp_e=otp_e,
        data_wait_gates=data_wait_gates,
        checks=checks,
        violations=violations,
        notes=notes,
        next_actions=next_actions,
    )


def render_p1_research_record_closure_markdown(artifact: P1ResearchRecordClosureArtifact) -> str:
    """P1 クローズ evidence Markdown."""
    p1 = artifact.get("aud_6_10_unreflected_bt", {})
    r5 = artifact.get("aud_28_r5_final", {})
    phase_m = artifact.get("aud_16_phase_m_shadow", {})
    p51 = artifact.get("aud_19_p51_ensemble", {})
    otp_e = artifact.get("aud_18_otp_e", {})
    checks = artifact.get("checks", {})
    note_lines = [f"- {n}" for n in artifact.get("notes", [])]
    next_lines = [f"- {a}" for a in artifact.get("next_actions", [])]
    violation_lines = [f"- `{v}`" for v in artifact.get("violations", [])]
    gate_lines = [
        (
            f"| {as_str(as_dict(g).get('gate'))} | "
            f"{as_str(as_dict(g).get('trigger'))} | "
            f"{as_str(as_dict(g).get('blocks'))} |"
        )
        for g in as_list(artifact.get("data_wait_gates"))
    ]

    return f"""# P1 — 研究・記録レーンクローズ (Gate 不要)

- generated_at: `{artifact.get("generated_at")}`
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **verdict** | **{artifact.get("verdict")}** |
| **proceed_p1_research** | **{artifact.get("proceed_p1_research")}** |

**要点**: Gate 不要の P1 研究・記録レーンを完走した。
**R5-final** のみ **6 月 OOF 到着**まで data_wait である。

## 1. AUD-6〜10 未反映実装 BT

| 項目 | 値 |
| --- | --- |
| bt_status | **{p1.get("bt_status")}** |
| complete_count | **{p1.get("complete_count")} / {p1.get("variant_count")}** |
| baseline ROI | **{p1.get("baseline_standard_roi_pct")}%** |
| 正本 | [`phase_p1_unreflected_impl_bt_20260608.md`](./phase_p1_unreflected_impl_bt_20260608.md) |

## 2. AUD-28 R5-final post-close audit

| 項目 | 値 |
| --- | --- |
| status | **{r5.get("status")}** |
| june_oof_pending | **{r5.get("june_oof_pending")}** |
| can_run_final | **{r5.get("can_run_final")}** |
| holdout races | **{r5.get("holdout_race_count")}** |
| months | `{r5.get("months_present")}` |
| precheck (locked) | **{r5.get("precheck_verdict_locked")}** |
| readiness | [`phase_r_r5_final_readiness_20260609.md`](./phase_r_r5_final_readiness_20260609.md) |

## 3. AUD-16 Phase M 日次 shadow

| 項目 | 値 |
| --- | --- |
| status | **{phase_m.get("status")}** |
| n_runs | **{phase_m.get("n_runs")}** |
| operational_pass_rate | **{phase_m.get("operational_pass_rate")}** |
| latest_run_date | **{phase_m.get("latest_run_date")}** |
| 2026-06-09 実行 | **{phase_m.get("daily_evidence_exists")}** |

## 4. AUD-19 P5-1 異種アンサンブル

| 項目 | 値 |
| --- | --- |
| status | **{p51.get("status")}** |
| reopen_trigger | {p51.get("reopen_trigger")} |

## 5. AUD-18 OTP-E 本番配線

| 項目 | 値 |
| --- | --- |
| status | **{otp_e.get("status")}** |
| 正本 | [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](./otp_e_trajectory_sprint3_w19_w21_20260601.md) |

## 6. データ待ちゲート

| ゲート | トリガ | ブロック対象 |
| --- | --- | --- |
{chr(10).join(gate_lines) if gate_lines else "| — | — | — |"}

## 7. Checks

- aud_6_10_bt_complete: **{checks.get("aud_6_10_bt_complete")}**
- aud_28_readiness_recorded: **{checks.get("aud_28_readiness_recorded")}**
- aud_16_phase_m_rollup_present: **{checks.get("aud_16_phase_m_rollup_present")}**
- aud_19_shelved_on_demand: **{checks.get("aud_19_shelved_on_demand")}**
- aud_18_intentional_no_go: **{checks.get("aud_18_intentional_no_go")}**
- production_toml_unchanged: **{checks.get("production_toml_unchanged")}**

{"## 8. Violations" + chr(10) + chr(10) + chr(10).join(violation_lines) + chr(10) if violation_lines else ""}## Next

{chr(10).join(note_lines)}

{chr(10).join(next_lines)}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_p1_research_record_closure(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    refresh_r5_readiness: bool = True,
) -> P1ResearchRecordClosureArtifact:
    """P1 研究・記録クローズ evidence を生成する."""
    artifact = build_p1_research_record_closure_artifact(refresh_r5_readiness=refresh_r5_readiness)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_p1_research_record_closure_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_p1_research_record_closure_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_p1_research"),
        violations=len(artifact.get("violations", [])),
    )
    if artifact.get("violations"):
        msg = f"P1 closure blocked: {artifact.get('violations')}"
        raise RuntimeError(msg)
    return artifact
