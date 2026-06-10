"""Phase T U4 — 標準プリセット失敗解剖（設計材料窓 · 2025Q4 · 2026-01〜02）."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    _metrics_row_from_tickets,
    _slice_tickets,
)
from vanguard.analysis.object_coercion import as_dict, as_dict_list, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import prepare_pro_quint_oof, write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import monthly_breakdown
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _parse_race_dates
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.standard_v3_backtest_review import _preset_guide_analysis
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    _bet_type_metrics,
)
from vanguard.analysis.standard_v3_unified_comparison import (
    UnifiedPresetSlot,
    _collect_slot_frames,
)

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_standard_failure_dissection"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_standard_failure_v1"

DESIGN_START = "2025-01-01"
DESIGN_END = "2026-02-28"
EVAL_WINDOW_KEY = "u4_standard_failure_design_material"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_standard_failure_dissection_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_standard_failure_dissection_20260610.md")

STANDARD_SLOT = UnifiedPresetSlot(key="standard", label="標準", kind="experiment")

FAILURE_SLICES: tuple[dict[str, str], ...] = (
    {
        "slice_id": "q_2025_q4",
        "label": "2025年Q4（10〜12月）",
        "start": "2025-10-01",
        "end": "2025-12-31",
        "kind": "quarter",
    },
    {
        "slice_id": "jan_feb_2026",
        "label": "2026年1〜2月",
        "start": "2026-01-01",
        "end": "2026-02-28",
        "kind": "month_pair",
    },
    {
        "slice_id": "design_material",
        "label": "設計材料窓全体",
        "start": DESIGN_START,
        "end": DESIGN_END,
        "kind": "design_window",
    },
)


class FailureSliceAnalysis(TypedDict, total=False):
    slice_id: str
    label: str
    start: str
    end: str
    kind: str
    summary: dict[str, object]
    monthly: list[dict[str, object]]
    by_bet_type: list[dict[str, object]]
    ev_band_purchased: list[dict[str, object]]
    odds_band_purchased: list[dict[str, object]]


class U4StandardFailureArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    preset_key: str
    design_window: dict[str, str]
    oof_path: str
    params_toml: str
    slices: list[FailureSliceAnalysis]
    hypotheses: list[str]
    audit_cross_check: dict[str, object]
    notes: list[str]


def _date_mask(frame: pd.DataFrame, start: str, end: str) -> pd.Series:
    dates = _parse_race_dates(frame["race_date"])
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))


def load_design_material_oof(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    design_start: str = DESIGN_START,
    design_end: str = DESIGN_END,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """設計材料窓の v2c 校正済み OOF を読み込む."""
    if not oof_path.is_file():
        msg = f"v2c calibrated OOF が無い: {oof_path}"
        raise FileNotFoundError(msg)
    raw = pd.read_csv(oof_path)
    scoped = raw.loc[_date_mask(raw, design_start, design_end)].copy()
    if scoped.empty:
        msg = f"設計材料窓にレースが無い: {design_start}〜{design_end}"
        raise ValueError(msg)
    prepared = prepare_pro_quint_oof(scoped, window_key=EVAL_WINDOW_KEY)
    dates = _parse_race_dates(prepared["race_date"])
    max_date = dates.max()
    max_str = max_date.date().isoformat() if pd.notna(max_date) else None
    race_count = int(prepared["race_id"].nunique())
    coverage = {
        "start": design_start,
        "end": design_end,
        "actual_data_end": max_str,
        "race_count": race_count,
        "row_count": len(prepared),
    }
    return prepared, coverage


def analyze_failure_slice(
    purchased: pd.DataFrame,
    skipped: pd.DataFrame,
    slice_def: dict[str, str],
    *,
    oof_race_count: int,
) -> FailureSliceAnalysis:
    """1 スライスの券種・帯別分解を構築する."""
    sliced_purchased = _slice_tickets(purchased, slice_def["start"], slice_def["end"])
    sliced_skipped = _slice_tickets(skipped, slice_def["start"], slice_def["end"])
    summary = _metrics_row_from_tickets(
        preset_key="standard",
        preset_label="標準",
        slice_id=slice_def["slice_id"],
        slice_label=slice_def["label"],
        slice_kind=slice_def["kind"],
        tickets=sliced_purchased,
        oof_race_count=oof_race_count,
    )
    guide = _preset_guide_analysis(purchased=sliced_purchased, skipped=sliced_skipped)
    return cast(
        FailureSliceAnalysis,
        {
            "slice_id": slice_def["slice_id"],
            "label": slice_def["label"],
            "start": slice_def["start"],
            "end": slice_def["end"],
            "kind": slice_def["kind"],
            "summary": summary,
            "monthly": monthly_breakdown(sliced_purchased),
            "by_bet_type": _bet_type_metrics(sliced_purchased),
            "ev_band_purchased": as_dict_list(guide.get("ev_band_purchased")),
            "odds_band_purchased": as_dict_list(guide.get("odds_band_purchased")),
        },
    )


def _worst_rows(
    rows: list[object],
    *,
    key: str,
    label_key: str,
    limit: int = 3,
) -> list[str]:
    scored: list[tuple[float, str]] = []
    for row_obj in rows:
        row = as_dict(row_obj)
        profit = as_int(row.get("total_profit"))
        n_bets = as_int(row.get("n_bets")) or 0
        if profit is None or n_bets <= 0:
            continue
        label = str(row.get(label_key, row.get(key, "")))
        recovery = as_float(row.get("recovery_rate_pct"))
        recovery_txt = f"{recovery:.1f}%" if recovery is not None else "—"
        scored.append(
            (
                float(profit),
                f"{label}: {n_bets}点 · 回収{recovery_txt} · 損益{profit:,}円",
            )
        )
    scored.sort(key=lambda x: x[0])
    return [line for _, line in scored[:limit]]


def build_failure_hypotheses(slices: list[FailureSliceAnalysis]) -> list[str]:
    """スライス分解から仮説メモを生成する."""
    hypotheses: list[str] = []
    by_id = {s["slice_id"]: s for s in slices}
    q4 = by_id.get("q_2025_q4")
    jan_feb = by_id.get("jan_feb_2026")

    if q4 is not None:
        summary = as_dict(q4.get("summary"))
        recovery = as_float(summary.get("recovery_rate_pct"))
        profit = as_int(summary.get("total_profit"))
        if recovery is not None and recovery < 100.0:
            hypotheses.append(
                f"2025年Q4は回収{recovery:.1f}%（損益{profit:,}円）。単月10月の悪化が主因の可能性が高い。"
            )
        worst_bt = _worst_rows(as_list(q4.get("by_bet_type")), key="bet_type", label_key="bet_type_ja")
        if worst_bt:
            hypotheses.append(f"2025年Q4の損失寄与券種: {'; '.join(worst_bt)}。")
        worst_odds = _worst_rows(as_list(q4.get("odds_band_purchased")), key="band", label_key="band")
        if worst_odds:
            hypotheses.append(f"2025年Q4の損失寄与オッズ帯: {'; '.join(worst_odds)}。")

    if jan_feb is not None:
        summary = as_dict(jan_feb.get("summary"))
        recovery = as_float(summary.get("recovery_rate_pct"))
        n_bets = as_int(summary.get("n_bets"))
        profit = as_int(summary.get("total_profit"))
        hit_rate = as_float(summary.get("hit_rate"))
        if recovery is not None and recovery < 100.0:
            hit_txt = f"{hit_rate * 100:.1f}%" if hit_rate is not None else "—"
            hypotheses.append(
                f"2026年1〜2月は回収{recovery:.1f}% · {n_bets}点 · 的中率{hit_txt} · 損益{profit:,}円。"
                "母数は小さいが損失が集中している。"
            )
        worst_bt = _worst_rows(as_list(jan_feb.get("by_bet_type")), key="bet_type", label_key="bet_type_ja")
        if worst_bt:
            hypotheses.append(f"2026年1〜2月の損失寄与券種: {'; '.join(worst_bt)}。")

    if not hypotheses:
        hypotheses.append("重点スライスで明確な単一要因は未特定。帯別表を参照する。")
    return hypotheses


def _to_json_safe(value: object) -> object:
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json_safe(v) for v in value]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def _format_table_rows(
    rows: list[dict[str, object]],
    columns: list[tuple[str, str]],
) -> list[str]:
    lines: list[str] = []
    for row_obj in rows:
        row = as_dict(row_obj)
        cells = [str(row.get(col, "—")) for col, _ in columns]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def render_failure_dissection_markdown(artifact: U4StandardFailureArtifact) -> str:
    """失敗解剖 evidence Markdown を生成する."""
    design = as_dict(artifact.get("design_window"))
    slices = [s for s in artifact.get("slices", []) if isinstance(s, dict)]
    hypotheses = artifact.get("hypotheses") or []
    hypo_lines = "\n".join(f"- {h}" for h in hypotheses)

    slice_sections: list[str] = []
    for slice_obj in slices:
        block = as_dict(slice_obj)
        summary = as_dict(block.get("summary"))
        slice_sections.append(
            f"### {block.get('label', '')}（{block.get('start')}〜{block.get('end')}）\n\n"
            f"| 指標 | 値 |\n| --- | --- |\n"
            f"| 買い目数 | {summary.get('n_bets', '—')} |\n"
            f"| 購入レース数 | {summary.get('n_bet_races', '—')} |\n"
            f"| 回収率 | {summary.get('recovery_rate_pct', '—')}% |\n"
            f"| 純利益 | {summary.get('total_profit', '—')} 円 |\n"
            f"| 的中率 | "
            f"{as_float(summary.get('hit_rate')) * 100.0 if summary.get('hit_rate') is not None else '—'}% |\n"
        )
        monthly = as_list(block.get("monthly"))
        if monthly:
            slice_sections.append(
                "**月次**\n\n| 月 | 買い目 | 回収率% | 損益円 |\n| --- | ---: | ---: | ---: |\n"
                + "\n".join(
                    f"| {row.get('month')} | {row.get('n_bets')} | {row.get('roi_pct', '—')} | {row.get('total_profit_jpy', '—')} |"
                    for row_obj in monthly
                    if (row := as_dict(row_obj))
                )
            )
        bet_cols = [
            ("bet_type_ja", "券種"),
            ("n_bets", "買い目"),
            ("n_hits", "的中"),
            ("recovery_rate_pct", "回収%"),
            ("total_profit", "損益"),
            ("profit_contribution_pct", "損益寄与%"),
        ]
        bt_rows = [as_dict(r) for r in as_list(block.get("by_bet_type")) if isinstance(r, dict)]
        if bt_rows:
            slice_sections.append(
                "**券種別**\n\n| 券種 | 買い目 | 的中 | 回収% | 損益 | 損益寄与% |\n"
                "| --- | ---: | ---: | ---: | ---: | ---: |\n" + "\n".join(_format_table_rows(bt_rows, bet_cols))
            )
        ev_cols = [("band", "EV帯"), ("n_bets", "買い目"), ("recovery_rate_pct", "回収%"), ("total_profit", "損益")]
        ev_rows = [as_dict(r) for r in as_list(block.get("ev_band_purchased")) if isinstance(r, dict)]
        if ev_rows:
            slice_sections.append(
                "**EV帯（購入）**\n\n| EV帯 | 買い目 | 回収% | 損益 |\n| --- | ---: | ---: | ---: |\n"
                + "\n".join(_format_table_rows(ev_rows, ev_cols))
            )
        odds_cols = [
            ("band", "オッズ帯"),
            ("n_bets", "買い目"),
            ("recovery_rate_pct", "回収%"),
            ("total_profit", "損益"),
        ]
        odds_rows = [as_dict(r) for r in as_list(block.get("odds_band_purchased")) if isinstance(r, dict)]
        if odds_rows:
            slice_sections.append(
                "**オッズ帯（購入）**\n\n| オッズ帯 | 買い目 | 回収% | 損益 |\n| --- | ---: | ---: | ---: |\n"
                + "\n".join(_format_table_rows(odds_rows, odds_cols))
            )

    return f"""# Phase T U4 — 標準プリセット失敗解剖

