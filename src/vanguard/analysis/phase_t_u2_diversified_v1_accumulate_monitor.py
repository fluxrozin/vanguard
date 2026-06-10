"""Phase T U2 — 分散 v1 accumulate 監視 baseline の登録."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list, as_str
from vanguard.analysis.phase_t_u2_diversified_preset_unseal_review import (
    ACCUMULATE_CHECKPOINTS,
    ACCUMULATE_FINAL_TARGET,
    CANDIDATE_ID,
    CANDIDATE_PARAMS,
    MONITORING_ALERTS,
    REQUIRED_MONITORING_METRICS,
)
from vanguard.analysis.phase_t_u2_diversified_preset_unseal_review import (
    DEFAULT_JSON as UNSEAL_JSON,
)

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u2_diversified_v1_accumulate_monitor"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u2_monitor_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u2_diversified_v1_accumulate_monitor_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u2_diversified_v1_accumulate_monitor_20260610.md")


class AccumulateMonitorArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    preset_key: str
    candidate_id: str
    candidate_params: dict[str, float]
    evaluation_set: str
    bt_baseline: dict[str, object]
    monitoring_plan: dict[str, object]
    live_state: dict[str, object]
    checkpoints: list[dict[str, object]]
    unseal_review_ref: str
    notes: list[str]
    next_actions: list[str]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"prerequisite json missing: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def build_accumulate_monitor_artifact(
    *,
    unseal_json: Path = UNSEAL_JSON,
) -> AccumulateMonitorArtifact:
    """分散 v1 の accumulate 監視 baseline を構築する."""
    unseal = _load_json(unseal_json)
    candidate = as_dict(unseal.get("candidate_summary"))

    bt_baseline = {
        "roi_pct": as_float(candidate.get("roi_pct")),
        "net_profit_jpy": as_int(candidate.get("net_profit_jpy")),
        "purchase_rate": as_float(candidate.get("purchase_rate")),
        "n_bet_races": as_int(candidate.get("n_bet_races")),
        "max_drawdown": as_float(candidate.get("max_drawdown")),
        "monthly_positive_rate": as_float(candidate.get("monthly_positive_rate")),
        "s04_purchased_roi_pct": as_float(
            as_dict(as_dict(unseal.get("adoption_review_evidence")).get("s04")).get("purchased_roi_pct")
        ),
        "s04_skipped_virtual_roi_pct": as_float(
            as_dict(as_dict(unseal.get("adoption_review_evidence")).get("s04")).get("skipped_virtual_roi_pct")
        ),
        "standard_profit_correlation": as_float(
            as_dict(as_dict(unseal.get("adoption_review_evidence")).get("standard_overlap")).get(
                "correlation_candidate"
            )
        ),
        "ten_to_twenty_band_roi_pct": as_float(
            as_dict(as_dict(unseal.get("adoption_review_evidence")).get("ten_to_twenty_band")).get("candidate_roi_pct")
        ),
    }

    checkpoints = [
        {
            "purchase_races_target": target,
            "status": "pending",
            "evaluated_at": None,
            "live_roi_pct": None,
            "alert_triggered": None,
        }
        for target in ACCUMULATE_CHECKPOINTS
    ]
    checkpoints.append(
        {
            "purchase_races_target": ACCUMULATE_FINAL_TARGET,
            "status": "pending_final",
            "evaluated_at": None,
            "live_roi_pct": None,
            "alert_triggered": None,
        }
    )

    return AccumulateMonitorArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        experiment_id=EXPERIMENT_ID,
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        status="monitoring_registered_pending_live_data",
        preset_key="diversify",
        candidate_id=CANDIDATE_ID,
        candidate_params=dict(CANDIDATE_PARAMS),
        evaluation_set=as_str(unseal.get("evaluation_set"), default="full_202501_202602"),
        bt_baseline=cast(dict[str, object], bt_baseline),
        monitoring_plan={
            "required": True,
            "metrics": list(REQUIRED_MONITORING_METRICS),
            "alert_conditions": list(MONITORING_ALERTS),
            "accumulate_checkpoints": list(ACCUMULATE_CHECKPOINTS),
            "final_confirmation_target": ACCUMULATE_FINAL_TARGET,
            "source": str(unseal_json),
        },
        live_state={
            "cumulative_purchase_races": 0,
            "cumulative_profit_jpy": 0,
            "live_or_shadow_roi_pct": None,
            "last_updated_at": None,
            "data_source": "pending_shadow_or_prod",
        },
        checkpoints=cast(list[dict[str, object]], checkpoints),
        unseal_review_ref=str(unseal_json),
        notes=[
            "BT baseline は U2 unseal 正本 (compound_mow_2_5_ev_0_10) から固定。",
            "live/shadow データ到着後、checkpoint ごとに live_state を更新する。",
            "bootstrap CI 下限 < 1.0 のため accumulate 監視は必須である。",
        ],
        next_actions=[
            "shadow または本番運用で購入レースが蓄積されたら checkpoint 100 で初回評価",
            "alert_conditions 発火時は U2 adoption / unseal evidence を再参照",
            "fallback: e_favorite_penalty_0_95 (unseal review §8)",
        ],
    )


def render_accumulate_monitor_markdown(artifact: AccumulateMonitorArtifact) -> str:
    """accumulate 監視 evidence Markdown."""
    bt = as_dict(artifact.get("bt_baseline"))
    plan = as_dict(artifact.get("monitoring_plan"))
    live = as_dict(artifact.get("live_state"))
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))
    next_lines = "\n".join(f"- {a}" for a in artifact.get("next_actions", []))
    checkpoint_lines = "\n".join(
        f"| {as_int(as_dict(row).get('purchase_races_target'))} | "
        f"`{as_dict(row).get('status')}` | "
        f"{as_dict(row).get('live_roi_pct')} |"
        for row in artifact.get("checkpoints", [])
    )
    alert_lines = "\n".join(f"- {a}" for a in as_list(as_dict(plan).get("alert_conditions")))

    return f"""# Phase T U2 — 分散 v1 accumulate 監視 baseline

