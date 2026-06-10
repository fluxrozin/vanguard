"""Phase T U3 — 標準・積極・勝負プリセット再設計の起票 (棚上げ)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_str

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u3_remaining_preset_redesign_entry"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u3_entry_v1"

U0_JSON = Path("artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json")
U0_MD = Path("docs/analysis/evidence/phase_t_u0_three_model_full_comparison_202501_202602.md")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u3_remaining_preset_redesign_entry_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u3_remaining_preset_redesign_entry_20260610.md")

PRESET_KEYS = ("standard", "aggressive", "gamble")


class RemainingPresetEntryArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    evaluation_set: str
    race_count: int
    u_lane_context: dict[str, str]
    preset_assessment: list[dict[str, object]]
    reopen_triggers: list[str]
    shelved_presets: list[str]
    notes: list[str]
    next_actions: list[str]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"prerequisite json missing: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _best_roi_by_preset(u0: dict[str, object]) -> dict[str, dict[str, object]]:
    """U0 正本から各プリセットの最高 ROI モデルを返す."""
    preset_metrics = as_dict(u0.get("preset_metrics"))
    full = as_dict(preset_metrics.get("full_202501_202602"))
    key_map = {"standard": "standard", "aggressive": "aggressive", "gamble": "gamble"}
    result: dict[str, dict[str, object]] = {}
    for preset, json_key in key_map.items():
        by_model: dict[str, float] = {}
        for model_key, metrics in full.items():
            row = as_dict(metrics)
            roi = as_float(row.get(json_key))
            if roi is not None:
                by_model[str(model_key)] = roi
        if not by_model:
            continue
        best_model = max(by_model, key=lambda k: by_model[k])
        result[preset] = {
            "best_model": best_model,
            "best_roi_pct": round(by_model[best_model] * 100, 2),
        }
    return result


def build_remaining_preset_entry_artifact(*, u0_json: Path = U0_JSON) -> RemainingPresetEntryArtifact:
    """標準・積極・勝負の再設計起票 artifact を構築する."""
    u0 = _load_json(u0_json)
    eval_sets = as_dict(u0.get("evaluation_sets"))
    full = as_dict(eval_sets.get("full_202501_202602"))
    best = _best_roi_by_preset(u0)

    assessments: list[dict[str, object]] = [
        {
            "preset_key": "standard",
            "ui_label": "標準",
            "best_model": best.get("standard", {}).get("best_model", "v2e_baseline"),
            "best_roi_pct": best.get("standard", {}).get("best_roi_pct"),
            "priority": "low",
            "lane_status": "maintain_baseline",
            "rationale": "U0 正本で v2e が 172% 前後と強く、U1/U2 再設計の緊急度より低い。",
        },
        {
            "preset_key": "aggressive",
            "ui_label": "積極",
            "best_model": best.get("aggressive", {}).get("best_model", "v2e_baseline"),
            "best_roi_pct": best.get("aggressive", {}).get("best_roi_pct"),
            "priority": "optional",
            "lane_status": "shelved_on_demand",
            "rationale": "ROI 102〜104% で黒字圏。参戦最大化の v3 設計は O1/O2 済み。L3-L4 追加 ablation は任意。",
        },
        {
            "preset_key": "gamble",
            "ui_label": "勝負",
            "best_model": best.get("gamble", {}).get("best_model", "v2e_baseline"),
            "best_roi_pct": best.get("gamble", {}).get("best_roi_pct"),
            "priority": "optional",
            "lane_status": "shelved_on_demand",
            "rationale": "ROI 134〜142% と強い。v2 aggressive 移行済み。再設計より live 監視・L1 切替時の再判定が主。",
        },
    ]

    return RemainingPresetEntryArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        experiment_id=EXPERIMENT_ID,
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        status="shelved_on_demand",
        evaluation_set="full_202501_202602",
        race_count=as_int(full.get("race_count"), 4013),
        u_lane_context={
            "u0_complete": str(U0_JSON),
            "u1_conservative_v1_applied": "2026-06-10",
            "u2_diversified_v1_applied": "2026-06-10",
            "closure_lane": "phase_t_u_lane_closure",
        },
        preset_assessment=assessments,
        reopen_triggers=[
            "standard_roi_sustained_below_120pct_in_live",
            "aggressive_purchase_rate_or_roi_degrades_vs_u0_baseline",
            "gamble_s04_margin_turns_negative_in_live",
            "l1_model_promoted_to_v2e_or_new_candidate",
            "operator_requests_preset_tuning_session",
        ],
        shelved_presets=["aggressive", "gamble"],
        notes=[
            "U0 で保守・分散が主問題だったため U1/U2 を優先完走した。",
            "標準は維持。積極・勝負は U0 正本 BT が黒字のため即時 ablation は不要。",
            "本起票は execution-backlog P1 任意項の証跡である。",
        ],
        next_actions=[
            "分散 v1 accumulate 監視を優先 (U2 monitor)",
            "L1 切替時は standard/aggressive/gamble の S04 を再確認",
            "再設計再開時は U0 正本 4013 レース窓を踏襲",
        ],
    )


def render_remaining_preset_entry_markdown(artifact: RemainingPresetEntryArtifact) -> str:
    """U3 起票 evidence Markdown."""
    rows = artifact.get("preset_assessment", [])
    table_lines = "\n".join(
        f"| {as_str(as_dict(row).get('ui_label'))} | "
        f"`{as_str(as_dict(row).get('preset_key'))}` | "
        f"**{as_dict(row).get('best_roi_pct')}%** | "
        f"`{as_str(as_dict(row).get('best_model'))}` | "
        f"**{as_str(as_dict(row).get('priority'))}** | "
        f"`{as_str(as_dict(row).get('lane_status'))}` |"
        for row in rows
    )
    trigger_lines = "\n".join(f"- {t}" for t in artifact.get("reopen_triggers", []))
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))
    next_lines = "\n".join(f"- {a}" for a in artifact.get("next_actions", []))

    return f"""# Phase T U3 — 標準・積極・勝負プリセット再設計起票

