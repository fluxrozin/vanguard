"""Doctrine Gate 1 層 A forward 進捗を週次 JSON から集計する."""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from vanguard.analysis.doctrine_layer_a_config import (
    ADOPTION_GATE_MAX_DRAWDOWN_MIN,
    ADOPTION_GATE_N_BETS_MIN,
    ADOPTION_GATE_ROI_MIN,
    DOCTRINE_FORWARD_WEEKS,
    MVP_WEEKLY_DIR,
    P1_SHADOW_N_BETS_DIFF_PCT_MAX,
    P1_SHADOW_ROI_DIFF_PCT_MAX,
    P13_MIN_CONSECUTIVE_WEEKS,
)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _to_int(value: object, *, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def adoption_gate_pass(summary: dict[str, Any]) -> bool:
    roi = _to_float(summary.get("roi_proxy_corrected"))
    dd = _to_float(summary.get("max_drawdown"))
    n_bets = _to_int(summary.get("n_bets"))
    return roi >= ADOPTION_GATE_ROI_MIN and dd >= ADOPTION_GATE_MAX_DRAWDOWN_MIN and n_bets >= ADOPTION_GATE_N_BETS_MIN


def p1_shadow_pass(diff: Mapping[str, Any]) -> bool:
    roi_diff = abs(_to_float(diff.get("roi_proxy_diff_pct")))
    bets_diff = abs(_to_float(diff.get("n_bets_diff_pct")))
    dd_diff = _to_float(diff.get("max_drawdown_diff"))
    return roi_diff <= P1_SHADOW_ROI_DIFF_PCT_MAX and bets_diff <= P1_SHADOW_N_BETS_DIFF_PCT_MAX and dd_diff <= 0.0


def _week_status(*, week_label: str, mvp_dir: Path) -> dict[str, Any]:
    prod_path = mvp_dir / f"{week_label}.json"
    shadow_path = mvp_dir / f"{week_label}_shadow_kelly_full.json"
    diff_path = mvp_dir / f"{week_label}_staking_mode_shadow_diff.json"

    status: dict[str, Any] = {
        "week_label": week_label,
        "prod_weekly_exists": prod_path.is_file(),
        "shadow_weekly_exists": shadow_path.is_file(),
        "shadow_diff_exists": diff_path.is_file(),
        "adoption_gate_pass": False,
        "p1_shadow_pass": False,
        "doctrine_alignment_present": False,
    }

    if prod_path.is_file():
        prod = _load_json(prod_path)
        status["adoption_gate_pass"] = adoption_gate_pass(prod)
        status["roi_proxy_corrected"] = _to_float(prod.get("roi_proxy_corrected"))
        status["max_drawdown"] = _to_float(prod.get("max_drawdown"))
        status["n_bets"] = _to_int(prod.get("n_bets"))
        alignment = prod.get("doctrine_alignment")
        status["doctrine_alignment_present"] = isinstance(alignment, dict) and bool(alignment)

    if diff_path.is_file():
        status["p1_shadow_pass"] = p1_shadow_pass(_load_json(diff_path))
    elif prod_path.is_file() and shadow_path.is_file():
        from vanguard.analysis.doctrine_shadow_diff import build_staking_mode_shadow_diff

        prod = _load_json(prod_path)
        shadow = _load_json(shadow_path)
        diff = build_staking_mode_shadow_diff(
            prod={
                "roi_proxy_corrected": _to_float(prod.get("roi_proxy_corrected")),
                "max_drawdown": _to_float(prod.get("max_drawdown")),
                "n_bets": _to_int(prod.get("n_bets")),
            },
            kelly_full={
                "roi_proxy_corrected": _to_float(shadow.get("roi_proxy_corrected")),
                "max_drawdown": _to_float(shadow.get("max_drawdown")),
                "n_bets": _to_int(shadow.get("n_bets")),
            },
        )
        status["p1_shadow_pass"] = p1_shadow_pass(diff)

    return status


def summarize_gate1_forward(*, mvp_dir: Path = MVP_WEEKLY_DIR) -> dict[str, Any]:
    weeks = [_week_status(week_label=label, mvp_dir=mvp_dir) for label in DOCTRINE_FORWARD_WEEKS.values()]

    alignment_streak = 0
    for row in weeks:
        if row.get("doctrine_alignment_present"):
            alignment_streak += 1
        else:
            alignment_streak = 0

    shadow_pass_weeks = sum(1 for row in weeks if row.get("p1_shadow_pass"))
    prod_exists = sum(1 for row in weeks if row.get("prod_weekly_exists"))

    return {
        "doctrine_forward_weeks": DOCTRINE_FORWARD_WEEKS,
        "weeks": weeks,
        "summary": {
            "prod_forward_weeks_completed": prod_exists,
            "p1_shadow_pass_weeks": shadow_pass_weeks,
            "p13_alignment_streak": alignment_streak,
            "p13_gate_ready": alignment_streak >= P13_MIN_CONSECUTIVE_WEEKS,
            "gate1_layer_a_started": prod_exists > 0,
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 1 層 A forward 進捗集計")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json"),
    )
    parser.add_argument("--mvp-weekly-dir", type=Path, default=MVP_WEEKLY_DIR)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    payload = summarize_gate1_forward(mvp_dir=args.mvp_weekly_dir)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
