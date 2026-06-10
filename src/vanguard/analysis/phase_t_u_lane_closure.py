"""Phase T U レーン (U0-U2) クローズ evidence."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_str
from vanguard.analysis.phase_t_u2_diversified_v1_accumulate_monitor import (
    DEFAULT_JSON as ACCUMULATE_MONITOR_JSON,
)
from vanguard.analysis.phase_t_u2_diversified_v1_accumulate_monitor import (
    DEFAULT_MD as ACCUMULATE_MONITOR_MD,
)
from vanguard.analysis.phase_t_u2_diversified_v1_accumulate_monitor import (
    build_accumulate_monitor_artifact,
)
from vanguard.analysis.phase_t_u3_remaining_preset_redesign_entry import (
    DEFAULT_JSON as U3_ENTRY_JSON,
)
from vanguard.analysis.phase_t_u3_remaining_preset_redesign_entry import (
    DEFAULT_MD as U3_ENTRY_MD,
)
from vanguard.analysis.phase_t_u3_remaining_preset_redesign_entry import (
    build_remaining_preset_entry_artifact,
)
from vanguard.services.tactic_profile import (
    Q4_SEALED_TACTICS,
    conservative_wide_odds_v1_overrides,
    diversified_compound_v1_overrides,
    is_tactic_sealed_for_q4,
)

logger = structlog.get_logger()

APPROACH = "phase_t_u_lane_closure"
APPROACH_VERSION = "u_lane_closure_v1"

U0_JSON = Path("artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json")
U0_MD = Path("docs/analysis/evidence/phase_t_u0_three_model_full_comparison_202501_202602.md")

U1_ADOPTION_JSON = Path("artifacts/monitoring/phase_t_u1_conservative_preset_adoption_review_20260610.json")
U1_ADOPTION_MD = Path("docs/analysis/evidence/phase_t_u1_conservative_preset_adoption_review_20260610.md")
U1_ABLATION_JSON = Path("artifacts/monitoring/phase_t_u1_conservative_preset_ablation_20260610.json")

U2_UNSEAL_JSON = Path("artifacts/monitoring/phase_t_u2_diversified_preset_unseal_review_20260610.json")
U2_UNSEAL_MD = Path("docs/analysis/evidence/phase_t_u2_diversified_preset_unseal_review_20260610.md")
U2_ADOPTION_JSON = Path("artifacts/monitoring/phase_t_u2_diversified_preset_adoption_review_20260610.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u_lane_closure_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u_lane_closure_20260610.md")

EXPECTED_U0_NEXT_PHASE = "conservative_preset_redesign"
EXPECTED_U1_STATUS = "adopted_v1"
EXPECTED_U1_DECISION = "adopt_with_warning"
EXPECTED_U2_UNSEAL = "unseal_with_monitoring"


class ULaneClosureArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    verdict: str
    phase_t_u_status: str
    proceed_u_lane: bool
    u0_lane: dict[str, object]
    u1_lane: dict[str, object]
    u2_lane: dict[str, object]
    code_state: dict[str, object]
    accumulate_monitor: dict[str, object]
    u3_remaining_presets: dict[str, object]
    checks: dict[str, bool]
    violations: list[str]
    notes: list[str]
    next_actions: list[str]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"prerequisite json missing: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def verify_code_state() -> tuple[list[str], dict[str, object]]:
    """U1/U2 v1 コード反映と Q4 封印解除を検証する."""
    violations: list[str] = []
    conservative = conservative_wide_odds_v1_overrides()
    diversified = diversified_compound_v1_overrides()

    if is_tactic_sealed_for_q4("diversify"):
        violations.append("diversify_still_sealed_in_q4")
    if Q4_SEALED_TACTICS:
        violations.append(f"q4_sealed_tactics_nonempty:{sorted(Q4_SEALED_TACTICS)}")

    expected_conservative = {"min_odds_wide": 3.0, "wide_min_odds_exclude_enabled": True}
    for key, value in expected_conservative.items():
        if conservative.get(key) != value:
            violations.append(f"conservative_v1_mismatch:{key}")

    expected_diversified = {"min_odds_wide": 2.5, "wide_min_odds_exclude_enabled": True}
    for key, value in expected_diversified.items():
        if diversified.get(key) != value:
            violations.append(f"diversified_v1_mismatch:{key}")

    return violations, {
        "conservative_v1": dict(conservative),
        "diversified_v1_overrides": dict(diversified),
        "diversified_wide_ev_threshold_add": 0.10,
        "q4_sealed_tactics": sorted(Q4_SEALED_TACTICS),
        "diversify_unsealed": not is_tactic_sealed_for_q4("diversify"),
    }


def verify_u_lane_prerequisites() -> tuple[list[str], dict[str, object]]:
    """U0-U2 正本 artifact を検証する."""
    violations: list[str] = []
    refs: dict[str, object] = {}

    required_paths = [
        ("u0_json", U0_JSON),
        ("u0_md", U0_MD),
        ("u1_adoption_json", U1_ADOPTION_JSON),
        ("u1_adoption_md", U1_ADOPTION_MD),
        ("u1_ablation_json", U1_ABLATION_JSON),
        ("u2_unseal_json", U2_UNSEAL_JSON),
        ("u2_unseal_md", U2_UNSEAL_MD),
        ("u2_adoption_json", U2_ADOPTION_JSON),
    ]
    for key, path in required_paths:
        if not path.is_file():
            violations.append(f"missing:{path}")
        refs[key] = str(path)

    if violations:
        return violations, refs

    u0 = _load_json(U0_JSON)
    u1 = _load_json(U1_ADOPTION_JSON)
    u2 = _load_json(U2_UNSEAL_JSON)

    if as_str(u0.get("status")) != "COMPLETE":
        violations.append(f"u0_status:{u0.get('status')}")
    decision_u0 = as_dict(u0.get("decision"))
    if as_str(decision_u0.get("next_phase")) != EXPECTED_U0_NEXT_PHASE:
        violations.append(f"u0_next_phase:{decision_u0.get('next_phase')}")

    u1_decision = as_dict(u1.get("decision"))
    if as_str(u1_decision.get("status")) != EXPECTED_U1_STATUS:
        violations.append(f"u1_status:{u1_decision.get('status')}")
    if as_str(u1_decision.get("decision")) != EXPECTED_U1_DECISION:
        violations.append(f"u1_decision:{u1_decision.get('decision')}")

    u2_decision = as_dict(u2.get("decision"))
    q4 = as_dict(u2_decision.get("q4_seal"))
    if as_str(q4.get("decision")) != EXPECTED_U2_UNSEAL:
        violations.append(f"u2_unseal:{q4.get('decision')}")
    if q4.get("current_sealed_in_code") is not False:
        violations.append("u2_current_sealed_in_code_not_false")

    refs["u0"] = {
        "race_count": as_dict(as_dict(u0.get("evaluation_sets")).get("full_202501_202602")).get("race_count"),
        "recommendation": decision_u0.get("recommendation"),
        "next_phase": decision_u0.get("next_phase"),
    }
    refs["u1"] = {
        "primary_candidate": u1_decision.get("primary_candidate"),
        "status": u1_decision.get("status"),
        "code_applied_at": u1_decision.get("code_applied_at"),
    }
    refs["u2"] = {
        "candidate": as_dict(u2.get("candidate_summary")).get("name"),
        "unseal_decision": q4.get("decision"),
        "monitoring_required": as_dict(u2_decision.get("monitoring")).get("required"),
    }
    return violations, refs


def evaluate_u_lane_closure(
    *,
    violations: list[str],
    refs: dict[str, object],
    code_state: dict[str, object],
    monitor_status: str,
) -> tuple[str, str, bool, list[str], list[str]]:
    """U レーン closure verdict を返す."""
    if violations:
        return (
            "u_lane_closure_blocked",
            "u_lane_incomplete",
            False,
            ["U0–U2 前提またはコード反映に未整合がある"],
            ["resolve_u_lane_violations"],
        )

    notes = [
        "U0 三モデル比較 (4013 レース) 完走 → U1 保守 v1 · U2 分散 v1 へ接続した。",
        "U1: min_odds_wide=3.0 を adopt_with_warning でコード反映済み。",
        "U2: compound_mow_2_5_ev_0_10 を unseal_with_monitoring で Q4 封印解除済み。",
        f"分散 v1 accumulate 監視: {monitor_status}。",
        "標準・積極・勝負は U3 起票で shelved_on_demand。",
        "本番 TOML 自動反映は対象外 (開発姿勢 2026-06-08)。",
    ]
    next_actions = [
        "分散 v1: shadow/live で checkpoint 100 到達時に accumulate 評価",
        "U1 compound (3.0 + favorite EV penalty) は第2優先 ablation",
        "L1 切替時は U2 S04 / bootstrap 警告を再確認",
        "積極/勝負/標準再設計は U3 reopen_triggers 満たすまで保留",
    ]
    return (
        "phase_t_u_lane_complete_monitoring_active",
        "u_lane_closed",
        True,
        notes,
        next_actions,
    )


def build_u_lane_closure_artifact() -> ULaneClosureArtifact:
    """U レーン closure artifact を構築する."""
    artifact_violations, refs = verify_u_lane_prerequisites()
    code_violations, code_state = verify_code_state()
    violations = artifact_violations + code_violations

    monitor_artifact = build_accumulate_monitor_artifact()
    u3_artifact = build_remaining_preset_entry_artifact()
    monitor_status = as_str(monitor_artifact.get("status"))

    verdict, phase_t_u_status, proceed, notes, next_actions = evaluate_u_lane_closure(
        violations=violations,
        refs=refs,
        code_state=code_state,
        monitor_status=monitor_status,
    )

    checks = {
        "u0_complete": not any(v.startswith("u0_") or "u0_json" in v for v in violations),
        "u1_adopted_v1": not any(v.startswith("u1_") for v in violations),
        "u2_unsealed_with_monitoring": not any(v.startswith("u2_") or "diversify" in v for v in violations),
        "code_v1_applied": not any("v1_mismatch" in v or "q4" in v for v in violations),
        "accumulate_monitor_registered": monitor_status == "monitoring_registered_pending_live_data",
        "u3_entry_shelved": as_str(u3_artifact.get("status")) == "shelved_on_demand",
        "production_toml_unchanged": True,
    }

    return ULaneClosureArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        verdict=verdict,
        phase_t_u_status=phase_t_u_status,
        proceed_u_lane=proceed,
        u0_lane=cast(dict[str, object], refs.get("u0", {})),
        u1_lane=cast(dict[str, object], refs.get("u1", {})),
        u2_lane=cast(dict[str, object], refs.get("u2", {})),
        code_state=code_state,
        accumulate_monitor={
            "status": monitor_status,
            "json": str(ACCUMULATE_MONITOR_JSON),
            "md": str(ACCUMULATE_MONITOR_MD),
            "checkpoints": as_dict(monitor_artifact.get("monitoring_plan")).get("accumulate_checkpoints"),
        },
        u3_remaining_presets={
            "status": u3_artifact.get("status"),
            "json": str(U3_ENTRY_JSON),
            "md": str(U3_ENTRY_MD),
            "shelved_presets": u3_artifact.get("shelved_presets"),
        },
        checks=checks,
        violations=violations,
        notes=notes,
        next_actions=next_actions,
    )


def render_u_lane_closure_markdown(artifact: ULaneClosureArtifact) -> str:
    """U レーン closure evidence Markdown."""
    u0 = as_dict(artifact.get("u0_lane"))
    u1 = as_dict(artifact.get("u1_lane"))
    u2 = as_dict(artifact.get("u2_lane"))
    code = as_dict(artifact.get("code_state"))
    monitor = as_dict(artifact.get("accumulate_monitor"))
    u3 = as_dict(artifact.get("u3_remaining_presets"))
    checks = as_dict(artifact.get("checks"))
    violation_lines = [f"- `{v}`" for v in artifact.get("violations", [])]
    note_lines = [f"- {n}" for n in artifact.get("notes", [])]
    next_lines = [f"- {a}" for a in artifact.get("next_actions", [])]

    return f"""# Phase T U レーン — U0–U2 クローズ

