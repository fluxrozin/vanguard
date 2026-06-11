"""Phase T U4 — ステーク会計統一 (FPA001 / focus v31 / 本番パイプライン比較)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list, pandas_scalar_float
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import monthly_breakdown
from vanguard.analysis.phase_t_u4_focus_design_v31 import (
    FLAT_TICKET_JPY,
    RACE_BUDGET_JPY,
    _gamble_spec,
    assign_equal_race_budget_stakes,
)
from vanguard.analysis.phase_t_u4_mid_range_design import DESIGN_END, DESIGN_START, WINDOWS, load_oof_for_window
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import UnifiedPresetSlot, _collect_slot_frames
from vanguard.models.prediction import BetType, PredictionTicket

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_stake_accounting_unification"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_stake_accounting_unification_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_stake_accounting_unification_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_stake_accounting_unification_20260610.md")

StakeAccountingMode = Literal[
    "fpa001_flat100",
    "focus_v31_portfolio_equal_3000",
    "production_pipeline",
]

STAKE_MODE_LABELS: dict[StakeAccountingMode, str] = {
    "fpa001_flat100": "FPA001監査 (1点100円固定)",
    "focus_v31_portfolio_equal_3000": "focus v31 (1レース3000円等分)",
    "production_pipeline": "本番パイプライン (Kelly+cap+縮小)",
}

STANDARD_SLOT = UnifiedPresetSlot(key="standard", label="標準", kind="experiment")
FOCUS_SLOT_KEY = "focus"
FOCUS_SLOT_LABEL = "集中 (gamble_v1)"

FPA001_REFERENCE_ROI_PCT: dict[str, float] = {
    "standard": 127.7,
    "gamble": 133.13,
}


@dataclass(frozen=True)
class PresetCollection:
    key: str
    label: str
    spec: ExperimentPresetRunSpec
    purchased: pd.DataFrame
    oof_race_count: int


class StakeAccountingArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    design_window: dict[str, str]
    stake_modes: list[dict[str, str]]
    presets: list[dict[str, object]]
    cross_mode_comparison: list[dict[str, object]]
    canonical_accounting_decision: dict[str, object]
    notes: list[str]


def _rows_to_tickets(rows: pd.DataFrame) -> list[PredictionTicket]:
    tickets: list[PredictionTicket] = []
    for _, row in rows.iterrows():
        tickets.append(
            PredictionTicket(
                race_id=str(row["race_id"]),
                horse_number=int(row["horse_number"]),
                horse_name="",
                horse_number_2=int(row.get("horse_number_2") or 0) or None,
                horse_number_3=int(row.get("horse_number_3") or 0) or None,
                bet_type=cast(BetType, str(row["bet_type"])),
                confidence=float(row.get("predicted_probability", 0.0)),
                expected_return_index=float(row.get("expected_return_index", 0.0)),
                recommended_bet_unit=int(row.get("bet_amount", FLAT_TICKET_JPY)),
                reason="stake_accounting_unification",
            )
        )
    return tickets


def _rescale_row_payout(row: dict[str, object], *, bet_amount: int) -> dict[str, object]:
    payout = as_int(row.get("payout", 0))
    is_hit = as_int(row.get("is_hit", 0))
    orig_bet = max(as_int(row.get("bet_amount", bet_amount)), 1)
    scaled_payout = int(payout * bet_amount / orig_bet) if is_hit else 0
    profit = scaled_payout - bet_amount
    return {**row, "bet_amount": bet_amount, "payout": scaled_payout, "profit": profit}


def apply_stake_accounting_mode(
    purchased: pd.DataFrame,
    *,
    mode: StakeAccountingMode,
    race_budget_jpy: int = RACE_BUDGET_JPY,
    flat_ticket_jpy: int = FLAT_TICKET_JPY,
) -> pd.DataFrame:
    """購入済み行にステーク会計モードを適用し profit 列を再計算する."""
    if purchased.empty:
        return purchased.copy()

    work = purchased.copy()
    if "profit" not in work.columns:
        work["profit"] = work["payout"].astype(int) - work["bet_amount"].astype(int)

    if mode == "production_pipeline":
        return work

    out_rows: list[dict[str, object]] = []
    if mode == "fpa001_flat100":
        for row in work.to_dict(orient="records"):
            out_rows.append(_rescale_row_payout(row, bet_amount=flat_ticket_jpy))
        return pd.DataFrame(out_rows)

    for _race_id, grp in work.groupby("race_id", observed=True):
        tickets = _rows_to_tickets(grp)
        staked = assign_equal_race_budget_stakes(tickets, budget_jpy=race_budget_jpy)
        for ticket, (_, row) in zip(staked, grp.iterrows(), strict=True):
            out_rows.append(_rescale_row_payout(row.to_dict(), bet_amount=int(ticket.recommended_bet_unit)))
    return pd.DataFrame(out_rows)


def _stake_distribution_metrics(tickets: pd.DataFrame) -> dict[str, object]:
    if tickets.empty:
        return {
            "mean_stake_per_ticket_jpy": 0.0,
            "median_stake_per_ticket_jpy": 0.0,
            "mean_stake_per_race_jpy": 0.0,
            "median_stake_per_race_jpy": 0.0,
        }
    per_ticket = pd.to_numeric(tickets["bet_amount"], errors="coerce").fillna(0.0)
    per_race = tickets.groupby("race_id", observed=True)["bet_amount"].sum()
    return {
        "mean_stake_per_ticket_jpy": pandas_scalar_float(per_ticket.mean()),
        "median_stake_per_ticket_jpy": pandas_scalar_float(per_ticket.median()),
        "mean_stake_per_race_jpy": pandas_scalar_float(per_race.mean()),
        "median_stake_per_race_jpy": pandas_scalar_float(per_race.median()),
    }


def summarize_accounting_metrics(
    tickets: pd.DataFrame,
    *,
    preset_key: str,
    preset_label: str,
    mode: StakeAccountingMode,
    oof_race_count: int,
) -> dict[str, object]:
    summary = _summarize_simulation_tickets(tickets)
    n_bet_races = int(tickets["race_id"].nunique()) if not tickets.empty and "race_id" in tickets.columns else 0
    roi = as_float(summary.get("roi")) or 0.0
    stake_dist = _stake_distribution_metrics(tickets)
    ref_roi_pct = FPA001_REFERENCE_ROI_PCT.get("gamble" if preset_key == FOCUS_SLOT_KEY else preset_key)
    delta_vs_fpa001 = None
    if ref_roi_pct is not None:
        delta_vs_fpa001 = round(roi * 100.0 - ref_roi_pct, 4)
    return {
        "preset_key": preset_key,
        "preset_label": preset_label,
        "stake_mode": mode,
        "stake_mode_label": STAKE_MODE_LABELS[mode],
        "n_bets": as_int(summary.get("n_bets")) or 0,
        "n_bet_races": n_bet_races,
        "purchase_rate": float(n_bet_races / oof_race_count) if oof_race_count > 0 else 0.0,
        "total_bet_jpy": as_int(summary.get("total_bet")) or 0,
        "total_profit_jpy": as_int(summary.get("total_profit")) or 0,
        "roi": roi,
        "roi_pct": round(roi * 100.0, 4),
        "hit_rate": as_float(summary.get("hit_rate")),
        "max_drawdown": as_float(summary.get("max_drawdown")),
        "monthly_positive_rate": as_float(summary.get("monthly_positive_rate")),
        "fpa001_reference_roi_pct": ref_roi_pct,
        "delta_roi_pct_vs_fpa001": delta_vs_fpa001,
        "monthly": monthly_breakdown(tickets),
        **stake_dist,
    }


def _collect_preset_purchased(
    *,
    spec: ExperimentPresetRunSpec,
    oof_path: Path,
    params_toml: Path,
) -> tuple[pd.DataFrame, int]:
    window = WINDOWS["design_material"]
    oof = load_oof_for_window(window, oof_path=oof_path)
    tmp = Path("artifacts/baseline_phase_t/u4_stake_accounting_unification")
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key="design_material")
    supplements = resolve_settlement_supplements(
        window_to_path=paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_stake_accounting_unification"),
        export_missing=True,
    )
    base_params = load_params_from_toml(params_toml)
    purchased, _skipped, _counters = collect_preset_audit_frames(
        spec=spec,
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
        normalize_budget_jpy=RACE_BUDGET_JPY,
    )
    return purchased, int(oof["race_id"].nunique())


def _collect_standard_purchased(
    *,
    oof_path: Path,
    params_toml: Path,
) -> tuple[pd.DataFrame, int]:
    window = WINDOWS["design_material"]
    oof = load_oof_for_window(window, oof_path=oof_path)
    tmp = Path("artifacts/baseline_phase_t/u4_stake_accounting_unification_standard")
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key="design_material")
    supplements = resolve_settlement_supplements(
        window_to_path=paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_stake_accounting_unification_standard"),
        export_missing=True,
    )
    run_cfg = LongtermRunConfig(
        params_toml=params_toml,
        normalize_budget_jpy=RACE_BUDGET_JPY,
        max_races_per_window=0,
    )
    base_params = load_params_from_toml(params_toml)
    purchased, _skipped, _audit_counters, _spec = _collect_slot_frames(
        STANDARD_SLOT,
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
        cfg=run_cfg,
    )
    return purchased, int(oof["race_id"].nunique())


def _build_canonical_decision(
    metrics_rows: list[dict[str, object]],
) -> dict[str, object]:
    by_preset: dict[str, list[dict[str, object]]] = {}
    for row in metrics_rows:
        key = str(row.get("preset_key"))
        by_preset.setdefault(key, []).append(row)

    preset_decisions: list[dict[str, object]] = []
    for preset_key, rows in by_preset.items():
        production = next((r for r in rows if r.get("stake_mode") == "production_pipeline"), None)
        flat = next((r for r in rows if r.get("stake_mode") == "fpa001_flat100"), None)
        portfolio = next((r for r in rows if r.get("stake_mode") == "focus_v31_portfolio_equal_3000"), None)
        prod_roi = as_float(as_dict(production).get("roi_pct")) if production else None
        flat_roi = as_float(as_dict(flat).get("roi_pct")) if flat else None
        port_roi = as_float(as_dict(portfolio).get("roi_pct")) if portfolio else None
        preset_decisions.append(
            {
                "preset_key": preset_key,
                "production_roi_pct": prod_roi,
                "fpa001_flat_roi_pct": flat_roi,
                "focus_v31_portfolio_roi_pct": port_roi,
                "roi_spread_pct_max_minus_min": round(
                    max(v for v in (prod_roi, flat_roi, port_roi) if v is not None)
                    - min(v for v in (prod_roi, flat_roi, port_roi) if v is not None),
                    4,
                )
                if all(v is not None for v in (prod_roi, flat_roi, port_roi))
                else None,
            }
        )

    return {
        "status": "unified",
        "canonical_mode_for_u4_forward": "production_pipeline",
        "canonical_mode_for_design_window_ablation": "focus_v31_portfolio_equal_3000",
        "audit_reference_mode": "fpa001_flat100",
        "rationale": [
            "本番挙動・DD・月次分散の正本は production_pipeline とする。",
            "設計窓の focus/守備比較は focus v31 と同型の portfolio_equal_3000 を維持する。",
            "FPA001 監査値との突合は fpa001_flat100 を参照列として残す。",
        ],
        "per_preset": preset_decisions,
    }


def _render_markdown(artifact: StakeAccountingArtifact) -> str:
    decision = as_dict(artifact.get("canonical_accounting_decision"))
    lines = [
        "# Phase T U4 — ステーク会計統一",
        "",
        "## 要点",
        "",
        "- **目的**: 監査・focus v31・本番の3系統で金額の出し方を揃え、U4 以降の正本を決める。",
        "- **結論**: status = **unified** — 本番比較は production、設計窓 ablation は portfolio_equal_3000。",
        "- **窓**: 設計材料窓 2025-01-01〜2026-02-28。",
        "",
        "## 1. 会計モード定義",
        "",
        "| モード | 意味 |",
        "| --- | --- |",
    ]
    for mode, label in STAKE_MODE_LABELS.items():
        lines.append(f"| `{mode}` | {label} |")

    lines.extend(
        [
            "",
            "## 2. プリセット別比較",
            "",
            "| プリセット | 会計 | ROI% | 純利益(円) | Max DD | 1点平均(円) | 1レース平均(円) | FPA001差(pt) |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in as_list(artifact.get("cross_mode_comparison")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('preset_label')} | {item.get('stake_mode_label')} | "
            f"{item.get('roi_pct')} | {item.get('total_profit_jpy')} | "
            f"{round(as_float(item.get('max_drawdown')) or 0.0, 4)} | "
            f"{round(as_float(item.get('mean_stake_per_ticket_jpy')) or 0.0, 1)} | "
            f"{round(as_float(item.get('mean_stake_per_race_jpy')) or 0.0, 1)} | "
            f"{item.get('delta_roi_pct_vs_fpa001', '—')} |"
        )

    lines.extend(
        [
            "",
            "## 3. 正本会計の決定",
            "",
            f"- **U4 フォワード・守備・サーキットブレーカー**: `{decision.get('canonical_mode_for_u4_forward')}`",
            f"- **設計窓 ablation**: `{decision.get('canonical_mode_for_design_window_ablation')}`",
            f"- **監査突合**: `{decision.get('audit_reference_mode')}`",
            "",
        ]
    )
    for note in as_list(decision.get("rationale")):
        lines.append(f"- {note}")

    lines.extend(["", f"JSON 正本: `{DEFAULT_JSON}`", ""])
    return "\n".join(lines)


def run_stake_accounting_unification(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> StakeAccountingArtifact:
    gamble_spec = _gamble_spec()
    standard_purchased, standard_races = _collect_standard_purchased(oof_path=oof_path, params_toml=params_toml)
    gamble_purchased, gamble_races = _collect_preset_purchased(
        spec=gamble_spec,
        oof_path=oof_path,
        params_toml=params_toml,
    )
    collections = [
        PresetCollection(
            key="standard",
            label="標準",
            spec=gamble_spec,
            purchased=standard_purchased,
            oof_race_count=standard_races,
        ),
        PresetCollection(
            key=FOCUS_SLOT_KEY,
            label=FOCUS_SLOT_LABEL,
            spec=gamble_spec,
            purchased=gamble_purchased,
            oof_race_count=gamble_races,
        ),
    ]

    cross_rows: list[dict[str, object]] = []
    preset_blocks: list[dict[str, object]] = []
    modes: tuple[StakeAccountingMode, ...] = (
        "fpa001_flat100",
        "focus_v31_portfolio_equal_3000",
        "production_pipeline",
    )

    for coll in collections:
        mode_metrics: list[dict[str, object]] = []
        for mode in modes:
            restated = apply_stake_accounting_mode(coll.purchased, mode=mode)
            metrics = summarize_accounting_metrics(
                restated,
                preset_key=coll.key,
                preset_label=coll.label,
                mode=mode,
                oof_race_count=coll.oof_race_count,
            )
            mode_metrics.append(metrics)
            cross_rows.append(metrics)
        preset_blocks.append(
            {
                "preset_key": coll.key,
                "preset_label": coll.label,
                "oof_race_count": coll.oof_race_count,
                "n_purchased_rows_raw": len(coll.purchased),
                "by_stake_mode": mode_metrics,
            }
        )

    decision = _build_canonical_decision(cross_rows)
    artifact: StakeAccountingArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "unified",
        "design_window": {"start": DESIGN_START, "end": DESIGN_END},
        "stake_modes": [{"mode": mode, "label": STAKE_MODE_LABELS[mode]} for mode in modes],
        "presets": preset_blocks,
        "cross_mode_comparison": cross_rows,
        "canonical_accounting_decision": decision,
        "notes": [
            "同一の購入選定 (production_pipeline 収集) に対し会計のみ差し替えた。",
            "focus は gamble_v1 と同一選定。表示キーのみ focus。",
            "FPA001 参照 ROI は設計窓全体の監査値 (汚染済み上限)。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(_render_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_u4_stake_accounting_unification_done",
        json_path=str(json_path),
        status=artifact.get("status"),
    )
    return artifact
