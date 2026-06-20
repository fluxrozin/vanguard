#!/usr/bin/env python3
"""P2 レーン — 参考帯/UI ラベル · shadow manifest 試験登録 · PSY-V1-5 出口."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PRESET_PR_REFERENCE_BANDS,
    PRESET_UI_LABELS,
)
from vanguard.analysis.stage1_preset_trial_manifest_export import run_preset_trial_manifest_export

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_preset_p2_lane")
DEFAULT_OUTPUT_JSON = DEFAULT_OUTPUT_ROOT / "stage1_preset_p2_lane_closure.json"
PSY_V1_5_EVIDENCE = "docs/analysis/evidence/stage1_psy_v1_5_level4_gate_review_20260620.md"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P2: 参考帯 · trial manifest · PSY-V1-5 出口")
    parser.add_argument(
        "--manifest-path",
        type=Path,
        default=Path("artifacts/monitoring/stage1_deploy_remediation/stage1_l4_production_manifest.json"),
    )
    parser.add_argument(
        "--p1-closure-json",
        type=Path,
        default=Path("artifacts/monitoring/stage1_preset_p1_lane/stage1_preset_p1_lane_closure.json"),
    )
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--skip-manifest-export", action="store_true")
    return parser.parse_args()


def _reference_bands_snapshot() -> dict[str, list[float]]:
    return {key: [low, high] for key, (low, high) in PRESET_PR_REFERENCE_BANDS.items()}


def _psy_v1_5_gap_table() -> list[dict[str, Any]]:
    """PSY-V1-5 gap table for Tier S level-4 gate review."""
    return [
        {
            "goal": "G-ROI",
            "tier_b_status": "達成",
            "gap": "なし",
            "psy_v1_impact": "純増 0",
            "level4_need": "低",
        },
        {
            "goal": "G-PR",
            "tier_b_status": "達成",
            "gap": "なし",
            "psy_v1_impact": "純増 0",
            "level4_need": "低",
        },
        {
            "goal": "G-CORR",
            "tier_b_status": "達成",
            "gap": "なし",
            "psy_v1_impact": "純増 0",
            "level4_need": "低",
        },
        {
            "goal": "G-YEAR",
            "tier_b_status": "未達",
            "gap": "標準 2026: 97.1%→100% · 別券種 2025: 99.0%→100%",
            "psy_v1_impact": "未改善",
            "level4_need": "中",
        },
        {
            "goal": "参戦 10%",
            "tier_b_status": "未達(shadow)",
            "gap": "v2c shadow 6.3% · L4 hybrid 11.7%",
            "psy_v1_impact": "未改善",
            "level4_need": "preset レーンで対応済",
        },
        {
            "goal": "Tier S hard",
            "tier_b_status": "未達",
            "gap": "L4-WF/L2/L3/Phase4 すべて tier_s 0",
            "psy_v1_impact": "未改善",
            "level4_need": "高(別合議)",
        },
    ]


def _psy_v1_5_council_decision() -> dict[str, Any]:
    """レベル 4 起票可否 — 別合議判定."""
    return {
        "question": "Tier S level 4 (200+ trial) ticket approval",
        "decision": "起票保留",
        "rationale": [
            "psych_v1 純増 0 — PSY-V1-4 で現行維持",
            "参戦 10% は L4 hybrid 試験スロットで別途検証済み",
            "G-YEAR 残ギャップは psych では埋まらない",
            "過去 L4-WF/L3/Phase4 で tier_s 0 — 成功確率低",
        ],
        "conditions_for_reopen": [
            "preset 4 枠の shadow 観測が 1 ラウンド以上完了",
            "G-YEAR スライス改善の具体仮説が合議で可決",
            "200+ trial の工数と停止条件が文書化",
        ],
        "alternative_active": "preset trial slots (steady, l4_participation) observation",
        "production_toml_auto_apply": False,
        "evidence_path": PSY_V1_5_EVIDENCE,
    }


def run_p2_lane(args: argparse.Namespace) -> dict[str, Any]:
    manifest_result: dict[str, Any] | None = None
    if not args.skip_manifest_export:
        manifest_result = run_preset_trial_manifest_export(
            manifest_path=args.manifest_path,
            p1_closure_path=args.p1_closure_json,
        )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": "stage1_preset_p2_lane",
        "preset_reference_bands": _reference_bands_snapshot(),
        "preset_ui_labels": dict(PRESET_UI_LABELS),
        "manifest_export": manifest_result,
        "psy_v1_5": {
            "gap_table": _psy_v1_5_gap_table(),
            "level4_council": _psy_v1_5_council_decision(),
            "wp_status": "closed",
        },
        "p2_done": {
            "reference_bands_extended": "steady" in PRESET_PR_REFERENCE_BANDS
            and "l4_participation" in PRESET_PR_REFERENCE_BANDS,
            "ui_labels_defined": "steady" in PRESET_UI_LABELS,
            "trial_manifest_registered": manifest_result is not None,
            "psy_v1_5_documented": True,
        },
    }

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    artifact["output_json"] = str(args.output_json)
    return artifact


def main() -> None:
    args = _parse_args()
    artifact = run_p2_lane(args)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("P2 レーン失敗", error=str(exc))
        sys.exit(1)
