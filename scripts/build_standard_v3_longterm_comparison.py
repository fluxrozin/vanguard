"""現行標準 vs 候補 v3 の長期 OOF 決済 BT 比較 artifact を生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermComparisonArtifact,
    LongtermRunConfig,
    build_standard_v3_longterm_artifact,
    save_standard_v3_longterm_artifact,
)

DEFAULT_OUTPUT = Path("artifacts/monitoring/standard_v3_longterm_comparison_20260602.json")
DEFAULT_EVIDENCE_MD = Path("docs/analysis/evidence/standard_v3_longterm_comparison_20260602.md")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="現行標準 vs 候補 v3 の長期 BT 比較 (拡張指標)")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--write-md",
        type=Path,
        default=DEFAULT_EVIDENCE_MD,
        help="証跡 Markdown パス",
    )
    parser.add_argument("--no-md", action="store_true", help="Markdown 証跡を出力しない")
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument("--export-settlement", action="store_true")
    parser.add_argument("--force-settlement-export", action="store_true")
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    return parser.parse_args()


def _format_preset_row(m: dict[str, object]) -> str:
    if not m.get("available"):
        return f"| {m.get('key')} | — | — | — | — | — | — | — |"
    return (
        f"| {m.get('label')} | {m.get('n_bet_races')} | {as_float(m.get('purchase_rate')):.3f} | "
        f"{as_float(m.get('roi')):.4f} | {as_float(m.get('hit_rate')):.4f} | "
        f"{as_float(m.get('max_drawdown')):.3f} | "
        f"{as_float(m.get('mean_tickets_per_bet_race')):.2f} | "
        f"{as_float(m.get('mean_budget_utilization')):.3f} | "
        f"{as_float(m.get('sharpe_ratio')):.3f} |"
    )


def render_evidence_markdown(artifact: LongtermComparisonArtifact) -> str:
    """JSON artifact から証跡 Markdown を生成する."""
    presets = as_list(artifact.get("presets"))
    if len(presets) < 2:
        return "# 標準 vs v3 長期比較\n\nデータ不足\n"
    std_m = as_dict(presets[0]) if isinstance(presets[0], dict) else {}
    v3_m = as_dict(presets[1]) if isinstance(presets[1], dict) else {}
    comp = as_dict(artifact.get("comparison"))
    delta = as_dict(comp.get("delta_v3_minus_standard"))

    lines: list[str] = [
        "# 現行標準 vs 候補 v3 長期 OOF 決済 BT 比較",
        "",
        f"- 生成: `{artifact.get('generated_at')}`",
        f"- approach: `{artifact.get('approach_version')}`",
        f"- 予算正規化: `{artifact.get('normalize_budget_jpy')}` 円/レース",
        f"- OOF レース数 (合計): `{artifact.get('oof_race_count_total')}` ({artifact.get('oof_race_counts')})",
        "",
        str(artifact.get("note", "")),
        "",
        "## 合算 KPI",
        "",
        "| プリセット | 購入レース | 購入率 | ROI | 的中率 | Max DD | 平均点数 | 消化率 | Sharpe |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        _format_preset_row(std_m),
        _format_preset_row(v3_m),
        "",
        "## v3 - standard 差分",
        "",
        "| 指標 | 差分 |",
        "| --- | ---: |",
    ]
    for key, val in sorted(delta.items()):
        if isinstance(val, float):
            lines.append(f"| {key} | {val:.4f} |")
    lines.extend(
        [
            "",
            f"- ROI 優位: **{comp.get('winner_by_roi')}**",
            f"- DD 優位 (大きい方が良): **{comp.get('winner_by_drawdown')}**",
            "",
            "## 窓別",
            "",
        ]
    )
    by_window = as_dict(artifact.get("by_window"))
    for wk, rows_obj in by_window.items():
        lines.append(f"### {wk}")
        lines.append("")
        lines.append("| key | n_bet_races | ROI | Max DD | 購入率 |")
        lines.append("| --- | ---: | ---: | ---: | ---: |")
        for row_obj in as_list(rows_obj):
            if isinstance(row_obj, dict):
                row = as_dict(row_obj)
                if row.get("available"):
                    lines.append(
                        f"| {row.get('key')} | {row.get('n_bet_races')} | "
                        f"{as_float(row.get('roi')):.4f} | {as_float(row.get('max_drawdown')):.3f} | "
                        f"{as_float(row.get('purchase_rate')):.3f} |"
                    )
        lines.append("")
    lines.extend(
        [
            "## 詳細 JSON",
            "",
            "正本: `artifacts/monitoring/` 配下の出力ファイル(月次・券種別は JSON の `monthly` / `by_bet_type`)",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=args.settlement_dir,
        export_missing=bool(args.export_settlement or args.force_settlement_export),
        force_export=bool(args.force_settlement_export),
    )
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    artifact = build_standard_v3_longterm_artifact(
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
    )
    save_standard_v3_longterm_artifact(artifact, args.output_path)
    print(f"wrote {args.output_path}")  # noqa: T201
    if not args.no_md:
        args.write_md.parent.mkdir(parents=True, exist_ok=True)
        args.write_md.write_text(render_evidence_markdown(artifact), encoding="utf-8")
        print(f"wrote {args.write_md}")  # noqa: T201


if __name__ == "__main__":
    main()