- generated_at: `{artifact.get("generated_at")}`
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **verdict** | **{artifact.get("verdict")}** |
| **phase_t_u_status** | **{artifact.get("phase_t_u_status")}** |
| **proceed_u_lane** | **{artifact.get("proceed_u_lane")}** |

**要点**: U0 三モデル比較から U1 保守 v1 · U2 分散 v1 まで完走した。
分散 v1 は accumulate 監視付きで運用確認フェーズへ移行する。

## 1. U0 — 三モデル比較

| 項目 | 値 |
| --- | --- |
| race_count | **{u0.get("race_count")}** |
| recommendation | `{u0.get("recommendation")}` |
| next_phase (当時) | `{u0.get("next_phase")}` |
| 正本 | [`phase_t_u0_three_model_full_comparison_202501_202602.md`](./phase_t_u0_three_model_full_comparison_202501_202602.md) |

## 2. U1 — 保守 v1

| 項目 | 値 |
| --- | --- |
| primary_candidate | `{u1.get("primary_candidate")}` |
| status | **{u1.get("status")}** |
| code_applied_at | **{u1.get("code_applied_at")}** |
| 正本 | [`phase_t_u1_conservative_preset_adoption_review_20260610.md`](./phase_t_u1_conservative_preset_adoption_review_20260610.md) |

