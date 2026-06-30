"""FPA005 レーン C（系別改善課題）の完走判定と成果物出力."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.guide_comparison_statistics import bet_overlap_metrics
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    apply_preset_postpurchase_gate,
)
from vanguard.analysis.stage1_preset_trial_observation import (
    _collect_l4_hybrid_gated_standard,
    _ticket_keys,
)
from vanguard.services.preset_trial_runtime import resolve_l4_participation_hybrid_json

logger = structlog.get_logger()

LaneCStatus = Literal["closed", "escalated"]

DEFAULT_PG7_GATE_RECOVERY_JSON = Path(
    "artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_gate_recovery.json",
)
DEFAULT_OUTPUT_JSON = Path(
    "artifacts/monitoring/stage1_fpa005_lane_c/stage1_fpa005_lane_c_closure.json",
)

# FPA005 初版 review（旧収集経路）の参照値
FPA005_BASELINE: dict[str, dict[str, float | str]] = {
    "standard": {
        "label": "標準",
        "purchase_rate_pct": 4.98,
        "roi_pct": 248.16,
        "opportunity_capture_pct": 58.5,
        "issue": "購入率5%未満・利益捕捉70%未満（旧 standard_aggressive 経路）",
    },
    "defensive": {
        "label": "守備",
        "purchase_rate_pct": 3.49,
        "roi_pct": 248.93,
        "opportunity_loss_pct": 93.2,
        "issue": "購入率極低・機会損失93%（旧 remediation なし経路）",
    },
    "focus": {
        "label": "集中",
        "purchase_rate_pct": 7.72,
        "roi_pct": 205.17,
        "jaccard_vs_standard_pct": 60.2,
        "issue": "標準と買い目重複60%（Pattern B で降格予定）",
    },
    "steady": {
        "label": "堅実",
        "purchase_rate_pct": 6.31,
        "roi_pct": 234.85,
        "jaccard_vs_standard_pct": 99.2,
        "issue": "標準と実質同一（標準へ昇格済み）",
    },
    "l4_participation": {
        "label": "参戦(L4)",
        "purchase_rate_pct": 11.71,
        "roi_pct": 92.30,
        "issue": "回収100%未満・低EV帯で大損（旧 gate #21）",
    },
}


@dataclass(frozen=True, slots=True)
class LaneCResolution:
    """レーン C 1 項目の完走記録."""

    preset_key: str
    label: str
    status: LaneCStatus
    fpa005_issue: str
    resolution_summary: str
    resolved_metrics: dict[str, float | int | str | None]
    next_lane: str | None


def _load_pg7_defensive_gated_frame(gate_recovery_json: Path) -> pd.DataFrame:
    """PATB-3 PG-7 gate #77 適用後の別券種購入行を返す."""
    if not gate_recovery_json.is_file():
        msg = f"PG-7 gate recovery JSON が無い: {gate_recovery_json}"
        raise FileNotFoundError(msg)
    payload = cast(dict[str, Any], json.loads(gate_recovery_json.read_text(encoding="utf-8")))
    best_trial = cast(dict[str, Any], payload["best_trial"])
    gate_cfg = PresetGateConfig.from_dict(cast(dict[str, Any], best_trial["defensive_gate_config"]))
    cache_paths = cast(dict[str, str], payload["cache_paths"])
    defensive_csv = Path(cache_paths["defensive"])
    if not defensive_csv.is_file():
        msg = f"別券種 decouple cache が無い: {defensive_csv}"
        raise FileNotFoundError(msg)
    raw = pd.read_csv(defensive_csv)
    return apply_preset_postpurchase_gate(raw, gate_cfg)


