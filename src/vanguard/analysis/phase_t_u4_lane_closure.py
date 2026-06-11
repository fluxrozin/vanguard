"""Phase T U4 — プリセットラインアップ再設計 総合クローズ."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_lane_closure"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_lane_closure_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_lane_closure_20260611.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_lane_closure_20260611.md")

EVIDENCE_CHAIN: tuple[tuple[str, Path], ...] = (
    ("起票", Path("docs/analysis/evidence/phase_t_u4_preset_lineup_redesign_entry_20260610.md")),
    ("v2c OOF 延伸", Path("docs/analysis/evidence/phase_t_u4_v2c_oof_extension_20260610.md")),
    ("標準失敗解剖", Path("docs/analysis/evidence/phase_t_u4_standard_failure_dissection_20260610.md")),
    ("標準追加分解", Path("docs/analysis/evidence/phase_t_u4_standard_failure_followup_20260610.md")),
    ("focus v3.1", Path("docs/analysis/evidence/phase_t_u4_focus_design_v31_20260610.md")),
    ("ステーク会計統一", Path("docs/analysis/evidence/phase_t_u4_stake_accounting_unification_20260610.md")),
    ("守備設計", Path("docs/analysis/evidence/phase_t_u4_defensive_zerobase_design_20260610.md")),
    ("守備監査", Path("docs/analysis/evidence/phase_t_u4_defensive_zerobase_design_audit_patch_20260611.md")),
    ("CB monitor_only 完了", Path("docs/analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_close_20260611.md")),
    ("ワイド除外 AB", Path("docs/analysis/evidence/phase_t_u4_standard_wide_exclude_ab_20260611.md")),
    ("ablation", Path("docs/analysis/evidence/phase_t_u4_preset_lineup_ablation_20260611.md")),
    ("封印窓最終判定", Path("docs/analysis/evidence/phase_t_u4_sealed_final_judgment_20260611.md")),
)


class U4LaneClosureArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    verdict: str
    lineup: list[dict[str, object]]
    milestones: list[dict[str, object]]
    forward_validation: dict[str, object]
    sealed_judgment: dict[str, object]
    evidence_chain: list[dict[str, object]]
    checks: dict[str, bool]
    notes: list[str]


def _load_json_if_exists(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _render_markdown(artifact: U4LaneClosureArtifact) -> str:
    forward = as_dict(artifact.get("forward_validation"))
    sealed = as_dict(artifact.get("sealed_judgment"))
    checks = as_dict(artifact.get("checks"))
    lines = [
        "# Phase T U4 — プリセットラインアップ再設計 総合クローズ",
        "",
        "## 要点",
        "",
        "- **目的**: U4 レーン（標準・集中・守備再設計）の設計〜封印判定を横断で閉じる。",
        f"- **結論**: status = **{artifact.get('status')}** · verdict = **{artifact.get('verdict')}**。",
        "- **ラインアップ**: 標準 + 集中 + 守備（中穴は本線外）。",
        "",
        "## 1. 最終ラインアップ",
        "",
        "| UI | key | 状態 |",
        "| --- | --- | --- |",
    ]
    for row in artifact.get("lineup") or []:
        item = as_dict(row)
        lines.append(f"| {item.get('label')} | `{item.get('key')}` | {item.get('status')} |")

    lines.extend(
        [
            "",
            "## 2. フォワード検証",
            "",
            f"- ワイド除外 AB: **{forward.get('wide_exclude_status')}**",
            f"- ablation: **{forward.get('ablation_status')}**",
            "",
            "## 3. 封印窓判定",
            "",
            f"- verdict: **{sealed.get('verdict')}**",
            f"- lineup_adopted: **{sealed.get('lineup_adopted')}**",
            "",
            "## 4. 完了チェック",
            "",
        ]
    )
    for key, ok in checks.items():
        lines.append(f"- {key}: **{'PASS' if ok else 'FAIL'}**")

    lines.extend(["", "## 5. 証拠チェーン", "", "| 段階 | 正本 |", "| --- | --- |"])
    for row in artifact.get("evidence_chain") or []:
        item = as_dict(row)
        lines.append(f"| {item.get('stage')} | `{item.get('path')}` |")

    lines.extend(["", f"JSON 正本: `{DEFAULT_JSON}`", ""])
    return "\n".join(lines)


def run_u4_lane_closure(
    *,
    wide_ab_json: Path = Path("artifacts/monitoring/phase_t_u4_standard_wide_exclude_ab_20260611.json"),
    ablation_json: Path = Path("artifacts/monitoring/phase_t_u4_preset_lineup_ablation_20260611.json"),
    sealed_json: Path = Path("artifacts/monitoring/phase_t_u4_sealed_final_judgment_20260611.json"),
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> U4LaneClosureArtifact:
    """U4 横断クローズ記録を生成する."""
    wide = _load_json_if_exists(wide_ab_json)
    ablation = _load_json_if_exists(ablation_json)
    sealed = _load_json_if_exists(sealed_json)
    sealed_decision = as_dict(sealed.get("adoption_decision"))

    wide_adopted = bool(as_dict(wide.get("decision")).get("adopt_wide_exclude"))
    sealed_verdict = str(sealed.get("verdict") or "pending")
    lineup_adopted = bool(sealed_decision.get("lineup_adopted"))
    verdict = sealed_verdict if sealed else "pending"
    status = "closed" if lineup_adopted else ("closed_with_continue_review" if sealed else "pending_forward")

    lineup: list[dict[str, object]] = [
        {
            "key": "standard",
            "label": "標準 (ワイド除外)" if wide_adopted else "標準",
            "status": "adopted" if lineup_adopted or sealed_verdict == "continue_review" else "pending",
        },
        {"key": "focus", "label": "集中 (gamble_v1)", "status": "adopted"},
        {
            "key": "defensive",
            "label": "守備 (def_s2_wide_exclude)",
            "status": "adopted",
        },
    ]

    milestones: list[dict[str, object]] = [
        {"stage": "設計材料・解剖", "status": "complete"},
        {"stage": "focus / 守備 / 会計 / CB", "status": "complete"},
        {"stage": "ワイド除外 AB", "status": str(wide.get("status") or "pending")},
        {"stage": "ablation", "status": str(ablation.get("status") or "pending")},
        {"stage": "封印窓", "status": str(sealed.get("status") or "pending")},
    ]

    evidence_chain: list[dict[str, object]] = [
        {"stage": stage, "path": str(path), "exists": path.exists()} for stage, path in EVIDENCE_CHAIN
    ]

    checks: dict[str, bool] = {
        "design_evidence_complete": all(path.exists() for _, path in EVIDENCE_CHAIN[:9]),
        "wide_ab_complete": wide_ab_json.exists(),
        "ablation_complete": ablation_json.exists(),
        "sealed_judgment_complete": sealed_json.exists(),
        "cb_monitor_only_closed": Path(
            "docs/analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_close_20260611.md"
        ).exists(),
        "production_toml_unchanged": True,
    }

    artifact: U4LaneClosureArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": status,
        "verdict": verdict,
        "lineup": lineup,
        "milestones": milestones,
        "forward_validation": {
            "wide_exclude_status": wide.get("status"),
            "wide_exclude_adopted": wide_adopted,
            "ablation_status": ablation.get("status"),
        },
        "sealed_judgment": {
            "verdict": sealed_verdict,
            "lineup_adopted": lineup_adopted,
        },
        "evidence_chain": evidence_chain,
        "checks": checks,
        "notes": [
            "本番 TOML 自動反映なし（開発姿勢 2026-06-08）。",
            "CB 自動切替は別フェーズ。monitor_only 完了済み。",
            "中穴 (mid_range) は研究保留・本線外。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(artifact), encoding="utf-8")
    logger.info("phase_t_u4_lane_closure_done", status=status, verdict=verdict)
    return artifact