## 要点

- **この文書の目的**: U1/U2 完走後に残る 3 プリセットの扱いを記録する。
- **読者が取る判断**: 即時 ablation は不要。必要になったら再起票する。
- **結論**: **shelved_on_demand** — 積極・勝負は棚上げ、標準は維持。

- generated_at: `{artifact.get("generated_at")}`
- status: **`{artifact.get("status")}`**
- evaluation_set: **`{artifact.get("evaluation_set")}`** · race_count: **{artifact.get("race_count")}**

## 1. U0 正本に基づく評価

| UI ラベル | preset_key | 最高 ROI | モデル | 優先度 | レーン |
| --- | --- | ---: | --- | --- | --- |
{table_lines}

## 2. 再起票トリガー

{trigger_lines}

## 3. 棚上げ対象

- **{", ".join(f"`{p}`" for p in artifact.get("shelved_presets", []))}**

## 4. U レーン文脈

| 項目 | 値 |
| --- | --- |
| U0 正本 | `{as_dict(artifact.get("u_lane_context")).get("u0_complete")}` |
| U1 保守 v1 | `{as_dict(artifact.get("u_lane_context")).get("u1_conservative_v1_applied")}` |
| U2 分散 v1 | `{as_dict(artifact.get("u_lane_context")).get("u2_diversified_v1_applied")}` |

## Next

{note_lines}

{next_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_u3_remaining_preset_redesign_entry(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    u0_json: Path = U0_JSON,
) -> RemainingPresetEntryArtifact:
    """U3 起票 evidence を生成して保存する."""
    artifact = build_remaining_preset_entry_artifact(u0_json=u0_json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_remaining_preset_entry_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_u3_remaining_preset_redesign_entry_complete",
        status=artifact.get("status"),
        json_path=str(json_path),
    )
    return artifact
