"""4 者統合 (標準 / v3 / v3.1 D3 / D3.1 D6) 指南書準拠レビュー artifact と MD."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_perf4 import compute_model_metrics_from_oof
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.standard_v3_backtest_review import (
    GUIDE_PATH,
    BacktestReviewArtifact,
    _attach_equity_svg_files,
    _compute_ece_from_calibration_bins,
    _guide_coverage_flags,
    compute_race_wise_auc_metrics,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import (
    UNIFIED_PRESET_SLOTS,
    UnifiedPresetSlot,
    build_unified_longterm_artifact,
    collect_unified_quad_run,
)

logger = structlog.get_logger()

REVIEW_APPROACH_VERSION = "standard_v3_unified_backtest_review_v1"

COLUMN_ORDER: tuple[tuple[str, str], ...] = tuple((s.key, s.label) for s in UNIFIED_PRESET_SLOTS)


def build_unified_backtest_review_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    slots: tuple[UnifiedPresetSlot, ...] = UNIFIED_PRESET_SLOTS,
) -> BacktestReviewArtifact:
    """4 者統合 BT + 指南書拡張指標 (各プリセット 1 パスのみ)."""
    cfg = config or LongtermRunConfig()
    run = collect_unified_quad_run(
        window_to_path=window_to_path,
        params_toml=params_toml,
        settlement_supplements=settlement_supplements,
        config=cfg,
        slots=slots,
    )
    longterm = build_unified_longterm_artifact(
        collection=run,
        params_toml=params_toml,
        config=cfg,
        slots=slots,
    )

    oof_paths = tuple(run.resolved.values())
    model_base = compute_model_metrics_from_oof(oof_paths=oof_paths)
    race_wise = compute_race_wise_auc_metrics(window_to_path=run.resolved)
    cal_bins = [
        as_dict(item)
        for item in as_list(model_base.get("calibration_bins"))
        if isinstance(model_base, dict) and isinstance(item, dict)
    ]
    ece = _compute_ece_from_calibration_bins(cal_bins)

    return cast(
        BacktestReviewArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach_version": REVIEW_APPROACH_VERSION,
            "guide_reference": GUIDE_PATH,
            "longterm": longterm,
            "model_metrics": {
                "horse_level": model_base,
                "race_wise_auc": race_wise,
                "calibration_ece": ece,
                "oof_ranking": compute_oof_ranking_metrics(oof_paths=oof_paths),
            },
            "skip_metrics": run.skip_metrics,
            "payout_concentration": run.payout_concentration,
            "preset_guide_analysis": run.preset_guide_analysis,
            "preset_extended": run.preset_extended,
            "guide_comparison_stats": run.guide_comparison_stats,
            "guide_coverage": _guide_coverage_flags(),
            "unified": True,
            "column_order": [list(pair) for pair in COLUMN_ORDER],
        },
    )


def _pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def _pct100(x: float) -> str:
    return f"{x:.2f}%"


def _fmt_roi(roi: float) -> str:
    return f"{roi * 100:.2f}%"


def _md_table_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _metrics_by_key(artifact: BacktestReviewArtifact) -> dict[str, dict[str, object]]:
    lt = as_dict(artifact.get("longterm"))
    out: dict[str, dict[str, object]] = {}
    for p_obj in as_list(lt.get("presets")):
        if isinstance(p_obj, dict):
            p = as_dict(p_obj)
            key = str(p.get("key", ""))
            if key:
                out[key] = p
    return out


def render_unified_work_review_markdown(artifact: BacktestReviewArtifact) -> str:
    """4 者統合 docs/review Markdown."""
    lt = as_dict(artifact.get("longterm"))
    by_key = _metrics_by_key(artifact)
    columns = list(COLUMN_ORDER)
    header_cells = ["項目", *[label for _, label in columns]]
    skip_all = as_dict(artifact.get("skip_metrics"))
    ext_all = as_dict(artifact.get("preset_extended"))
    pay_all = as_dict(artifact.get("payout_concentration"))
    comp = as_dict(lt.get("comparison"))
    model = as_dict(artifact.get("model_metrics"))
    horse = as_dict(model.get("horse_level"))
    agg = as_dict(horse.get("aggregate"))

    def m(key: str) -> dict[str, object]:
        return as_dict(by_key.get(key))

    def cell(key: str, field: str, *, fmt: str = "raw") -> str:
        row = m(key)
        val = row.get(field)
        if val is None:
            return "—"
        if fmt == "pct":
            return _pct(as_float(val))
        if fmt == "roi":
            return _fmt_roi(as_float(val))
        if fmt == "int":
            return f"{as_int(val):,}"
        if fmt == "float":
            return f"{as_float(val):.3f}"
        return str(val)

    lines = [
        "# 現行標準 / v3 / v3.1 (D3) / v3.1 (D6) 統合バックテストレビュー",
        "",
        "## 3. バックテストの前提定義 (指南書 §3)",
        "",
        "比較型レポート。**4 戦略は同一 OOF・同一レース予算**で固定する。",
        "",
        _md_table_row(["項目", "内容"]),
        _md_table_row(["---", "---"]),
        _md_table_row(["OOF 窓", str(lt.get("predictions", ""))]),
        _md_table_row(["合算レース数", str(lt.get("oof_race_count_total", ""))]),
        _md_table_row(["1レース予算", f"{lt.get('normalize_budget_jpy', '')} 円"]),
        _md_table_row(["指南書", f"`{artifact.get('guide_reference', GUIDE_PATH)}`"]),
        _md_table_row(["approach", str(artifact.get("approach_version", ""))]),
        "",
        "### 3.3 戦略別ルール",
        "",
        _md_table_row(["戦略", "パイプライン", "selector", "備考"]),
        _md_table_row(["---", "---", "---", "---"]),
        _md_table_row(["現行標準", "standard", "milp", "ゲートなし"]),
        _md_table_row(["v3", "candidate_standard_v3", "greedy", "gate4+800+or480+util0.82"]),
        _md_table_row(["v3.1 (D3)", "v3+ablation", "greedy", "低オッズ・弱EV帯除外 (A5+A6)"]),
        _md_table_row(["v3.1 (D6)", "v3+ablation", "greedy", "D3 + gate微緩和 (3票/400/450)"]),
        "",
        "> 標準のみ MILP。v3 系は greedy + 候補ゲート。v3.1 は帯フィルタ追加。",
        "",
        "---",
        "",
        "## 2. エグゼクティブサマリー (指南書 §2)",
        "",
        _md_table_row(header_cells),
        _md_table_row(["---", *["---:"] * len(columns)]),
        _md_table_row(["ROI (§5.1.5)", *[cell(k, "roi", fmt="roi") for k, _ in columns]]),
        _md_table_row(["純利益 (§5.1.3)", *[cell(k, "total_profit", fmt="int") for k, _ in columns]]),
        _md_table_row(["Max DD (§5.3)", *[cell(k, "max_drawdown", fmt="float") for k, _ in columns]]),
        _md_table_row(["購入率 (§5.4)", *[cell(k, "purchase_rate", fmt="pct") for k, _ in columns]]),
        _md_table_row(["ROI 優位", str(comp.get("winner_by_roi", "")), "", "", ""]),
        "",
        "---",
        "",
        "## 5.1 収益性指標 (指南書 §5.1)",
        "",
        _md_table_row(header_cells),
        _md_table_row(["---", *["---:"] * len(columns)]),
    ]

    for label, field, fmt in (
        ("総購入額", "total_bet", "int"),
        ("総払戻額", "total_return", "int"),
        ("純利益", "total_profit", "int"),
        ("ROI", "roi", "roi"),
        ("的中率", "hit_rate", "pct"),
        ("購入レース数", "n_bet_races", "int"),
        ("購入率", "purchase_rate", "pct"),
        ("Sharpe (日次)", "sharpe_ratio", "float"),
        ("月次プラス率", "monthly_positive_rate", "pct"),
    ):
        lines.append(_md_table_row([label, *[cell(k, field, fmt=fmt) for k, _ in columns]]))

    lines.extend(["", "---", "", "## 5.3 購入行動・リスク (指南書 §5.3)", ""])
    lines.append("")
    lines.append(_md_table_row(header_cells))
    lines.append(_md_table_row(["---", *["---:"] * len(columns)]))
    for label, field, fmt in (
        ("平均購入点数/購入レース", "mean_tickets_per_bet_race", "float"),
        ("平均予算消化率", "mean_budget_utilization", "pct"),
        ("Max DD", "max_drawdown", "float"),
        ("最長連敗 (レース)", "max_losing_streak_races", "raw"),
    ):
        lines.append(_md_table_row([label, *[cell(k, field, fmt=fmt) for k, _ in columns]]))

    lines.extend(["", "### 5.3.1 拡張リスク (Sortino / Calmar / VaR)", ""])
    lines.append("")
    lines.append(_md_table_row(header_cells))
    lines.append(_md_table_row(["---", *["---:"] * len(columns)]))
    for label, field in (
        ("Sortino", "sortino_ratio"),
        ("Calmar", "calmar_ratio"),
        ("VaR 95%", "var_95_pct"),
    ):
        cells = [label]
        for key, _ in columns:
            ext = as_dict(ext_all.get(key))
            risk = as_dict(ext.get("risk_advanced"))
            val = risk.get(field)
            if field.endswith("_pct") and isinstance(val, (int, float)):
                cells.append(f"{float(val):.2f}%")
            elif isinstance(val, (int, float)):
                cells.append(f"{float(val):.4f}")
            else:
                cells.append("—")
        lines.append(_md_table_row(cells))

    lines.extend(["", "---", "", "## 5.1.6 券種別 ROI (指南書 §5.1.6)", ""])
    lines.append("")
    bt_rows = as_list(comp.get("by_bet_type"))
    if bt_rows:
        lines.append(_md_table_row(["券種", *[label for _, label in columns]]))
        lines.append(_md_table_row(["---", *["---:"] * len(columns)]))
        for row_obj in bt_rows:
            if not isinstance(row_obj, dict):
                continue
            row = as_dict(row_obj)
            bt = str(row.get("bet_type_ja") or row.get("bet_type", ""))
            cells = [bt]
            for key, _ in columns:
                sub = as_dict(row.get(key))
                roi_val = sub.get("roi")
                cells.append(_fmt_roi(as_float(roi_val)) if isinstance(roi_val, (int, float)) else "—")
            lines.append(_md_table_row(cells))

    lines.extend(["", "---", "", "## 5.4 時系列窓別", ""])
    by_window = as_dict(lt.get("by_window"))
    if isinstance(by_window, dict):
        for wk, rows in by_window.items():
            lines.extend([f"### {wk}", ""])
            lines.append(_md_table_row(["戦略", "購入レース", "購入率", "ROI", "純利益"]))
            lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:"]))
            if isinstance(rows, list):
                for row_obj in rows:
                    if isinstance(row_obj, dict):
                        row = as_dict(row_obj)
                        lines.append(
                            _md_table_row(
                                [
                                    str(row.get("label") or row.get("key", "")),
                                    str(row.get("n_bet_races", "")),
                                    _pct(as_float(row.get("purchase_rate"))),
                                    _fmt_roi(as_float(row.get("roi"))),
                                    f"{as_int(row.get('total_profit')):,}",
                                ]
                            )
                        )
            lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 5.5 モデル性能 (OOF 共通)",
            "",
            _md_table_row(["指標", "合算"]),
            _md_table_row(["---", "---:"]),
            _md_table_row(["AUC-ROC (win)", str(agg.get("win_auc", "—"))]),
            _md_table_row(["Log Loss", str(agg.get("log_loss", "—"))]),
            "",
            "> モデル層は購入戦略差の前段。4 戦略で同一 OOF を共有する。",
            "",
            "---",
            "",
            "## 5.6 見送り品質 (指南書 §5.6)",
            "",
            _md_table_row(header_cells),
            _md_table_row(["---", *["---:"] * len(columns)]),
            _md_table_row(
                [
                    "見送り率",
                    *[
                        _pct(as_float(as_dict(skip_all.get(k)).get("skip_rate")))
                        if isinstance(skip_all.get(k), dict)
                        else "—"
                        for k, _ in columns
                    ],
                ]
            ),
        ]
    )

    virt_cells = ["見送り仮想回収 (§5.6.4)"]
    for key, _ in columns:
        sk = as_dict(skip_all.get(key))
        virt = as_dict(sk.get("virtual_skipped_executable"))
        rec = virt.get("recovery_rate_pct")
        virt_cells.append(_pct100(as_float(rec)) if isinstance(rec, (int, float)) else "—")
    lines.append(_md_table_row(virt_cells))

    lines.extend(["", "### 見送り理由別仮想回収 (§5.6.8)", ""])
    all_reasons: set[str] = set()
    reason_maps: dict[str, dict[str, dict[str, object]]] = {}
    for key, _ in columns:
        sk = as_dict(skip_all.get(key))
        rmap: dict[str, dict[str, object]] = {}
        for r_obj in as_list(sk.get("by_skip_reason")):
            if isinstance(r_obj, dict):
                r = as_dict(r_obj)
                reason = str(r.get("skip_reason", ""))
                rmap[reason] = r
                all_reasons.add(reason)
        reason_maps[key] = rmap
    lines.append("")
    lines.append(_md_table_row(["見送り理由", *[f"{label} 回収率" for _, label in columns]]))
    lines.append(_md_table_row(["---", *["---:"] * len(columns)]))
    for reason in sorted(all_reasons):
        cells = [reason]
        for key, _ in columns:
            sub = reason_maps.get(key, {}).get(reason, {})
            rec = sub.get("recovery_rate_pct")
            cells.append(_pct100(as_float(rec)) if isinstance(rec, (int, float)) else "—")
        lines.append(_md_table_row(cells))

    lines.extend(["", "### 一撃依存 (§5.1.10)", ""])
    lines.append(_md_table_row(header_cells))
    lines.append(_md_table_row(["---", *["---:"] * len(columns)]))
    lines.append(
        _md_table_row(
            [
                "Top1払戻寄与%",
                *[
                    _pct100(as_float(as_dict(pay_all.get(k)).get("top1_payout_share_pct")))
                    if isinstance(pay_all.get(k), dict)
                    else "—"
                    for k, _ in columns
                ],
            ]
        )
    )

    lines.extend(["", "---", "", "## 11. 結論サマリー (指南書 §11 抜粋)", ""])
    for key, label in columns:
        row = m(key)
        lines.append(
            f"- **{label}**: ROI {_fmt_roi(as_float(row.get('roi')))}、"
            f"純利益 {as_int(row.get('total_profit')):,} 円、"
            f"購入率 {_pct(as_float(row.get('purchase_rate')))}"
        )
    lines.extend(
        [
            "",
            f"- **ROI 最大**: {comp.get('winner_by_roi', '')}",
            "- **注意**: 標準 (MILP) と v3 系 (greedy) は selector が異なる。",
            "",
            "---",
            "",
            "## 12. 再実行",
            "",
            "```bash",
            "uv run task analysis:build-standard-v3-unified-backtest-review",
            "```",
            "",
            "JSON 正本: `artifacts/monitoring/standard_v3_unified_quad_20260602.json`",
            "",
        ]
    )
    return "\n".join(lines)


def save_unified_work_review_markdown(
    artifact: BacktestReviewArtifact,
    output_path: Path,
) -> tuple[Path, BacktestReviewArtifact]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    enriched = _attach_equity_svg_files(artifact, output_path=output_path)
    output_path.write_text(render_unified_work_review_markdown(enriched), encoding="utf-8")
    return output_path, enriched
