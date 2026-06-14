#!/usr/bin/env python3
"""2026 劣化 · 月次ゲート年次見直し."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.stage1_deploy_2026_gate_annual_review import (
    DEFAULT_BASELINE_CACHE,
    DEFAULT_FPA010_CACHE,
    DEFAULT_OUTPUT_ROOT,
    run_2026_gate_annual_review,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_FPA010_REMEDIATION_CONFIG

logger = structlog.get_logger()

REVIEW_ID = "20260614_stage1_deploy_2026_gate_annual_review"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="2026 劣化 · 月次ゲート年次見直し")
    parser.add_argument("--baseline-cache", type=Path, default=DEFAULT_BASELINE_CACHE)
    parser.add_argument("--fpa010-cache", type=Path, default=DEFAULT_FPA010_CACHE)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_FPA010_REMEDIATION_CONFIG)
    parser.add_argument(
        "--skip-milp-replay",
        action="store_true",
        help="FPA010 購入キャッシュがあれば MILP 再収集を省略",
    )
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _fmt_pct(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.2f}%"
    return "—"


def _write_review(path: Path, artifact: dict[str, object]) -> Path:
    conclusions = artifact.get("conclusions")
    conc = cast(dict[str, object], conclusions) if isinstance(conclusions, dict) else {}
    decomp_raw = artifact.get("decomposition_2026_ytd")
    decomp = cast(dict[str, object], decomp_raw) if isinstance(decomp_raw, dict) else {}
    halt_raw = artifact.get("halt_candidates")
    halt = cast(dict[str, object], halt_raw) if isinstance(halt_raw, dict) else {}
    scenarios = artifact.get("counterfactual_scenarios")
    scenario_rows = scenarios if isinstance(scenarios, list) else []
    monthly = artifact.get("monthly_yoy_baseline")
    monthly_rows = monthly if isinstance(monthly, list) else []
    milp_monthly = artifact.get("milp_monthly_comparison")
    milp_rows = milp_monthly if isinstance(milp_monthly, list) else []
    actions = conc.get("recommended_actions")
    action_lines = actions if isinstance(actions, list) else []

    static_overlap = "重ならない" if halt.get("static_08_09_valid_for_2026") else "重なる"
    lines = [
        "# 2026 劣化 — 月次ゲート年次見直し",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{REVIEW_ID}` |",
        f"| 生成 | {artifact.get('generated_at')} |",
        "| 方法 | FPA009 購入のカウンターファクト + FPA010 MILP 購入比較 |",
        f"| JSON | `{artifact.get('json_path')}` |",
        "",
        "## 0. 結論",
        "",
        f"- 判定: **`{conc.get('verdict')}`** — 本番反映不可",
        f"- 2026 劣化の主因: **{conc.get('primary_driver')}** "
        f"(MILP 再選別効果 **{decomp.get('milp_reselection_effect_pt')} pt**)",
        f"- 同一購入に FPA010 ゲートを当てた 2026 YTD: "
        f"**{_fmt_pct(decomp.get('counterfactual_fpa010_global_2026_ytd_pct'))}** "
        f"(baseline {_fmt_pct(decomp.get('baseline_fpa009_2026_ytd_pct'))})",
        f"- FPA010 MILP 2026 YTD: **{_fmt_pct(decomp.get('milp_fpa010_2026_ytd_pct'))}**",
        f"- 静止 8〜9 月停止は 2026 弱点月と **{static_overlap}**",
        "",
        "### 推奨アクション",
        "",
    ]
    for item in action_lines:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "## 1. 2026 YTD 分解",
            "",
            "| 層 | 2026 YTD 回収率 | 備考 |",
            "| --- | ---: | --- |",
            f"| FPA009 baseline (MILP) | {_fmt_pct(decomp.get('baseline_fpa009_2026_ytd_pct'))} | ゲートなし |",
            f"| カウンターファクト FPA010 ゲート (全年) | "
            f"{_fmt_pct(decomp.get('counterfactual_fpa010_global_2026_ytd_pct'))} | 購入後フィルタ |",
            f"| カウンターファクト FPA010 ゲート (2025 のみ) | "
            f"{_fmt_pct(decomp.get('counterfactual_fpa010_2025_only_2026_ytd_pct'))} | 年次限定 |",
            f"| FPA010 MILP 組込み | {_fmt_pct(decomp.get('milp_fpa010_2026_ytd_pct'))} | 監査正本 |",
            f"| MILP 再選別効果 | {decomp.get('milp_reselection_effect_pt')} pt | カウンターファクトとの差 |",
            "",
            "## 2. カウンターファクト · 年次限定シナリオ",
            "",
            "| シナリオ | 全体 % | 2025通年 % | 2026 YTD % | Q3 % |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in scenario_rows:
        if not isinstance(row, dict):
            continue
        r = cast(dict[str, object], row)
        lines.append(
            f"| {r.get('label')} | "
            f"{_fmt_pct(r.get('overall_recovery_rate_pct'))} | "
            f"{_fmt_pct(r.get('year_2025_recovery_rate_pct'))} | "
            f"{_fmt_pct(r.get('year_2026_ytd_recovery_rate_pct'))} | "
            f"{_fmt_pct(r.get('q_2025_q3_recovery_rate_pct'))} |"
        )

    lines.extend(
        [
            "",
            "## 3. 月次 YoY (FPA009 baseline)",
            "",
            "| 月 | 2025 ROI % | 2025 点数 | 2026 ROI % | 2026 点数 | YoY Δ pt |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in monthly_rows:
        if not isinstance(row, dict):
            continue
        r = cast(dict[str, object], row)
        y2025 = cast(dict[str, object], r.get("2025") or {})
        y2026 = cast(dict[str, object], r.get("2026") or {})
        lines.append(
            f"| {r.get('month_label')} | "
            f"{_fmt_pct(y2025.get('recovery_rate_pct'))} | {y2025.get('n_bets')} | "
            f"{_fmt_pct(y2026.get('recovery_rate_pct'))} | {y2026.get('n_bets')} | "
            f"{r.get('yoy_delta_pt') if r.get('yoy_delta_pt') is not None else '—'} |"
        )

    lines.extend(
        [
            "",
            "## 4. MILP 再選別 — 2026 月次 (baseline → FPA010 MILP)",
            "",
            "| 月 | baseline 2026 % | MILP 2026 % | Δ pt | baseline 点数 | MILP 点数 |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in milp_rows:
        if not isinstance(row, dict):
            continue
        r = cast(dict[str, object], row)
        b26 = cast(dict[str, object], r.get("baseline_2026") or {})
        m26 = cast(dict[str, object], r.get("milp_2026") or {})
        if as_int(b26.get("n_bets")) == 0 and as_int(m26.get("n_bets")) == 0:
            continue
        delta = r.get("milp_vs_baseline_2026_delta_pt")
        delta_text = delta if delta is not None else "—"
        lines.append(
            f"| {r.get('month_label')} | "
            f"{_fmt_pct(b26.get('recovery_rate_pct'))} | "
            f"{_fmt_pct(m26.get('recovery_rate_pct'))} | "
            f"{delta_text} | "
            f"{b26.get('n_bets')} | {m26.get('n_bets')} |"
        )

    lines.extend(
        [
            "",
            "## 5. 停止候補 (ROI < 80%)",
            "",
            "| 年 | 月 | ROI % | 点数 | 純利益 (円) |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
    )
    for year_key, year_label in (("2025", "2025"), ("2026", "2026")):
        candidates = halt.get(f"candidates_{year_key}")
        cand_list = candidates if isinstance(candidates, list) else []
        for item in cand_list:
            if not isinstance(item, dict):
                continue
            c = cast(dict[str, object], item)
            lines.append(
                f"| {year_label} | {c.get('month_label')} | "
                f"{_fmt_pct(c.get('recovery_rate_pct'))} | {c.get('n_bets')} | {c.get('total_profit_jpy')} |"
            )
    lines.extend(
        [
            "",
            f"- 両年共通の弱点月: {halt.get('overlap_months')}",
            f"- FPA010 固定停止 (8,9) と 2026 弱点の重なり: {halt.get('fpa010_overlap_with_2026_weak')}",
            "",
            "## 6. 再現",
            "",
            "```bash",
            "uv run task analysis:stage1-deploy-2026-gate-annual-review",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    artifact = run_2026_gate_annual_review(
        baseline_cache=args.baseline_cache,
        fpa010_cache=args.fpa010_cache,
        output_root=args.output_root,
        skip_milp_replay=args.skip_milp_replay,
        remediation_config_path=args.remediation_config,
    )
    review_path = _write_review(args.review_md, artifact)
    artifact["review_md_path"] = str(review_path)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("2026 ゲート年次見直しに失敗", error=str(exc))
        sys.exit(1)
