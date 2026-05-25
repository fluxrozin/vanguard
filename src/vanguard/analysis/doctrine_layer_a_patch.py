"""Doctrine 層 A 週次 JSON への Shadow 差分パッチ."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vanguard.analysis.doctrine_shadow_diff import ShadowMetrics, build_staking_mode_shadow_diff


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


def _extract_metrics(summary: dict[str, Any]) -> ShadowMetrics:
    return {
        "roi_proxy_corrected": _to_float(summary.get("roi_proxy_corrected")),
        "max_drawdown": _to_float(summary.get("max_drawdown")),
        "n_bets": _to_int(summary.get("n_bets")),
    }


def build_staking_mode_shadow_diff_block(
    *,
    prod_summary: dict[str, Any],
    shadow_summary: dict[str, Any],
    shadow_weekly_path: Path,
) -> dict[str, Any]:
    """mvp_weekly 週次 JSON 用 staking_mode_shadow_diff ブロックを構築する."""
    prod_metrics = _extract_metrics(prod_summary)
    shadow_metrics = _extract_metrics(shadow_summary)
    diff = build_staking_mode_shadow_diff(prod=prod_metrics, kelly_full=shadow_metrics)
    return {
        "available": True,
        "reason": "ok",
        "shadow_weekly_path": str(shadow_weekly_path),
        **diff,
    }


def build_standalone_shadow_diff_json(
    *,
    prod_weekly_path: Path,
    shadow_weekly_path: Path,
    prod_summary: dict[str, Any],
    shadow_summary: dict[str, Any],
) -> dict[str, Any]:
    """Gate 1 トラッカー用の standalone 差分 JSON を構築する."""
    diff = build_staking_mode_shadow_diff(
        prod=_extract_metrics(prod_summary),
        kelly_full=_extract_metrics(shadow_summary),
    )
    week_label = str(prod_summary.get("week_label", prod_weekly_path.stem))
    return {
        "week_label": week_label,
        "prod_weekly_path": str(prod_weekly_path),
        "shadow_weekly_path": str(shadow_weekly_path),
        **diff,
    }


def patch_prod_weekly_with_shadow_diff(
    *,
    prod_weekly_path: Path,
    shadow_weekly_path: Path,
    p1_diff_output_path: Path | None = None,
    mvp_weekly_diff_path: Path | None = None,
) -> dict[str, Any]:
    """prod 週次 JSON に staking_mode_shadow_diff を書き込み、差分 JSON を出力する."""
    if not prod_weekly_path.is_file():
        msg = f"prod 週次 JSON が見つからない: {prod_weekly_path}"
        raise FileNotFoundError(msg)
    if not shadow_weekly_path.is_file():
        msg = f"shadow 週次 JSON が見つからない: {shadow_weekly_path}"
        raise FileNotFoundError(msg)

    prod_summary = _load_json(prod_weekly_path)
    shadow_summary = _load_json(shadow_weekly_path)
    block = build_staking_mode_shadow_diff_block(
        prod_summary=prod_summary,
        shadow_summary=shadow_summary,
        shadow_weekly_path=shadow_weekly_path,
    )
    standalone = build_standalone_shadow_diff_json(
        prod_weekly_path=prod_weekly_path,
        shadow_weekly_path=shadow_weekly_path,
        prod_summary=prod_summary,
        shadow_summary=shadow_summary,
    )

    prod_summary["staking_mode_shadow_diff"] = block
    prod_weekly_path.write_text(json.dumps(prod_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    if p1_diff_output_path is not None:
        p1_diff_output_path.parent.mkdir(parents=True, exist_ok=True)
        p1_diff_output_path.write_text(json.dumps(standalone, ensure_ascii=False, indent=2), encoding="utf-8")

    if mvp_weekly_diff_path is not None:
        mvp_weekly_diff_path.parent.mkdir(parents=True, exist_ok=True)
        mvp_weekly_diff_path.write_text(json.dumps(standalone, ensure_ascii=False, indent=2), encoding="utf-8")

    return block