## 要点

- **この文書の目的**: 設計材料窓で標準が崩れた時期を券種・オッズ帯・EV帯で分解する。
- **読者が取る判断**: 微調整候補（ワイド除外等）の優先度を決める。
- **結論**: status = **{artifact.get("status", "PENDING")}**

- generated_at: `{str(artifact.get("generated_at", ""))[:10]}`
- 設計材料窓: `{design.get("start")}` 〜 `{design.get("end")}`（{design.get("race_count")} レース）
- モデル: v2c 正本固定 · 設定 `{artifact.get("params_toml", "")}`

## 1. 仮説メモ

{hypo_lines}

## 2. スライス分解

{chr(10).join(slice_sections)}

## 3. 注記

- 設計材料窓は汚染済み。数値は上限値として読む。
- 検証窓（3〜4月）・封印窓での再確認は別ステップ。

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_u4_standard_failure_dissection(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    normalize_budget_jpy: int = 3000,
) -> U4StandardFailureArtifact:
    """標準プリセットの失敗解剖を実行し evidence を出力する."""
    oof_df, coverage = load_design_material_oof(oof_path=oof_path)
    tmp_root = Path(f"artifacts/baseline_phase_t/{EVAL_WINDOW_KEY}")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/{EVAL_WINDOW_KEY}"),
        export_missing=True,
    )
    run_cfg = LongtermRunConfig(
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        max_races_per_window=0,
    )
    logger.info("u4_standard_failure_bt_start", race_count=coverage.get("race_count"))
    base_params = load_params_from_toml(params_toml)
    purchased, skipped_df, _, _ = _collect_slot_frames(
        STANDARD_SLOT,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        cfg=run_cfg,
    )

    oof_race_count = as_int(coverage.get("race_count")) or 0
    slice_analyses = [
        analyze_failure_slice(purchased, skipped_df, slice_def, oof_race_count=oof_race_count)
        for slice_def in FAILURE_SLICES
    ]
    hypotheses = build_failure_hypotheses(slice_analyses)

    artifact: U4StandardFailureArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "dissection_complete",
        "preset_key": "standard",
        "design_window": {
            "start": DESIGN_START,
            "end": DESIGN_END,
            "race_count": str(oof_race_count),
            "actual_data_end": str(coverage.get("actual_data_end", "")),
        },
        "oof_path": str(oof_path),
        "params_toml": str(params_toml),
        "slices": slice_analyses,
        "hypotheses": hypotheses,
        "notes": [
            "設計材料窓のみ。標準 reopt 同窓の上限値として読む。",
            "2025年Q4と2026年1〜2月を重点スライスとした。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_failure_dissection_markdown(artifact), encoding="utf-8")

    logger.info(
        "phase_t_u4_standard_failure_dissection_complete",
        q4_recovery=as_float(as_dict(slice_analyses[0].get("summary")).get("recovery_rate_pct")),
        jan_feb_recovery=as_float(as_dict(slice_analyses[1].get("summary")).get("recovery_rate_pct")),
    )
    return artifact
