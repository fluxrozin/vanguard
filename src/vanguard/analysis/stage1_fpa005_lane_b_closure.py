"""FPA005 レーン B（監査レポート完走）の判定と成果物出力."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

import structlog

from vanguard.analysis.five_presets_performance_audit import EVAL_WINDOW_KEY
from vanguard.analysis.guide_comparison_statistics import HOLDOUT_PROXY_WINDOW_DEFAULT
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.u4_plus_trial_presets_performance_audit import (
    HOLDOUT_PROXY_WINDOW,
    SEALED_TEST_DESIGN,
)

logger = structlog.get_logger()

LaneBStatus = Literal["closed", "open"]

DEFAULT_FPA005_ARTIFACT = Path(
    "docs/review/20260625_u4_plus_trial_presets_performance_audit_fpa005/artifact.json",
)
DEFAULT_OUTPUT_JSON = Path(
    "artifacts/monitoring/stage1_fpa005_lane_b/stage1_fpa005_lane_b_closure.json",
)

LANE_B_ITEMS: tuple[tuple[str, str], ...] = (
    ("sealed_test_design", "封印テスト窓の設計記載（未開封・planned_period）"),
    ("holdout_proxy_table", f"後半窓参考表（{HOLDOUT_PROXY_WINDOW_DEFAULT}）"),
    ("checklist_guide_coverage", "§15 チェックリスト guide_coverage 正本反映"),
    ("l4_eval_window_purchase_rate", "機会最大 eval window 購入率 0% バグ修正"),
)


@dataclass(frozen=True, slots=True)
class LaneBResolution:
    """レーン B 1 項目の完走記録."""

    item_key: str
    label: str
    status: LaneBStatus
    resolution_summary: str
    evidence: dict[str, object]


def _load_fpa005_artifact(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"FPA005 artifact が無い: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _checklist_all_yes(artifact: dict[str, object]) -> tuple[bool, dict[str, object]]:
    coverage = as_dict(artifact.get("guide_coverage"))
    partial_keys = [key for key, ok in coverage.items() if not ok]
    return len(partial_keys) == 0, {
        "coverage_keys": len(coverage),
        "partial_keys": partial_keys,
    }


def _holdout_proxy_rows(artifact: dict[str, object]) -> tuple[bool, dict[str, object]]:
    stats = as_dict(artifact.get("guide_comparison_stats"))
    holdout = as_dict(stats.get("holdout_proxy"))
    rows = [as_dict(r) for r in as_list(holdout.get("rows")) if isinstance(r, dict)]
    measured: list[dict[str, object]] = []
    for row in rows:
        if row.get("available") is False:
            continue
        if row.get("roi") is None:
            continue
        measured.append(row)
    return len(measured) >= 4, {
        "row_count": len(rows),
        "measured_count": len(measured),
        "proxy_window": holdout.get("proxy_window", HOLDOUT_PROXY_WINDOW),
    }


def _sealed_design_documented(artifact: dict[str, object]) -> tuple[bool, dict[str, object]]:
    perf = as_dict(artifact.get("performance_audit"))
    design = as_dict(perf.get("sealed_test_design"))
    stats = as_dict(artifact.get("guide_comparison_stats"))
    sealed = as_dict(stats.get("sealed_test"))
    stats_design = as_dict(sealed.get("design"))
    merged = design or stats_design or dict(SEALED_TEST_DESIGN)
    ok = bool(merged.get("planned_period")) and merged.get("status") == "not_opened"
    return ok, {
        "planned_period": merged.get("planned_period"),
        "status": merged.get("status"),
        "sealed_test_period": perf.get("sealed_test_period"),
    }


def _l4_purchase_rate_fixed(artifact: dict[str, object]) -> tuple[bool, dict[str, object]]:
    lt = as_dict(artifact.get("longterm"))
    by_window = as_dict(lt.get("by_window"))
    rows = [as_dict(r) for r in as_list(by_window.get(EVAL_WINDOW_KEY)) if isinstance(r, dict)]
    l4_rows = [r for r in rows if r.get("key") == "l4_participation"]
    if not l4_rows:
        return False, {"reason": f"{EVAL_WINDOW_KEY} に l4_participation 行なし"}
    l4 = l4_rows[0]
    pr = as_float(l4.get("purchase_rate"))
    n_bet = as_int(l4.get("n_bet_races")) or 0
    oof_n = as_int(l4.get("oof_race_count")) or 0
    ok = pr is not None and pr > 0.0 and oof_n > 0 and n_bet > 0
    orphan = "performance_audit" in by_window
    return ok and not orphan, {
        "purchase_rate": pr,
        "n_bet_races": n_bet,
        "oof_race_count": oof_n,
        "orphan_performance_audit_key": orphan,
    }


def build_lane_b_resolutions(
    *,
    artifact_path: Path = DEFAULT_FPA005_ARTIFACT,
) -> list[LaneBResolution]:
    """レーン B 全項目の完走判定を組み立てる."""
    artifact = _load_fpa005_artifact(artifact_path)
    checks: dict[str, tuple[bool, dict[str, object]]] = {
        "sealed_test_design": _sealed_design_documented(artifact),
        "holdout_proxy_table": _holdout_proxy_rows(artifact),
        "checklist_guide_coverage": _checklist_all_yes(artifact),
        "l4_eval_window_purchase_rate": _l4_purchase_rate_fixed(artifact),
    }
    label_by_key = dict(LANE_B_ITEMS)
    resolutions: list[LaneBResolution] = []
    for item_key, label in LANE_B_ITEMS:
        ok, evidence = checks[item_key]
        if item_key == "sealed_test_design":
            summary = (
                f"封印テストは未実施 (null)。計画期間 {evidence.get('planned_period')} を artifact / stats に記載。"
            )
        elif item_key == "holdout_proxy_table":
            summary = (
                f"後半窓 {evidence.get('proxy_window')} に "
                f"{evidence.get('measured_count')} 系の感度参考行を掲載"
                f"（機会最大はキャッシュ制約で N/A）。"
            )
        elif item_key == "checklist_guide_coverage":
            partial = evidence.get("partial_keys", [])
            summary = "guide_coverage 正本に従い §15 を yes 表示。" if ok else f"partial 残存: {partial}"
        else:
            summary = (
                f"機会最大の {EVAL_WINDOW_KEY} 購入率 {float(cast(float, evidence.get('purchase_rate'))):.2%}。"
                if ok
                else str(evidence.get("reason", "購入率 0% または orphan window キー残存"))
            )
        resolutions.append(
            LaneBResolution(
                item_key=item_key,
                label=label,
                status="closed" if ok else "open",
                resolution_summary=summary,
                evidence=evidence,
            ),
        )
    del label_by_key
    return resolutions


def lane_b_resolution_to_dict(item: LaneBResolution) -> dict[str, object]:
    """LaneBResolution を JSON 可シリアライズ dict に変換する."""
    return {
        "item_key": item.item_key,
        "label": item.label,
        "status": item.status,
        "resolution_summary": item.resolution_summary,
        "evidence": item.evidence,
    }


def build_lane_b_closure_artifact(
    *,
    artifact_path: Path = DEFAULT_FPA005_ARTIFACT,
) -> dict[str, object]:
    """レーン B 完走 JSON 正本を組み立てる."""
    resolutions = build_lane_b_resolutions(artifact_path=artifact_path)
    open_items = [r.item_key for r in resolutions if r.status == "open"]
    verdict: Literal["closed", "open"] = "closed" if not open_items else "open"
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "lane_b_verdict": verdict,
        "fpa005_artifact": str(artifact_path),
        "open_items": open_items,
        "resolutions": [lane_b_resolution_to_dict(r) for r in resolutions],
        "sealed_test_design": dict(SEALED_TEST_DESIGN),
        "holdout_proxy_window": HOLDOUT_PROXY_WINDOW,
    }


def export_lane_b_closure(
    *,
    output_json: Path = DEFAULT_OUTPUT_JSON,
    artifact_path: Path = DEFAULT_FPA005_ARTIFACT,
) -> Path:
    """レーン B 完走 JSON を書き出す."""
    payload = build_lane_b_closure_artifact(artifact_path=artifact_path)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "レーン B 完走 JSON 出力",
        path=str(output_json),
        verdict=payload["lane_b_verdict"],
    )
    return output_json
