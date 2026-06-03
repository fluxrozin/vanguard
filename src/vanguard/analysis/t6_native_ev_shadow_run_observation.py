"""Phase M 日次 shadow 観測メトリクスの抽出・横断集約.

ROI を主目的とせず、pre-race / settlement artifact から監査メトリクスを蓄積する。
adoption / 本番投入 / 実購入ロジック変更ではない。
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.t6_native_ev_shadow_run_execution import (
    APPROACH,
    APPROACH_VERSION,
    DEFAULT_SETTLEMENT_DIR,
    PLAN_REF,
    PreRaceArtifact,
    load_pre_race_artifact,
)

DEFAULT_ROLLUP_DIR = Path("artifacts/monitoring/shadow_run")
DEFAULT_ROLLUP_JSON = DEFAULT_ROLLUP_DIR / "phase_m_observation_rollup_latest.json"
DEFAULT_ROLLUP_MD = Path("docs/analysis/evidence/t6_native_ev_shadow_observation_rollup_latest.md")

_SETTLEMENT_NAME_RE = re.compile(r"^t6_native_ev_shadow_settlement_(\d{8})\.json$")


def _run_date_from_path(path: Path) -> str:
    match = _SETTLEMENT_NAME_RE.match(path.name)
    if match is None:
        msg = f"unexpected settlement artifact name: {path.name}"
        raise ValueError(msg)
    return match.group(1)


def list_settlement_artifact_paths(
    settlement_dir: Path | None = None,
) -> list[Path]:
    """settlement ディレクトリ内の Phase M artifact を run_date 昇順で返す."""
    root = settlement_dir or DEFAULT_SETTLEMENT_DIR
    if not root.is_dir():
        return []
    paths = [p for p in root.iterdir() if p.is_file() and _SETTLEMENT_NAME_RE.match(p.name)]
    return sorted(paths, key=_run_date_from_path)


def load_settlement_artifact(path: Path) -> dict[str, object]:
    """settlement artifact JSON を読み込む."""
    return json.loads(path.read_text(encoding="utf-8"))


def extract_observation_metrics(
    settlement: dict[str, object],
    *,
    pre_race: PreRaceArtifact | None = None,
) -> dict[str, object]:
    """1 回分の settlement から日次観測メトリクスを抽出する."""
    m04_audit = as_dict(settlement.get("m04_audit"))
    audit_flags = as_dict(m04_audit.get("audit_flags"))
    m04_verdict = as_dict(settlement.get("m04_verdict"))
    operational = as_dict(settlement.get("operational_checks"))
    scenarios = as_dict(settlement.get("scenarios"))

    l1 = as_dict(scenarios.get("L1_wide_core_top3_shadow"))
    l2 = as_dict(scenarios.get("L2_combined_conservative_shadow"))

    l2_payout = as_dict(l2.get("payout_sensitivity"))
    l1_skipped = as_float(l1.get("skipped_opportunity_roi"))
    l2_skipped = as_float(l2.get("skipped_opportunity_roi"))
    skipped_delta: float | None = None
    if l1_skipped is not None and l2_skipped is not None:
        skipped_delta = l2_skipped - l1_skipped

    tickets = as_list(pre_race.get("tickets")) if pre_race else []
    purchase_false_rate = (
        sum(1 for t in tickets if as_dict(t).get("purchase_executed") is False) / len(tickets) if tickets else None
    )

    return {
        "run_date": settlement.get("run_date"),
        "generated_at": settlement.get("generated_at"),
        "m04_verdict": m04_verdict.get("m04_verdict"),
        "adoption": m04_verdict.get("adoption"),
        "operational_all_passed": operational.get("all_passed"),
        "join_coverage_pct": audit_flags.get("settlement_join_coverage_pct"),
        "purchase_executed_false_rate": purchase_false_rate,
        "scenario_hash_consistent": audit_flags.get("scenario_hash_consistent"),
        "input_data_hash": settlement.get("input_data_hash"),
        "scenario_definition_hash": settlement.get("scenario_definition_hash"),
        "l2_n_tickets": l2.get("n_tickets"),
        "l2_n_races": l2.get("n_races"),
        "l2_ticket_roi": l2.get("ticket_roi"),
        "l2_roi_delta_vs_l0": l2.get("roi_delta_vs_baseline"),
        "l2_max_drawdown": l2.get("max_drawdown"),
        "l1_max_drawdown": l1.get("max_drawdown"),
        "l2_vs_l1_skipped_opportunity_delta": skipped_delta,
        "l2_top1_hit_profit_share": l2_payout.get("top1_hit_profit_share"),
        "pre_race_artifact_path": settlement.get("pre_race_artifact_path"),
        "settlement_artifact_path": str(settlement.get("_artifact_path", "")),
    }


def build_observation_rollup(
    settlement_paths: list[Path] | None = None,
    *,
    settlement_dir: Path | None = None,
) -> dict[str, object]:
    """複数 run の観測メトリクスを横断集約する."""
    paths = settlement_paths if settlement_paths is not None else list_settlement_artifact_paths(settlement_dir)
    rows: list[dict[str, object]] = []
    for path in paths:
        settlement = load_settlement_artifact(path)
        settlement["_artifact_path"] = str(path)
        pre_race: PreRaceArtifact | None = None
        pre_path_raw = settlement.get("pre_race_artifact_path")
        if isinstance(pre_path_raw, str) and pre_path_raw:
            pre_path = Path(pre_path_raw)
            if pre_path.is_file():
                pre_race = load_pre_race_artifact(pre_path)
        row = extract_observation_metrics(settlement, pre_race=pre_race)
        row["settlement_artifact_path"] = str(path)
        rows.append(row)

    n_pass = sum(1 for r in rows if r.get("operational_all_passed") is True)
    join_values = [as_float(r.get("join_coverage_pct")) for r in rows]
    join_values_clean = [v for v in join_values if v is not None]
    l2_coverage = [as_int(r.get("l2_n_tickets")) or 0 for r in rows]

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "plan_ref": PLAN_REF,
        "phase": "M_observation_rollup",
        "n_runs": len(rows),
        "summary": {
            "operational_pass_runs": n_pass,
            "operational_pass_rate": (n_pass / len(rows)) if rows else None,
            "min_join_coverage_pct": min(join_values_clean) if join_values_clean else None,
            "min_l2_n_tickets": min(l2_coverage) if l2_coverage else None,
            "latest_run_date": rows[-1].get("run_date") if rows else None,
            "latest_m04_verdict": rows[-1].get("m04_verdict") if rows else None,
        },
        "runs": rows,
        "note": "observation metrics only; not adoption",
    }


def save_observation_rollup(rollup: dict[str, object], json_path: Path) -> None:
    """観測 rollup JSON を保存する."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(rollup, ensure_ascii=False, indent=2), encoding="utf-8")


