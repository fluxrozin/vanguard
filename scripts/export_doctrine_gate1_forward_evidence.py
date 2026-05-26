"""Gate 1 層 A forward 進捗を markdown evidence にエクスポートする."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from vanguard.analysis.doctrine_gate1_forward import summarize_gate1_forward


def _fmt_float(value: object, *, digits: int = 4) -> str:
    if value is None:
        return "—"
    if isinstance(value, (int, float)):
        return f"{float(value):.{digits}f}"
    return str(value)


def _fmt_bool(value: object) -> str:
    if value is True:
        return "✅"
    if value is False:
        return "❌"
    return "—"


def _fmt_zone_share(zone_share: dict[str, Any] | None) -> str:
    if not zone_share:
        return "—"
    return "/".join(f"{label}:{_fmt_float(zone_share.get(label), digits=2)}" for label in ("A", "B", "C"))


def render_gate1_forward_evidence(*, payload: dict[str, Any], generated_at: str) -> str:
    summary = payload.get("summary", {})
    weeks = payload.get("weeks", [])
    zone_share = payload.get("zone_share_forward", {})
    forward_map = payload.get("doctrine_forward_weeks", {})

    lines = [
        f"# Doctrine Integration Gate 1 — 層 A forward 進捗 — {generated_at[:10]}",
        "",
        "## 概要",
        "",
        "Plan §4.7 層 A (forward 正式判定) の週次進捗スナップショットである。"
        "本書は Gate 1 合議の **正式 evidence ではなく**、W1-W4 の消化状況を記録する中間証跡である。",
        "",
        "## forward 週マップ",
        "",
        "| Doctrine 週 | ISO 週 |",
        "| ----------- | ------ |",
    ]
    for doctrine_week, week_label in forward_map.items():
        lines.append(f"| {doctrine_week} | {week_label} |")

    lines.extend(
        [
            "",
            "## 集計サマリ",
            "",
            "| 項目 | 値 |",
            "| ---- | -- |",
            f"| 層 A 開始 | {_fmt_bool(summary.get('gate1_layer_a_started'))} |",
            f"| prod forward 週数 | {summary.get('prod_forward_weeks_completed', 0)} / 4 |",
            f"| P1 shadow PASS 週数 | {summary.get('p1_shadow_pass_weeks', 0)} / 4 |",
            f"| P13 alignment 連続 | {summary.get('p13_alignment_streak', 0)} 週 |",
            f"| P13 gate ready | {_fmt_bool(summary.get('p13_gate_ready'))} |",
            f"| P13 加速 (B2+A1) | {_fmt_bool(summary.get('p13_accelerated_ready'))} |",
            f"| P13 層 B 連続 | {summary.get('p13_layer_b_streak', 0)} 週 |",
            f"| P13 層 A 完了 | {summary.get('p13_layer_a_completed', 0)} 週 |",
            f"| zone_share 記録週数 | {summary.get('zone_share_forward_weeks', 0)} |",
            f"| zone_share anchor 内 | {summary.get('zone_share_within_anchor_weeks', 0)} |",
            "",
            "## 週次ステータス",
            "",
            "| Doctrine | 週 | prod | shadow | diff | 採用ゲート | P1 shadow | P13 | zone_share (A/B/C) | anchor |",
            "| -------- | -- | ---- | ------ | ---- | ---------- | --------- | --- | ------------------ | ------ |",
        ]
    )

    for doctrine_week, row in zip(forward_map.keys(), weeks, strict=True):
        zone = row.get("zone_share")
        lines.append(
            "| "
            + " | ".join(
                [
                    doctrine_week,
                    str(row.get("week_label", "")),
                    _fmt_bool(row.get("prod_weekly_exists")),
                    _fmt_bool(row.get("shadow_weekly_exists")),
                    _fmt_bool(row.get("shadow_diff_exists") or row.get("staking_mode_shadow_diff_present")),
                    _fmt_bool(row.get("adoption_gate_pass")),
                    _fmt_bool(row.get("p1_shadow_pass")),
                    _fmt_bool(row.get("doctrine_alignment_present")),
                    _fmt_zone_share(zone if isinstance(zone, dict) else None),
                    _fmt_bool(row.get("zone_share_within_anchor")),
                ]
            )
            + " |"
        )

    zone_summary = zone_share.get("summary", {})
    if zone_summary:
        lines.extend(
            [
                "",
                "## zone_share forward (観測専用)",
                "",
                "観測期は anchor 外れを Gate 不通過理由にしない (operations-guide §4.3.1)。",
                "",
                f"- 記録週数: {zone_summary.get('n_weeks', 0)}",
                f"- anchor 内: {zone_summary.get('within_anchor_weeks', 0)}",
                f"- anchor 外: {zone_summary.get('outside_anchor_weeks', 0)}",
            ]
        )

    lines.extend(
        [
            "",
            "## 生成元",
            "",
            "- `artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json`",
            "- `uv run task analysis:check-doctrine-gate1-forward`",
            "",
        ]
    )
    return "\n".join(lines)


def export_gate1_forward_evidence(
    *,
    mvp_weekly_dir: Path,
    output_json: Path,
    output_markdown: Path,
) -> dict[str, Any]:
    payload = summarize_gate1_forward(mvp_dir=mvp_weekly_dir)
    generated_at = datetime.now(tz=UTC).isoformat()
    payload["generated_at"] = generated_at

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    markdown = render_gate1_forward_evidence(payload=payload, generated_at=generated_at)
    output_markdown.parent.mkdir(parents=True, exist_ok=True)
    output_markdown.write_text(markdown, encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 1 層 A forward 進捗 evidence を markdown 出力する")
    parser.add_argument(
        "--mvp-weekly-dir",
        type=Path,
        default=Path("artifacts/monitoring/mvp_weekly"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json"),
    )
    parser.add_argument(
        "--output-markdown",
        type=Path,
        default=None,
        help="未指定時は docs/analysis/evidence/doctrine_integration_gate1_forward_<date>.md",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    date_tag = datetime.now(tz=UTC).strftime("%Y%m%d")
    output_markdown = args.output_markdown or Path(
        f"docs/analysis/evidence/doctrine_integration_gate1_forward_{date_tag}.md"
    )
    payload = export_gate1_forward_evidence(
        mvp_weekly_dir=args.mvp_weekly_dir,
        output_json=args.output_json,
        output_markdown=output_markdown,
    )
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))  # noqa: T201
    print(f"markdown: {output_markdown}")  # noqa: T201


if __name__ == "__main__":
    main()