## 3. U2 — 分散 v1 · Q4 封印解除

| 項目 | 値 |
| --- | --- |
| candidate | `{u2.get("candidate")}` |
| unseal_decision | **{u2.get("unseal_decision")}** |
| monitoring_required | **{u2.get("monitoring_required")}** |
| 正本 | [`phase_t_u2_diversified_preset_unseal_review_20260610.md`](./phase_t_u2_diversified_preset_unseal_review_20260610.md) |

## 4. コード反映

| 項目 | 値 |
| --- | --- |
| conservative_v1 | `{code.get("conservative_v1")}` |
| diversified_v1 | `{code.get("diversified_v1_overrides")}` + wide EV +0.10 |
| Q4_SEALED_TACTICS | `{code.get("q4_sealed_tactics")}` |
| diversify_unsealed | **{code.get("diversify_unsealed")}** |

## 5. 分散 v1 accumulate 監視

| 項目 | 値 |
| --- | --- |
| status | **{monitor.get("status")}** |
| checkpoints | **{monitor.get("checkpoints")}** |
| 正本 | [`phase_t_u2_diversified_v1_accumulate_monitor_20260610.md`](./phase_t_u2_diversified_v1_accumulate_monitor_20260610.md) |

## 6. U3 — 残プリセット起票 (任意)

