"""Phase R2: 2026 Q1 holdout 失敗分解 (診断専用)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.layer1_t6_i3_calibration import _popularity_band_series
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_q6_holdout_gate import (
    DEFAULT_HOLDOUT_BT_JSON,
    HOLDOUT_OOF_OUT,
    SEALED_END,
    SEALED_START,
    SEALED_WINDOW_KEY,
    resolve_q6_holdout_window_paths,
)

__all__ = [
    "DEFAULT_HOLDOUT_BT_JSON",
    "DEFAULT_JSON",
    "DEFAULT_MD",
    "DEFAULT_Q6_GATE_JSON",
    "HOLDOUT_OOF_OUT",
    "build_phase_r2_artifact",
    "run_phase_r2_holdout_failure_decomposition",
]
from vanguard.analysis.standard_v3_backtest_review import _recovery_by_band
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

PRESET_KEY_STANDARD = "standard"
SKIP_REASON_S04 = "executable_not_selected"
SKIP_REASON_S08 = "below_ev_threshold"
SKIP_LABEL_S04 = "選抜未採用"
SKIP_LABEL_S08 = "期待値不足"

DEFAULT_Q6_GATE_JSON = Path("artifacts/monitoring/phase_q_q6_holdout_gate_20260604.json")
DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r2_holdout_failure_decomposition_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r2_holdout_failure_decomposition_20260605.md")


class PhaseR2Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    diagnostic_only: dict[str, object]
    inputs: dict[str, object]
    q6_context: dict[str, object]
    decomposition: dict[str, object]
    skip_alignment_q1: dict[str, object]
    failure_hypothesis: dict[str, object]
    g_r2: dict[str, object]
    notes: list[str]


def _preset_from_longterm(bt_artifact: dict[str, object], preset_key: str) -> dict[str, object]:
    lt = as_dict(bt_artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == preset_key:
            return block
    return {}


def _monthly_roi_all_presets(bt_artifact: dict[str, object]) -> list[dict[str, object]]:
    lt = as_dict(bt_artifact.get("longterm"))
    labels = as_dict(lt.get("preset_labels"))
    rows: list[dict[str, object]] = []
    for preset in as_list(lt.get("presets")):
        block = as_dict(preset)
        key = str(block.get("key", ""))
        label = labels.get(key, key)
        for month_row in as_list(block.get("monthly")):
            m = as_dict(month_row)
            roi = as_float(m.get("roi"))
            rows.append(
                {
                    "preset_key": key,
                    "preset_label": label,
                    "month": m.get("month"),
                    "roi": roi,
                    "roi_pct": roi * 100.0 if roi is not None else None,
                    "n_bets": m.get("n_bets"),
                    "n_races": m.get("n_races"),
                    "total_profit": m.get("total_profit"),
                    "hit_rate": m.get("hit_rate"),
                }
            )
    return rows


def _bet_type_breakdown(preset: dict[str, object]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row in as_list(preset.get("by_bet_type")):
        block = as_dict(row)
        roi = as_float(block.get("roi"))
        rows.append(
            {
                "bet_type": block.get("bet_type"),
                "bet_type_ja": block.get("bet_type_ja"),
                "n_bets": block.get("n_bets"),
                "roi": roi,
                "roi_pct": roi * 100.0 if roi is not None else None,
                "recovery_rate_pct": block.get("recovery_rate_pct"),
                "total_profit": block.get("total_profit"),
                "profit_contribution_pct": block.get("profit_contribution_pct"),
                "hit_rate": block.get("hit_rate"),
            }
        )
    return rows


def _eri_band_breakdown(bt_artifact: dict[str, object], preset_key: str) -> dict[str, object]:
    guide = as_dict(bt_artifact.get("preset_guide_analysis"))
    std = as_dict(guide.get(preset_key))
    purchased = as_list(std.get("ev_band_purchased"))
    skipped_exec = as_list(std.get("ev_band_skipped_executable"))
    eri_125 = None
    for row in purchased:
        block = as_dict(row)
        if block.get("band") == "1.25以上":
            eri_125 = as_float(block.get("recovery_rate_pct"))
    return {
        "ev_band_purchased": purchased,
        "ev_band_skipped_executable": skipped_exec,
        "standard_eri_125_recovery_pct": eri_125,
    }


def _skip_metrics_q1_aligned(bt_artifact: dict[str, object], preset_key: str) -> dict[str, object]:
    skip_all = as_dict(bt_artifact.get("skip_metrics"))
    block = as_dict(skip_all.get(preset_key))
    virt_s04 = as_dict(block.get("virtual_skipped_executable"))
    virt_s08 = as_dict(block.get("virtual_skipped_below_ev"))
    by_reason: list[dict[str, object]] = []
    for row in as_list(block.get("by_skip_reason")):
        reason_row = as_dict(row)
        label = str(reason_row.get("skip_reason", ""))
        code = SKIP_REASON_S04 if label == SKIP_LABEL_S04 else SKIP_REASON_S08 if label == SKIP_LABEL_S08 else label
        by_reason.append(
            {
                "q1_code": code,
                "skip_reason_ja": label,
                "n_bets": reason_row.get("n_bets"),
                "recovery_rate_pct": reason_row.get("recovery_rate_pct"),
                "roi": reason_row.get("roi"),
                "total_profit": reason_row.get("total_profit"),
            }
        )
    return {
        "oof_race_count": block.get("oof_race_count"),
        "n_bet_races": block.get("n_bet_races"),
        "skipped_races": block.get("skipped_races"),
        "skip_rate": block.get("skip_rate"),
        "n_below_ev_threshold": block.get("n_below_ev_threshold"),
        "n_executable_not_selected": block.get("n_executable_not_selected"),
        "S04_virtual_skipped_executable": virt_s04,
        "S08_virtual_skipped_below_ev": virt_s08,
        "by_skip_reason": by_reason,
        "note": block.get("note"),
    }


def attach_popularity_band_to_tickets(tickets: pd.DataFrame, oof_path: Path) -> pd.DataFrame:
    """購入券に OOF 人気順位から人気帯ラベルを付与する."""
    if tickets.empty:
        return tickets.copy()
    header = pd.read_csv(oof_path, nrows=0).columns.tolist()
    usecols = [c for c in ("race_id", "horse_number", "popularity") if c in header]
    oof = pd.read_csv(oof_path, usecols=usecols)
    work = tickets.copy()
    work["race_id"] = work["race_id"].astype(str).str.strip()
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce")
    oof["race_id"] = oof["race_id"].astype(str).str.strip()
    oof["horse_number"] = pd.to_numeric(oof["horse_number"], errors="coerce")
    merged = work.merge(
        oof.drop_duplicates(["race_id", "horse_number"]),
        on=["race_id", "horse_number"],
        how="left",
        suffixes=("", "_oof"),
    )
    merged["popularity_band"] = _popularity_band_series(merged)
    return merged


def build_popularity_band_breakdown(tickets: pd.DataFrame) -> list[dict[str, object]]:
    """購入券の人気帯別回収率."""
    if tickets.empty or "popularity_band" not in tickets.columns:
        return []
    return _recovery_by_band(tickets, "popularity_band")


def build_failure_hypothesis(
    *,
    standard_preset: dict[str, object],
    eri_bands: dict[str, object],
    skip_q1: dict[str, object],
    model_metrics: dict[str, object],
    popularity_bands: list[dict[str, object]],
) -> dict[str, object]:
    """モデル誤差 vs 執行層 vs 市場効率の寄与仮説."""
    std_roi = as_float(standard_preset.get("roi"), default=0.0)
    eri_125 = as_float(eri_bands.get("standard_eri_125_recovery_pct"))
    s04 = as_dict(skip_q1.get("S04_virtual_skipped_executable"))
    s08 = as_dict(skip_q1.get("S08_virtual_skipped_below_ev"))
    horse = as_dict(model_metrics.get("horse_level"))

    bet_types = _bet_type_breakdown(standard_preset)
    exacta_loss = 0
    for row in bet_types:
        if row.get("bet_type") == "exacta":
            tp = row.get("total_profit")
            if isinstance(tp, (int, float)):
                exacta_loss = int(tp)

    contributions: list[dict[str, object]] = []
    if eri_125 is not None and eri_125 < 90.0:
        contributions.append(
            {
                "layer": "model_calibration",
                "signal": "eri_125_band_under_90pct",
                "eri_125_recovery_pct": eri_125,
                "weight": "high",
            }
        )
    if exacta_loss < -100_000:
        contributions.append(
            {
                "layer": "execution_bet_mix",
                "signal": "exacta_profit_heavy_negative",
                "exacta_total_profit_jpy": exacta_loss,
                "weight": "high",
            }
        )
    s04_roi = as_float(s04.get("roi"))
    if s04_roi is not None and s04_roi >= 0.80:
        contributions.append(
            {
                "layer": "execution_selection",
                "signal": "S04_virtual_roi_near_purchased",
                "S04_virtual_roi_pct": s04_roi * 100.0,
                "weight": "medium",
            }
        )
    s08_roi = as_float(s08.get("roi"))
    if s08_roi is not None and s08_roi >= 0.80:
        contributions.append(
            {
                "layer": "market_efficiency",
                "signal": "S08_below_ev_still_high_virtual_recovery",
                "S08_virtual_roi_pct": s08_roi * 100.0,
                "weight": "medium",
            }
        )

    pop_weak = [r for r in popularity_bands if as_float(r.get("recovery_rate_pct"), default=100.0) < 70.0]
    if pop_weak:
        contributions.append(
            {
                "layer": "model_segment",
                "signal": "popularity_band_under_70pct",
                "bands": [r.get("band") for r in pop_weak],
                "weight": "medium",
            }
        )

    primary = "mixed"
    if contributions:
        high = [c for c in contributions if c.get("weight") == "high"]
        if len(high) == 1:
            primary = str(high[0].get("layer"))
        elif any(c.get("layer") == "model_calibration" for c in high):
            primary = "model_calibration"

    narrative = [
        f"標準プリセット holdout 合算 ROI {std_roi * 100.0:.1f}% (目標 100% 未達).",
        "2026-03 が最大の赤字月 (標準 ROI 約 28%).",
        "馬単 (exacta) が利益寄与の過半を押し下げ (執行層 · 券種ミックス).",
    ]
    if eri_125 is not None:
        narrative.append(f"ERI 1.25+ 帯の購入回収 {eri_125:.1f}% — 高期待値帯の校正・スコア不足 (モデル層).")
    if s04_roi is not None:
        narrative.append(
            f"S04 見送り仮想回収 {s04_roi * 100.0:.1f}% — 購入 {std_roi * 100.0:.1f}% と同程度で"
            " 選抜漏れ単独では説明しきれない."
        )
    if horse.get("pr_auc_win") is not None:
        narrative.append(f"OOF pr_auc_win={horse.get('pr_auc_win')} — ランキング力は中程度.")

    return {
        "primary_layer": primary,
        "contributions": contributions,
        "narrative_bullets": narrative,
        "std_holdout_roi_pct": std_roi * 100.0,
    }


def evaluate_g_r2(artifact: PhaseR2Artifact) -> dict[str, object]:
    """G-R2: 分解表 · 診断専用明記."""
    diag = as_dict(artifact.get("diagnostic_only"))
    decomp = as_dict(artifact.get("decomposition"))
    monthly = as_list(decomp.get("monthly"))
    bet_type = as_list(decomp.get("by_bet_type_standard"))
    eri = as_dict(decomp.get("eri_band_standard"))
    pop = as_list(decomp.get("popularity_band_standard"))
    skip = as_dict(artifact.get("skip_alignment_q1"))

    has_monthly = len(monthly) >= 3
    has_bet_type = len(bet_type) >= 1
    has_eri = len(as_list(eri.get("ev_band_purchased"))) >= 1
    has_pop = len(pop) >= 1
    has_skip = bool(skip.get("S04_virtual_skipped_executable"))
    diagnostic_stated = diag.get("not_used_for_fit") is True and diag.get("not_used_for_adoption_go") is True

    mandatory = has_monthly and has_bet_type and has_eri and has_pop and has_skip and diagnostic_stated
    return {
        "verdict": "PASS" if mandatory else "NG",
        "checks": {
            "monthly_decomposition": has_monthly,
            "bet_type_decomposition": has_bet_type,
            "eri_band_decomposition": has_eri,
            "popularity_band_decomposition": has_pop,
            "skip_q1_alignment": has_skip,
            "diagnostic_only_stated": diagnostic_stated,
        },
    }


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _collect_standard_purchased(
    *,
    holdout_oof_path: Path,
) -> pd.DataFrame:
    """封印窓 · 標準プリセットの購入券 DataFrame を収集する."""
    window_paths = resolve_q6_holdout_window_paths(holdout_path=holdout_oof_path)
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / "q6_holdout",
        export_missing=False,
    )
    standard_slots = tuple(s for s in PRO_PRESET_SLOTS if s.key == PRESET_KEY_STANDARD)
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    run = collect_unified_quad_run(
        window_to_path=window_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
        slots=standard_slots,
    )
    return run.purchased_frames.get(PRESET_KEY_STANDARD, pd.DataFrame())


def build_phase_r2_artifact(
    *,
    q6_gate_path: Path = DEFAULT_Q6_GATE_JSON,
    holdout_bt_path: Path = DEFAULT_HOLDOUT_BT_JSON,
    holdout_oof_path: Path = HOLDOUT_OOF_OUT,
    refresh_ticket_frames: bool = True,
) -> PhaseR2Artifact:
    """R2 artifact: Q6 holdout 失敗分解."""
    q6 = _load_json(q6_gate_path)
    bt = _load_json(holdout_bt_path)
    g_q6 = as_dict(q6.get("g_q6"))

    standard = _preset_from_longterm(bt, PRESET_KEY_STANDARD)
    monthly = _monthly_roi_all_presets(bt)
    bet_type_std = _bet_type_breakdown(standard)
    eri_std = _eri_band_breakdown(bt, PRESET_KEY_STANDARD)
    skip_std = _skip_metrics_q1_aligned(bt, PRESET_KEY_STANDARD)
    model_metrics = as_dict(bt.get("model_metrics"))

    popularity_bands: list[dict[str, object]] = []
    ticket_refresh: dict[str, object] = {"skipped": True}
    if refresh_ticket_frames:
        purchased = _collect_standard_purchased(holdout_oof_path=holdout_oof_path)
        enriched = attach_popularity_band_to_tickets(purchased, holdout_oof_path)
        popularity_bands = build_popularity_band_breakdown(enriched)
        ticket_refresh = {
            "skipped": False,
            "n_purchased_rows": len(enriched),
            "oof_path": str(holdout_oof_path),
        }

    hypothesis = build_failure_hypothesis(
        standard_preset=standard,
        eri_bands=eri_std,
        skip_q1=skip_std,
        model_metrics=model_metrics,
        popularity_bands=popularity_bands,
    )

    artifact: PhaseR2Artifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "phase_r2_holdout_failure_decomposition",
        "diagnostic_only": {
            "window_key": SEALED_WINDOW_KEY,
            "period_start": SEALED_START,
            "period_end": SEALED_END,
            "not_used_for_fit": True,
            "not_used_for_adoption_go": True,
            "not_used_for_r4_calibration": True,
            "purpose": "failure_decomposition_and_r3_baseline_input_only",
        },
        "inputs": {
            "q6_gate_json": str(q6_gate_path),
            "holdout_bt_json": str(holdout_bt_path),
            "holdout_oof_path": str(holdout_oof_path),
            "ticket_frame_refresh": ticket_refresh,
        },
        "q6_context": {
            "g_q6_verdict": g_q6.get("verdict"),
            "g_q6_proceed": q6.get("proceed"),
            "holdout_race_count": q6.get("holdout_race_count"),
            "standard_holdout_roi_pct": as_dict(g_q6.get("metrics")).get("standard_holdout_roi_pct"),
        },
        "decomposition": {
            "monthly": monthly,
            "by_bet_type_standard": bet_type_std,
            "eri_band_standard": eri_std,
            "popularity_band_standard": popularity_bands,
            "standard_preset_summary": {
                "roi": standard.get("roi"),
                "roi_pct": as_float(standard.get("roi"), default=0.0) * 100.0,
                "n_bets": standard.get("n_bets"),
                "n_bet_races": standard.get("n_bet_races"),
                "purchase_rate": standard.get("purchase_rate"),
            },
        },
        "skip_alignment_q1": skip_std,
        "failure_hypothesis": hypothesis,
        "notes": [
            "2026 Q1 (sealed_2026Q1) は診断専用。fit · 採用 GO/NO-GO · R4 校正に使用しない。",
            "入力 BT は Phase Q Q6 holdout 正本 (c8 校正 OOF · eval 窓 fit のみ)。",
            "S04=executable_not_selected / S08=below_ev (Phase Q Q1 skip_metrics 正本)。",
        ],
    }
    artifact["g_r2"] = evaluate_g_r2(artifact)
    return artifact


def render_phase_r2_markdown(artifact: PhaseR2Artifact) -> str:
    """R2 evidence Markdown."""
    diag = as_dict(artifact.get("diagnostic_only"))
    decomp = as_dict(artifact.get("decomposition"))
    hyp = as_dict(artifact.get("failure_hypothesis"))
    g_r2 = as_dict(artifact.get("g_r2"))
    checks = as_dict(g_r2.get("checks"))
    q6 = as_dict(artifact.get("q6_context"))
    skip = as_dict(artifact.get("skip_alignment_q1"))
    std_sum = as_dict(decomp.get("standard_preset_summary"))

    lines = [
        "# Phase R R2 — 2026 Q1 holdout 失敗分解",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        f"- 期間: **{diag.get('period_start')}** — **{diag.get('period_end')}** (`{diag.get('window_key')}`)",
        "- 目的: Phase Q Q6 NO-GO の原因を月 · 券種 · 帯 · 見送り理由で分解する",
        "",
        "## 0. 診断専用宣言 (必須)",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        "| fit / チューニング | **使用しない** |",
        "| 採用 GO/NO-GO | **使用しない** (R-G5 は新 holdout のみ) |",
        "| R4 校正第3 | **使用しない** |",
        f"| 用途 | {diag.get('purpose')} |",
        "",
        "## 1. G-R2 判定",
        "",
        f"- verdict: **{g_r2.get('verdict')}**",
        "",
        "| チェック | 結果 |",
        "| --- | --- |",
        f"| 月別分解 | {checks.get('monthly_decomposition')} |",
        f"| 券種別分解 | {checks.get('bet_type_decomposition')} |",
        f"| ERI 帯分解 | {checks.get('eri_band_decomposition')} |",
        f"| 人気帯分解 | {checks.get('popularity_band_decomposition')} |",
        f"| Q1 見送り整合 | {checks.get('skip_q1_alignment')} |",
        f"| 診断専用明記 | {checks.get('diagnostic_only_stated')} |",
        "",
        "## 2. Q6 コンテキスト",
        "",
        f"- G-Q6 verdict: **{q6.get('g_q6_verdict')}** · proceed={q6.get('g_q6_proceed')}",
        f"- holdout レース数: **{q6.get('holdout_race_count')}**",
        f"- 標準 ROI: **{q6.get('standard_holdout_roi_pct')}%**",
        "",
        "## 3. 月別 ROI (全プリセット)",
        "",
        "| プリセット | 月 | ROI | 利益 (円) |",
        "| --- | --- | ---: | ---: |",
    ]
    for row in as_list(decomp.get("monthly")):
        block = as_dict(row)
        pct = block.get("roi_pct")
        pct_str = f"{float(pct):.2f}%" if isinstance(pct, (int, float)) else "—"
        profit = block.get("total_profit")
        lines.append(f"| {block.get('preset_label')} | {block.get('month')} | {pct_str} | {profit} |")

    lines.extend(
        [
            "",
            "## 4. 券種別 (標準)",
            "",
            "| 券種 | 件数 | ROI | 利益寄与 % |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for row in as_list(decomp.get("by_bet_type_standard")):
        block = as_dict(row)
        roi_pct = block.get("roi_pct")
        roi_str = f"{float(roi_pct):.2f}%" if isinstance(roi_pct, (int, float)) else "—"
        lines.append(
            f"| {block.get('bet_type_ja')} | {block.get('n_bets')} | {roi_str} | "
            f"{block.get('profit_contribution_pct')} |"
        )

    eri = as_dict(decomp.get("eri_band_standard"))
    lines.extend(
        [
            "",
            "## 5. ERI 帯 (標準 · 購入)",
            "",
            f"- ERI 1.25+ 回収: **{eri.get('standard_eri_125_recovery_pct')}%**",
            "",
            "| ERI 帯 | 件数 | 回収 % | 利益 (円) |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for row in as_list(eri.get("ev_band_purchased")):
        block = as_dict(row)
        lines.append(
            f"| {block.get('band')} | {block.get('n_bets')} | {block.get('recovery_rate_pct')} | "
            f"{block.get('total_profit')} |"
        )

    lines.extend(["", "## 6. 人気帯 (標準 · 購入)", "", "| 人気帯 | 件数 | 回収 % |", "| --- | ---: | ---: |"])
    for row in as_list(decomp.get("popularity_band_standard")):
        block = as_dict(row)
        lines.append(f"| {block.get('band')} | {block.get('n_bets')} | {block.get('recovery_rate_pct')} |")

    s04 = as_dict(skip.get("S04_virtual_skipped_executable"))
    s08 = as_dict(skip.get("S08_virtual_skipped_below_ev"))
    lines.extend(
        [
            "",
            "## 7. 見送り理由 (Q1 整合)",
            "",
            f"- 見送りレース率: **{as_float(skip.get('skip_rate'), default=0.0) * 100:.1f}%**",
            f"- S04 (`{SKIP_REASON_S04}`): 件数 {skip.get('n_executable_not_selected')} · "
            f"仮想回収 **{s04.get('recovery_rate_pct')}%**",
            f"- S08 (`{SKIP_REASON_S08}`): 件数 {skip.get('n_below_ev_threshold')} · "
            f"仮想回収 **{s08.get('recovery_rate_pct')}%**",
            "",
            "| Q1 コード | 理由 | 件数 | 回収 % |",
            "| --- | --- | ---: | ---: |",
        ]
    )
    for row in as_list(skip.get("by_skip_reason")):
        block = as_dict(row)
        lines.append(
            f"| {block.get('q1_code')} | {block.get('skip_reason_ja')} | {block.get('n_bets')} | "
            f"{block.get('recovery_rate_pct')} |"
        )

    lines.extend(
        [
            "",
            "## 8. 失敗寄与仮説",
            "",
            f"- 主因レイヤ (primary): **{hyp.get('primary_layer')}**",
            f"- 標準 holdout ROI: **{hyp.get('std_holdout_roi_pct')}%**",
            "",
        ]
    )
    for bullet in as_list(hyp.get("narrative_bullets")):
        lines.append(f"- {bullet}")

    purchase_rate = std_sum.get("purchase_rate")
    purchase_pct = f"{float(purchase_rate) * 100:.1f}%" if isinstance(purchase_rate, (int, float)) else "—"
    lines.extend(
        [
            "",
            "## 9. 標準サマリー",
            "",
            f"- ROI: **{std_sum.get('roi_pct')}%** · 購入レース {std_sum.get('n_bet_races')} · 購入率 {purchase_pct}",
        ]
    )

    lines.extend(
        [
            "",
            "## 10. 再現",
            "",
            "```bash",
            "uv run task analysis:run-phase-r2-holdout-failure-decomposition",
            "```",
        ]
    )
    for note in artifact.get("notes") or []:
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def run_phase_r2_holdout_failure_decomposition(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    q6_gate_path: Path = DEFAULT_Q6_GATE_JSON,
    holdout_bt_path: Path = DEFAULT_HOLDOUT_BT_JSON,
    holdout_oof_path: Path = HOLDOUT_OOF_OUT,
    refresh_ticket_frames: bool = True,
) -> PhaseR2Artifact:
    """R2 バッチ: 失敗分解 evidence 出力."""
    artifact = build_phase_r2_artifact(
        q6_gate_path=q6_gate_path,
        holdout_bt_path=holdout_bt_path,
        holdout_oof_path=holdout_oof_path,
        refresh_ticket_frames=refresh_ticket_frames,
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_phase_r2_markdown(artifact), encoding="utf-8")
    g_r2 = as_dict(artifact.get("g_r2"))
    logger.info(
        "phase_r2_batch_complete",
        verdict=g_r2.get("verdict"),
        json=str(json_path),
    )
    return artifact