## 要点

- **この文書の目的**: 分散 v1 採用後の live/shadow 監視の起点を固定する。
- **読者が取る判断**: 購入が溜まったら checkpoint ごとに BT baseline と比較する。
- **結論**: 監視を **登録済み** とし、live データ待ちである。

- generated_at: `{artifact.get("generated_at")}`
- status: **`{artifact.get("status")}`**
- candidate: **`{artifact.get("candidate_id")}`**
- evaluation_set: **`{artifact.get("evaluation_set")}`**

## 1. BT baseline (固定)

| 指標 | 値 |
| --- | --- |
| ROI | **{bt.get("roi_pct")}%** |
| 純利益 | **{bt.get("net_profit_jpy")} 円** |
| 購入率 | **{bt.get("purchase_rate")}** |
| 購入レース | **{bt.get("n_bet_races")}** |
| 最大DD | **{bt.get("max_drawdown")}** |
| 月次プラス率 | **{bt.get("monthly_positive_rate")}** |
| S04 購入 ROI | **{bt.get("s04_purchased_roi_pct")}%** |
| S04 見送り ROI | **{bt.get("s04_skipped_virtual_roi_pct")}%** |
| 標準との収益相関 | **{bt.get("standard_profit_correlation")}** |
| 10〜20倍帯 ROI | **{bt.get("ten_to_twenty_band_roi_pct")}%** |

## 2. accumulate checkpoint

| 購入レース目標 | status | live ROI |
| --- | --- | --- |
{checkpoint_lines}

- 最終確認目標: **{plan.get("final_confirmation_target")}** 購入レース

## 3. live 状態 (初期)

| 項目 | 値 |
| --- | --- |
| cumulative_purchase_races | **{live.get("cumulative_purchase_races")}** |
| cumulative_profit_jpy | **{live.get("cumulative_profit_jpy")}** |
| live_or_shadow_roi_pct | **{live.get("live_or_shadow_roi_pct")}** |
| data_source | `{live.get("data_source")}` |

## 4. アラート条件

{alert_lines}

## 5. 参照

- unseal review: `{artifact.get("unseal_review_ref")}`

## Next

{note_lines}

{next_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_u2_diversified_v1_accumulate_monitor(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    unseal_json: Path = UNSEAL_JSON,
) -> AccumulateMonitorArtifact:
    """accumulate 監視 baseline を生成して保存する."""
    artifact = build_accumulate_monitor_artifact(unseal_json=unseal_json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_accumulate_monitor_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_u2_diversified_v1_accumulate_monitor_complete",
        status=artifact.get("status"),
        json_path=str(json_path),
    )
    return artifact
