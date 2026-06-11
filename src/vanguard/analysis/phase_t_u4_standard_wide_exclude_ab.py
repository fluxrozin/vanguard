"""Phase T U4 — 標準プリセット ワイド除外 AB (フォワード窓)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import PRODUCTION_ACCOUNTING
from vanguard.analysis.phase_t_u4_preset_helpers import (
    U4_WINDOWS,
    compute_u4_window_metrics,
    exclude_wide_tickets,
    prepare_window_collection,
    wide_ticket_summary,
)
from vanguard.analysis.phase_t_u4_stake_accounting_unification import apply_stake_accounting_mode
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_standard_wide_exclude_ab"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_standard_wide_exclude_ab_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_standard_wide_exclude_ab_20260611.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_standard_wide_exclude_ab_20260611.md")

ROI_REGRESSION_MAX_PT = 2.0


class WideExcludeAbArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    window: dict[str, object]
    variants: list[dict[str, object]]
    wide_only: dict[str, object]
    decision: dict[str, object]
    notes: list[str]


def evaluate_wide_exclude_ab(
    *,
    baseline_metrics: dict[str, object],
    variant_metrics: dict[str, object],
    wide_summary: dict[str, object],
) -> dict[str, object]:
    """ワイド除外 AB の採否を判定する."""
    base_roi = as_float(baseline_metrics.get("roi_pct")) or 0.0
    var_roi = as_float(variant_metrics.get("roi_pct")) or 0.0
    base_profit = as_int(baseline_metrics.get("total_profit_jpy")) or 0
    var_profit = as_int(variant_metrics.get("total_profit_jpy")) or 0
    wide_profit = as_int(wide_summary.get("total_profit_jpy")) or 0
    wide_hits = as_int(wide_summary.get("hit_count")) or 0
    roi_delta = round(var_roi - base_roi, 4)
    profit_delta = var_profit - base_profit

    adopt = False
    reasons: list[str] = []
    if wide_hits == 0 and wide_profit <= 0:
        reasons.append("フォワード窓のワイドは的中0かつ損失。")
    if profit_delta >= 0:
        reasons.append("除外後の純利益が改善または同等。")
        adopt = True
    elif wide_profit <= 0 and roi_delta >= -ROI_REGRESSION_MAX_PT:
        reasons.append("ワイド損失除去で ROI 悪化が許容範囲内。")
        adopt = True
    else:
        reasons.append("除外後に ROI · 利益が許容を下回るため見送り。")

    return {
        "adopt_wide_exclude": adopt,
        "roi_delta_pt": roi_delta,
        "profit_delta_jpy": profit_delta,
        "wide_summary": wide_summary,
        "rationale": reasons,
    }


def _render_markdown(artifact: WideExcludeAbArtifact) -> str:
    decision = as_dict(artifact.get("decision"))
    window = as_dict(artifact.get("window"))
    lines = [
        "# Phase T U4 — 標準プリセット ワイド除外 AB",
        "",
        "## 要点",
        "",
        "- **目的**: 設計窓で無価値だったワイド券を、設計後データで除外 AB する。",
        f"- **結論**: status = **{artifact.get('status')}** — 採用 = **{decision.get('adopt_wide_exclude')}**。",
        f"- **窓**: フォワード {window.get('start')}〜{window.get('end')}。",
        "",
        "## 1. 比較",
        "",
        "|  variant | ROI% | 純利益(円) | Max DD | 買い目数 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in artifact.get("variants") or []:
        item = as_dict(row)
        lines.append(
            f"| {item.get('variant_label')} | {item.get('roi_pct')} | "
            f"{item.get('total_profit_jpy')} | {round(as_float(item.get('max_drawdown')) or 0.0, 4)} | "
            f"{item.get('n_bets')} |"
        )
    wide = as_dict(artifact.get("wide_only"))
    lines.extend(
        [
            "",
            "## 2. ワイドのみ",
            "",
            f"- 買い目数: {wide.get('n_bets')} · 純利益: {wide.get('total_profit_jpy')} 円 · "
            f"的中: {wide.get('hit_count')}",
            "",
            "## 3. 判定",
            "",
            f"- **adopt_wide_exclude**: {decision.get('adopt_wide_exclude')}",
            f"- ROI 差: {decision.get('roi_delta_pt')} pt",
            f"- 利益差: {decision.get('profit_delta_jpy')} 円",
            "",
        ]
    )
    for note in as_list(decision.get("rationale")):
        lines.append(f"- {note}")
    lines.extend(["", f"JSON 正本: `{DEFAULT_JSON}`", ""])
    return "\n".join(lines)


def run_standard_wide_exclude_ab(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> WideExcludeAbArtifact:
    """フォワード窓で標準 vs ワイド除外を比較する."""
    window = U4_WINDOWS["forward"]
    ctx = prepare_window_collection(
        window,
        oof_path=oof_path,
        params_toml=params_toml,
        artifact_subdir="u4_standard_wide_exclude_ab",
    )
    from vanguard.analysis.phase_t_u4_preset_helpers import collect_lineup_purchased

    baseline = collect_lineup_purchased("standard", ctx)
    no_wide = exclude_wide_tickets(baseline)
    baseline_m = compute_u4_window_metrics(
        baseline,
        preset_key="standard",
        preset_label="標準 (現行)",
        window=window,
        accounting_mode=PRODUCTION_ACCOUNTING,
        oof_race_count=ctx.oof_race_count,
    )
    variant_m = compute_u4_window_metrics(
        no_wide,
        preset_key="standard_no_wide",
        preset_label="標準 (ワイド除外)",
        window=window,
        accounting_mode=PRODUCTION_ACCOUNTING,
        oof_race_count=ctx.oof_race_count,
        reference=baseline_m,
    )
    wide_summary = wide_ticket_summary(apply_stake_accounting_mode(baseline, mode=PRODUCTION_ACCOUNTING))
    decision = evaluate_wide_exclude_ab(
        baseline_metrics=baseline_m,
        variant_metrics=variant_m,
        wide_summary=wide_summary,
    )
    status = "adopted" if decision.get("adopt_wide_exclude") else "rejected"

    artifact: WideExcludeAbArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": status,
        "window": {
            "kind": window.kind,
            "label": window.label,
            "start": window.start,
            "end": window.end,
            "oof_race_count": ctx.oof_race_count,
        },
        "variants": [
            {**baseline_m, "variant_key": "standard_baseline", "variant_label": "標準 (現行)"},
            {**variant_m, "variant_key": "standard_no_wide", "variant_label": "標準 (ワイド除外)"},
        ],
        "wide_only": wide_summary,
        "decision": decision,
        "notes": [
            "DB 到着上限 2026-06-07 のため、フォワード窓は 2026-03-01〜2026-06-07 とした。",
            "会計は production_pipeline（U4 正本）。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(artifact), encoding="utf-8")
    logger.info("phase_t_u4_standard_wide_exclude_ab_done", status=status, json_path=str(json_path))
    return artifact
