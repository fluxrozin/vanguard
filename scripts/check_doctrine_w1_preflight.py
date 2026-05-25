"""Doctrine W1 層 A 開始前の preflight チェック."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from vanguard.analysis.doctrine_layer_a_config import (
    DOCTRINE_FORWARD_WEEKS,
    MVP_WEEKLY_DIR,
    PRIMARY_RUN_CONFIG,
    PROD_PORTFOLIO_CONFIG,
    SHADOW_KELLY_PORTFOLIO_CONFIG,
)


@dataclass(frozen=True)
class PreflightItem:
    name: str
    ok: bool
    detail: str


def run_preflight(*, output_json: Path | None = None) -> dict[str, object]:
    items: list[PreflightItem] = []

    for label, path in (
        ("primary_run_config", PRIMARY_RUN_CONFIG),
        ("prod_portfolio", PROD_PORTFOLIO_CONFIG),
        ("shadow_portfolio", SHADOW_KELLY_PORTFOLIO_CONFIG),
    ):
        exists = path.is_file()
        items.append(PreflightItem(label, exists, str(path)))

    script_paths = (
        Path("scripts/run_shadow_kelly.sh"),
        Path("scripts/compare_shadow_kelly_week.py"),
        Path("scripts/run_doctrine_layer_a_weekly.py"),
        Path("scripts/build_doctrine_shadow_weekly_json.py"),
        Path("scripts/check_doctrine_gate1_forward.py"),
        Path("scripts/export_doctrine_gate1_forward_evidence.py"),
    )
    for script in script_paths:
        ok = script.is_file()
        items.append(PreflightItem(f"script:{script.name}", ok, str(script)))

    mvp_ok = MVP_WEEKLY_DIR.is_dir()
    items.append(PreflightItem("mvp_weekly_dir", mvp_ok, str(MVP_WEEKLY_DIR)))

    latest_prod = MVP_WEEKLY_DIR / "2026w20.json"
    items.append(
        PreflightItem(
            "latest_prod_weekly_reference",
            latest_prod.is_file(),
            "2026w20.json (P0 最新・W1 前の参照週)",
        )
    )

    all_ok = all(item.ok for item in items)
    payload: dict[str, object] = {
        "ready": all_ok,
        "doctrine_forward_weeks": DOCTRINE_FORWARD_WEEKS,
        "w1_first_forward_week": DOCTRINE_FORWARD_WEEKS["W1"],
        "checks": [{"name": i.name, "ok": i.ok, "detail": i.detail} for i in items],
    }
    if output_json is not None:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Doctrine W1 preflight")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/doctrine_layer_a/preflight_latest.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    payload = run_preflight(output_json=args.output_json)
    print(json.dumps({"ready": payload["ready"], "w1_week": payload["w1_first_forward_week"]}, ensure_ascii=False))  # noqa: T201
    if not payload["ready"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
