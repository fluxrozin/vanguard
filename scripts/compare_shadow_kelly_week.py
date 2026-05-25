"""P1 Shadow Kelly: prod / shadow 週次 JSON から差分 JSON を生成する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import cast

from vanguard.analysis.doctrine_shadow_diff import ShadowMetrics, build_staking_mode_shadow_diff


def _load_summary(path: Path) -> dict[str, object]:
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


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


def _extract_metrics(summary: dict[str, object]) -> ShadowMetrics:
    return {
        "roi_proxy_corrected": _to_float(summary.get("roi_proxy_corrected", 0.0)),
        "max_drawdown": _to_float(summary.get("max_drawdown", 0.0)),
        "n_bets": _to_int(summary.get("n_bets", 0)),
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P1 Shadow Kelly 週次差分 JSON を生成する")
    parser.add_argument("--prod-weekly-path", type=Path, required=True, help="本番 fixed の週次 JSON")
    parser.add_argument("--shadow-weekly-path", type=Path, required=True, help="Shadow ¼ Kelly の週次 JSON")
    parser.add_argument(
        "--output-path",
        type=Path,
        default=None,
        help="出力 JSON パス (未指定時は prod 週次 JSON と同ディレクトリ)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.prod_weekly_path.is_file():
        raise SystemExit(f"prod 週次 JSON が見つかりません: {args.prod_weekly_path}")
    if not args.shadow_weekly_path.is_file():
        raise SystemExit(f"shadow 週次 JSON が見つかりません: {args.shadow_weekly_path}")

    prod_summary = _load_summary(args.prod_weekly_path)
    shadow_summary = _load_summary(args.shadow_weekly_path)
    diff = build_staking_mode_shadow_diff(
        prod=_extract_metrics(prod_summary),
        kelly_full=_extract_metrics(shadow_summary),
    )

    week_label = str(prod_summary.get("week_label", args.prod_weekly_path.stem))
    output_path = args.output_path or (args.prod_weekly_path.parent / f"{week_label}_staking_mode_shadow_diff.json")
    payload = {
        "week_label": week_label,
        "prod_weekly_path": str(args.prod_weekly_path),
        "shadow_weekly_path": str(args.shadow_weekly_path),
        **diff,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"staking_mode_shadow_diff: {output_path}")  # noqa: T201


if __name__ == "__main__":
    main()