def render_observation_rollup_markdown(rollup: dict[str, object]) -> str:
    """観測 rollup の evidence Markdown を生成する."""
    summary = as_dict(rollup.get("summary"))
    lines = [
        "# Phase M: shadow observation rollup (latest)",
        "",
        f"- generated_at: `{rollup.get('generated_at')}`",
        f"- plan: `{rollup.get('plan_ref')}`",
        f"- n_runs: {rollup.get('n_runs')}",
        "",
        "## Disclaimer",
        "",
        "> Observation metrics only. Not adoption. No purchase logic change.",
        "",
        "## Summary",
        "",
        f"- operational_pass_runs: {summary.get('operational_pass_runs')}/{rollup.get('n_runs')}",
        f"- min_join_coverage_pct: {summary.get('min_join_coverage_pct')}",
        f"- min_l2_n_tickets: {summary.get('min_l2_n_tickets')}",
        f"- latest_run_date: `{summary.get('latest_run_date')}`",
        f"- latest_m04_verdict: `{summary.get('latest_m04_verdict')}`",
        "",
        "## Runs",
        "",
        "| run_date | operational | join % | L2 tickets | L2 ROI | Δ L0 | L2 vs L1 skipped Δ |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in as_list(rollup.get("runs")):
        item = as_dict(row)
        roi = as_float(item.get("l2_ticket_roi"))
        delta = as_float(item.get("l2_roi_delta_vs_l0"))
        skipped = as_float(item.get("l2_vs_l1_skipped_opportunity_delta"))
        roi_s = f"{roi:.1%}" if roi is not None else "—"
        delta_s = f"{delta:+.1%}" if delta is not None else "—"
        skipped_s = f"{skipped:+.1%}" if skipped is not None else "—"
        lines.append(
            f"| {item.get('run_date')} | {item.get('operational_all_passed')} | "
            f"{item.get('join_coverage_pct')} | {item.get('l2_n_tickets')} | {roi_s} | {delta_s} | {skipped_s} |"
        )
    lines.append("")
    return "\n".join(lines)
