"""Doctrine Gate 1 層 A forward 進捗集計."""

from __future__ import annotations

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

DEFAULT_ZONE_SHARE_ANCHORS: dict[str, tuple[float, float]] = {
    "A": (0.10, 0.40),
    "B": (0.30, 0.70),
    "C": (0.00, 0.20),
}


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


def zone_share_within_anchor(
    zone_share: Mapping[str, Any],
    anchors: dict[str, tuple[float, float]] = DEFAULT_ZONE_SHARE_ANCHORS,
) -> bool:
    for label, (lo, hi) in anchors.items():
        share = _to_float(zone_share.get(label))
        if share < lo or share > hi:
            return False
    return True


def _extract_zone_share(prod: Mapping[str, Any]) -> dict[str, float] | None:
    top_level = prod.get("zone_share")
    if isinstance(top_level, dict) and top_level:
        return {str(k): _to_float(v) for k, v in top_level.items()}
    alignment = prod.get("doctrine_alignment")
    if isinstance(alignment, dict):
        nested = alignment.get("zone_share")
        if isinstance(nested, dict) and nested:
            return {str(k): _to_float(v) for k, v in nested.items()}
    return None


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
        zone_share = _extract_zone_share(prod)
        if zone_share is not None:
            status["zone_share"] = zone_share
            status["zone_share_within_anchor"] = zone_share_within_anchor(zone_share)
        staking_diff = prod.get("staking_mode_shadow_diff")
        if isinstance(staking_diff, dict) and staking_diff.get("available"):
            status["staking_mode_shadow_diff_present"] = True
            if not status.get("p1_shadow_pass"):
                status["p1_shadow_pass"] = p1_shadow_pass(staking_diff)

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
    zone_share_rows = [
        {
            "doctrine_week": doctrine_week,
            "week_label": row["week_label"],
            "zone_share": row.get("zone_share"),
            "within_anchor": row.get("zone_share_within_anchor"),
            "prod_weekly_exists": row.get("prod_weekly_exists"),
        }
        for doctrine_week, row in zip(DOCTRINE_FORWARD_WEEKS.keys(), weeks, strict=True)
        if row.get("zone_share") is not None
    ]
    within_anchor_weeks = sum(1 for row in zone_share_rows if row.get("within_anchor"))

    return {
        "doctrine_forward_weeks": DOCTRINE_FORWARD_WEEKS,
        "weeks": weeks,
        "zone_share_forward": {
            "anchor": {k: {"min": v[0], "max": v[1]} for k, v in DEFAULT_ZONE_SHARE_ANCHORS.items()},
            "weeks": zone_share_rows,
            "summary": {
                "n_weeks": len(zone_share_rows),
                "within_anchor_weeks": within_anchor_weeks,
                "outside_anchor_weeks": len(zone_share_rows) - within_anchor_weeks,
            },
        },
        "summary": {
            "prod_forward_weeks_completed": prod_exists,
            "p1_shadow_pass_weeks": shadow_pass_weeks,
            "p13_alignment_streak": alignment_streak,
            "p13_gate_ready": alignment_streak >= P13_MIN_CONSECUTIVE_WEEKS,
            "gate1_layer_a_started": prod_exists > 0,
            "zone_share_forward_weeks": len(zone_share_rows),
            "zone_share_within_anchor_weeks": within_anchor_weeks,
        },
    }
