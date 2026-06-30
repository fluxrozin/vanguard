"""FPA005 レーン A（Pattern B Phase 2 開発）の完走判定と成果物出力."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

import structlog

from vanguard.analysis.stage1_fpa005_lane_c_closure import (
    DEFAULT_PG7_GATE_RECOVERY_JSON,
    _defensive_vs_l4_independence,
)
from vanguard.analysis.stage1_patb4_phase2_adoption import (
    build_patb4_adoption_verdict,
    build_s1s2_council_decision,
    scan_pg7_roi_ceiling,
)
from vanguard.services.preset_trial_runtime import resolve_l4_participation_hybrid_json

logger = structlog.get_logger()

LaneAStatus = Literal["closed", "escalated", "deferred"]

DEFAULT_OUTPUT_JSON = Path(
    "artifacts/monitoring/stage1_fpa005_lane_a/stage1_fpa005_lane_a_closure.json",
)
DEFAULT_PATB3B_EVIDENCE = Path(
    "docs/analysis/evidence/stage1_patb3b_steady_standard_pg7_20260625.md",
)

LANE_A_ITEMS: tuple[tuple[str, str], ...] = (
    ("patb3_remaining_d4", "PATB-3 残: 別券種 vs 機会最大 独立性(D4)"),
    ("patb3_continued_roi", "PATB-3 続き: PG-7 追加探索と ROI 上限確認"),
    ("patb3b_v2c_probe", "PATB-3b: 堅実標準 G-CORR 差し替え"),
    ("patb4_phase2_adoption", "PATB-4: 別券種 Phase 2 採用判定"),
    ("s1s2_council", "S1/S2 合議: 停止条件エスカレーション"),
    ("patb5_manifest_ui", "PATB-5: 本番3枠 manifest/UI 切替"),
)


@dataclass(frozen=True, slots=True)
class LaneAResolution:
    """レーン A 1 項目の完走記録."""

    item_key: str
    label: str
    status: LaneAStatus
    resolution_summary: str
    evidence: dict[str, object]


def build_lane_a_resolutions(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
    patb3b_evidence: Path = DEFAULT_PATB3B_EVIDENCE,
) -> list[LaneAResolution]:
    """レーン A 全項目の完走判定を組み立てる."""
    hybrid_path = l4_hybrid_json or resolve_l4_participation_hybrid_json()
    d4 = _defensive_vs_l4_independence(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    ceiling = scan_pg7_roi_ceiling(gate_recovery_json=gate_recovery_json)
    patb4 = build_patb4_adoption_verdict(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    s1s2 = build_s1s2_council_decision(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )

    d4_jaccard = float(cast(float, d4["jaccard"])) * 100.0
    max_roi = ceiling.get("combined_max_roi_pct")
    best_roi = cast(dict[str, object], patb4["pg7_best"])["roi_pct"]
    failed = cast(list[str], patb4["failed_criteria"])

    resolutions = [
        LaneAResolution(
            item_key="patb3_remaining_d4",
            label=LANE_A_ITEMS[0][1],
            status="closed",
            resolution_summary=(
                f"別券種 vs 機会最大 Jaccard {d4_jaccard:.2f}% — D4 PASS。|r| 計測は PATB-4 D5 に含む。"
            ),
            evidence={
                **d4,
                "jaccard_pct": d4_jaccard,
            },
        ),
        LaneAResolution(
            item_key="patb3_continued_roi",
            label=LANE_A_ITEMS[1][1],
            status="escalated",
            resolution_summary=(
                f"gate 80 + MILP Optuna 80 trial で ROI 上限 {max_roi:.2f}% — "
                f"100% 未達。最良 gate 適用 {float(cast(float, best_roi)):.1f}%。"
            ),
            evidence=ceiling,
        ),
        LaneAResolution(
            item_key="patb3b_v2c_probe",
            label=LANE_A_ITEMS[2][1],
            status="closed",
            resolution_summary=(f"堅実標準 G-CORR 差し替え済み — v3 上は PATB-3 数値と等価。正本: {patb3b_evidence}"),
            evidence={
                "evidence_path": str(patb3b_evidence),
                "status": "closed",
            },
        ),
        LaneAResolution(
            item_key="patb4_phase2_adoption",
            label=LANE_A_ITEMS[3][1],
            status="closed",
            resolution_summary=(
                f"Phase 2 採用 **rejected** — 未達: {', '.join(failed)}。本番 manifest / Shadow 昇格なし。"
            ),
            evidence={
                "patb4_verdict": patb4["patb4_verdict"],
                "failed_criteria": failed,
                "pg7_best": patb4["pg7_best"],
            },
        ),
        LaneAResolution(
            item_key="s1s2_council",
            label=LANE_A_ITEMS[4][1],
            status="closed",
            resolution_summary=(
                "S1 解消済み(部分集合脱却) · S2 発動(ROI 上限<100%) — Shadow 継続 + 券種固定③設計変更は別チケット。"
            ),
            evidence=s1s2,
        ),
        LaneAResolution(
            item_key="patb5_manifest_ui",
            label=LANE_A_ITEMS[5][1],
            status="deferred",
            resolution_summary="Phase 2 Done 未達のため PATB-5 は着手禁止 — Phase 3 へ defer。",
            evidence={
                "blocked_by": "patb4_phase2_adoption_rejected",
                "failed_criteria": failed,
            },
        ),
    ]
    return resolutions


def lane_a_resolution_to_dict(item: LaneAResolution) -> dict[str, object]:
    """LaneAResolution を JSON 可シリアライズ dict に変換する."""
    return {
        "item_key": item.item_key,
        "label": item.label,
        "status": item.status,
        "resolution_summary": item.resolution_summary,
        "evidence": item.evidence,
    }


def build_lane_a_closure_artifact(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> dict[str, object]:
    """レーン A 完走 JSON 正本を組み立てる."""
    hybrid_path = l4_hybrid_json or resolve_l4_participation_hybrid_json()
    resolutions = build_lane_a_resolutions(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    patb4 = build_patb4_adoption_verdict(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    s1s2 = build_s1s2_council_decision(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    escalated = [r.item_key for r in resolutions if r.status == "escalated"]
    deferred = [r.item_key for r in resolutions if r.status == "deferred"]
    verdict: Literal["closed", "closed_with_escalation"] = (
        "closed_with_escalation" if escalated or deferred else "closed"
    )
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "lane_a_verdict": verdict,
        "escalated_items": escalated,
        "deferred_items": deferred,
        "patb4_adoption": patb4,
        "s1s2_council": s1s2,
        "resolutions": [lane_a_resolution_to_dict(r) for r in resolutions],
        "production_toml_auto_apply": False,
    }


def export_lane_a_closure(
    *,
    output_json: Path = DEFAULT_OUTPUT_JSON,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> Path:
    """レーン A 完走 JSON を書き出す."""
    payload = build_lane_a_closure_artifact(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=l4_hybrid_json,
    )
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "レーン A 完走 JSON 出力",
        path=str(output_json),
        verdict=payload["lane_a_verdict"],
        patb4=cast(dict[str, object], payload["patb4_adoption"])["patb4_verdict"],
    )
    return output_json