def _defensive_vs_l4_independence(
    *,
    gate_recovery_json: Path,
    l4_hybrid_json: Path,
) -> dict[str, object]:
    """別券種 PG-7 vs 機会最大 gate #79 の独立性を計測する."""
    defensive_gated = _load_pg7_defensive_gated_frame(gate_recovery_json)
    l4_gated = _collect_l4_hybrid_gated_standard(l4_hybrid_json=l4_hybrid_json)
    overlap = bet_overlap_metrics(_ticket_keys(defensive_gated), _ticket_keys(l4_gated))
    jaccard = float(cast(float, overlap["jaccard"]))
    return {
        **overlap,
        "phase2_d4_pass": jaccard < 0.40,
        "threshold_jaccard_lt": 0.40,
    }


def build_lane_c_resolutions(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> list[LaneCResolution]:
    """レーン C 全項目の完走判定を組み立てる."""
    hybrid_path = l4_hybrid_json or resolve_l4_participation_hybrid_json()
    pg7_payload = cast(
        dict[str, Any],
        json.loads(gate_recovery_json.read_text(encoding="utf-8")),
    )
    pg7_best = cast(dict[str, Any], pg7_payload["best_trial"])
    pg7_metrics = cast(dict[str, Any], pg7_best["defensive_metrics"])
    pg7_pr = float(pg7_metrics["purchase_rate"]) * 100.0
    pg7_roi = float(pg7_metrics["overall_recovery_rate_pct"])
    defensive_l4 = _defensive_vs_l4_independence(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )

    manifest_block = cast(
        dict[str, Any],
        json.loads(
            Path("artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json").read_text(
                encoding="utf-8",
            ),
        )["trial_presets"]["l4_participation"],
    )
    l4_metrics = cast(dict[str, Any], manifest_block["metrics"])
    l4_pr = float(l4_metrics["purchase_rate"]) * 100.0
    l4_roi = float(l4_metrics["roi_pct"])
    steady_metrics = cast(
        dict[str, Any],
        json.loads(
            Path("artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json").read_text(
                encoding="utf-8",
            ),
        )["presets"]["standard"]["metrics"],
    )
    std_pr = float(steady_metrics["purchase_rate"]) * 100.0
    std_roi = float(steady_metrics["roi_pct"])

    return [
        LaneCResolution(
            preset_key="standard",
            label="標準",
            status="closed",
            fpa005_issue=str(FPA005_BASELINE["standard"]["issue"]),
            resolution_summary=(
                "Pattern B: 標準を堅実 steady_trial_v1 に固定。"
                "監査収集も堅実経路へ差し替え（購入率6.31%・参考帯6-8%内）。"
            ),
            resolved_metrics={
                "purchase_rate_pct": std_pr,
                "roi_pct": std_roi,
                "reference_band": "6-8%",
                "band_status": "in_band" if 6.0 <= std_pr <= 8.0 else "out_of_band",
            },
            next_lane=None,
        ),
        LaneCResolution(
            preset_key="steady",
            label="堅実",
            status="closed",
            fpa005_issue=str(FPA005_BASELINE["steady"]["issue"]),
            resolution_summary="presets.standard へ昇格済み。試験スロットは BT 凍結再現のみ。",
            resolved_metrics={
                "purchase_rate_pct": std_pr,
                "roi_pct": std_roi,
                "merged_to": "presets.standard",
            },
            next_lane=None,
        ),
        LaneCResolution(
            preset_key="l4_participation",
            label="機会最大",
            status="closed",
            fpa005_issue=str(FPA005_BASELINE["l4_participation"]["issue"]),
            resolution_summary=(
                "PATB-1 gate #79 で ROI 101.4%・購入率11.27%。監査は manifest hybrid 正本を参照するよう修正。"
            ),
            resolved_metrics={
                "purchase_rate_pct": l4_pr,
                "roi_pct": l4_roi,
                "gate7d_trial": int(manifest_block["gate7d_trial_number"]),
                "reference_band": "10-14%",
            },
            next_lane="PATB-1PR 棄却 · PR-TUNE 副候補維持",
        ),
        LaneCResolution(
            preset_key="focus",
            label="集中",
            status="closed",
            fpa005_issue=str(FPA005_BASELINE["focus"]["issue"]),
            resolution_summary=(
                "Pattern B PATB-5 で本番3枠から外す設計。"
                "現状は監査・後方互換 API のみ。独立性問題は UI 降格で解消予定。"
            ),
            resolved_metrics={
                "purchase_rate_pct": float(FPA005_BASELINE["focus"]["purchase_rate_pct"]),
                "roi_pct": float(FPA005_BASELINE["focus"]["roi_pct"]),
                "jaccard_vs_standard_pct": float(FPA005_BASELINE["focus"]["jaccard_vs_standard_pct"]),
                "demotion_phase": "PATB-5",
            },
            next_lane="PATB-5 manifest/UI 切替",
        ),
        LaneCResolution(
            preset_key="defensive",
            label="守備",
            status="escalated",
            fpa005_issue=str(FPA005_BASELINE["defensive"]["issue"]),
            resolution_summary=(
                "PATB-3 PG-7 で購入率10.7%・独立性2.5%を達成。"
                "ROI 87%のため Phase 2 Done 未達 — PATB-4/S2 へエスカレーション。"
            ),
            resolved_metrics={
                "fpa005_legacy_purchase_rate_pct": float(FPA005_BASELINE["defensive"]["purchase_rate_pct"]),
                "pg7_purchase_rate_pct": pg7_pr,
                "pg7_roi_pct": pg7_roi,
                "pg7_gate_trial": int(pg7_best.get("trial_number", pg7_best.get("number", 0))),
                "vs_l4_jaccard": float(cast(float, defensive_l4["jaccard"])),
                "phase2_d4_pass": bool(defensive_l4["phase2_d4_pass"]),
                "purchase_rate_lane_c": "closed",
                "roi_lane_c": "escalated",
            },
            next_lane="PATB-4 · PG-7 ROI 追加探索 or S1/S2 合議",
        ),
    ]


def lane_c_resolution_to_dict(item: LaneCResolution) -> dict[str, object]:
    """LaneCResolution を JSON 可シリアライズ dict に変換する."""
    return {
        "preset_key": item.preset_key,
        "label": item.label,
        "status": item.status,
        "fpa005_issue": item.fpa005_issue,
        "resolution_summary": item.resolution_summary,
        "resolved_metrics": item.resolved_metrics,
        "next_lane": item.next_lane,
    }


def build_lane_c_closure_artifact(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> dict[str, object]:
    """レーン C 完走 JSON 正本を組み立てる."""
    hybrid_path = l4_hybrid_json or resolve_l4_participation_hybrid_json()
    resolutions = build_lane_c_resolutions(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    defensive_l4 = _defensive_vs_l4_independence(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    all_closed = all(r.status == "closed" for r in resolutions)
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "stage1_fpa005_lane_c_closure",
        "fpa005_review_id": "20260625_u4_plus_trial_presets_performance_audit_fpa005",
        "lane_c_verdict": "closed_with_escalation" if not all_closed else "closed",
        "defensive_vs_l4_independence": defensive_l4,
        "resolutions": [lane_c_resolution_to_dict(r) for r in resolutions],
        "audit_fixes": [
            "u4_plus_trial: standard → steady_trial_v1 収集",
            "u4_plus_trial: l4_participation → manifest hybrid_json (gate #79)",
        ],
        "next_actions": [item.next_lane for item in resolutions if item.next_lane is not None],
    }


def export_lane_c_closure(
    *,
    output_json: Path = DEFAULT_OUTPUT_JSON,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> Path:
    """レーン C 完走 JSON を書き出す."""
    artifact = build_lane_c_closure_artifact(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=l4_hybrid_json,
    )
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    logger.info("lane_c_closure_exported", path=str(output_json), verdict=artifact["lane_c_verdict"])
    return output_json