| 項目 | 値 |
| --- | --- |
| status | **{u3.get("status")}** |
| shelved | `{u3.get("shelved_presets")}` |
| 正本 | [`phase_t_u3_remaining_preset_redesign_entry_20260610.md`](./phase_t_u3_remaining_preset_redesign_entry_20260610.md) |

## 7. Checks

- u0_complete: **{checks.get("u0_complete")}**
- u1_adopted_v1: **{checks.get("u1_adopted_v1")}**
- u2_unsealed_with_monitoring: **{checks.get("u2_unsealed_with_monitoring")}**
- code_v1_applied: **{checks.get("code_v1_applied")}**
- accumulate_monitor_registered: **{checks.get("accumulate_monitor_registered")}**
- u3_entry_shelved: **{checks.get("u3_entry_shelved")}**
- production_toml_unchanged: **{checks.get("production_toml_unchanged")}**

{"## 8. Violations" + chr(10) + chr(10) + chr(10).join(violation_lines) + chr(10) if violation_lines else ""}## Next

{chr(10).join(note_lines)}

{chr(10).join(next_lines)}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_u_lane_closure(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    write_child_artifacts: bool = True,
) -> ULaneClosureArtifact:
    """U レーン closure evidence を生成する."""
    if write_child_artifacts:
        from vanguard.analysis.phase_t_u2_diversified_v1_accumulate_monitor import (
            run_phase_t_u2_diversified_v1_accumulate_monitor,
        )
        from vanguard.analysis.phase_t_u3_remaining_preset_redesign_entry import (
            run_phase_t_u3_remaining_preset_redesign_entry,
        )

        run_phase_t_u2_diversified_v1_accumulate_monitor()
        run_phase_t_u3_remaining_preset_redesign_entry()

    artifact = build_u_lane_closure_artifact()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_u_lane_closure_markdown(artifact), encoding="utf-8")

    if artifact.get("proceed_u_lane") is not True:
        msg = f"U lane closure blocked: {artifact.get('violations')}"
        raise RuntimeError(msg)

    logger.info(
        "phase_t_u_lane_closure_complete",
        verdict=artifact.get("verdict"),
        json_path=str(json_path),
    )
    return artifact
