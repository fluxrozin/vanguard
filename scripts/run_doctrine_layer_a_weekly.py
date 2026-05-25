"""Doctrine Integration 層 A 週次パイプライン (prod + shadow Kelly + 差分)."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.analysis.doctrine_layer_a_config import (
    MVP_WEEKLY_DIR,
    PRIMARY_RUN_CONFIG,
    PROD_PORTFOLIO_CONFIG,
    SHADOW_KELLY_PORTFOLIO_CONFIG,
    SHADOW_VARIANT_LABEL,
)
from vanguard.analysis.doctrine_layer_a_patch import patch_prod_weekly_with_shadow_diff

logger = structlog.get_logger()


def _run(cmd: list[str], *, dry_run: bool) -> None:
    logger.info("実行", cmd=" ".join(cmd))
    if dry_run:
        return
    subprocess.run(cmd, check=True)


def run_layer_a_weekly(
    *,
    week_label: str,
    dry_run: bool = False,
    skip_primary: bool = False,
    skip_shadow: bool = False,
    date_tag: str | None = None,
) -> dict[str, object]:
    date_tag = date_tag or datetime.now(tz=UTC).strftime("%Y%m%d")
    prod_weekly = MVP_WEEKLY_DIR / f"{week_label}.json"
    shadow_weekly = MVP_WEEKLY_DIR / f"{week_label}_{SHADOW_VARIANT_LABEL}.json"
    diff_out = Path(f"artifacts/portfolio_sim_shadow/P1_{date_tag}/{week_label}_staking_mode_shadow_diff.json")
    gate_status = Path("artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json")

    if not skip_primary:
        _run(
            [
                "uv",
                "run",
                "task",
                "analysis:run-weekly-pipeline",
                "--",
                "--week-label",
                week_label,
                "--run-config-path",
                str(PRIMARY_RUN_CONFIG),
                "--portfolio-config-path",
                str(PROD_PORTFOLIO_CONFIG),
                "--count-for-cg1",
            ],
            dry_run=dry_run,
        )

    if not skip_shadow:
        if not dry_run and not prod_weekly.is_file():
            msg = f"prod 週次 JSON が無いため shadow を実行できない: {prod_weekly}"
            raise FileNotFoundError(msg)

        prod_payload = json.loads(prod_weekly.read_text(encoding="utf-8")) if prod_weekly.is_file() else {}
        run_meta_path = str(prod_payload.get("run_meta_path", "")).strip()
        if not run_meta_path and not dry_run:
            msg = f"run_meta_path が prod 週次 JSON に無い: {prod_weekly}"
            raise ValueError(msg)

        _run(
            [
                "uv",
                "run",
                "task",
                "analysis:rerun-portfolio-audit-week",
                "--",
                "--week-label",
                week_label,
                "--run-meta-path",
                run_meta_path or "<run_meta_path>",
                "--portfolio-config-path",
                str(SHADOW_KELLY_PORTFOLIO_CONFIG),
                "--variant-label",
                SHADOW_VARIANT_LABEL,
                "--no-sync-run-meta",
            ],
            dry_run=dry_run,
        )

        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_doctrine_shadow_weekly_json.py",
                "--week-label",
                week_label,
            ],
            dry_run=dry_run,
        )

        _run(
            [
                "bash",
                "scripts/run_shadow_kelly.sh",
                date_tag,
                week_label,
            ],
            dry_run=dry_run,
        )

        if not dry_run:
            patch_prod_weekly_with_shadow_diff(
                prod_weekly_path=prod_weekly,
                shadow_weekly_path=shadow_weekly,
                p1_diff_output_path=diff_out,
                mvp_weekly_diff_path=MVP_WEEKLY_DIR / f"{week_label}_staking_mode_shadow_diff.json",
            )

    if not dry_run:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/check_doctrine_gate1_forward.py",
            ],
            dry_run=False,
        )
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/export_doctrine_gate1_forward_evidence.py",
            ],
            dry_run=False,
        )

    return {
        "week_label": week_label,
        "dry_run": dry_run,
        "prod_weekly_path": str(prod_weekly),
        "shadow_weekly_path": str(shadow_weekly),
        "shadow_diff_path": str(diff_out),
        "gate1_forward_status_path": str(gate_status),
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Doctrine 層 A 週次パイプライン")
    parser.add_argument("--week-label", required=True, help="例: 2026w23")
    parser.add_argument("--dry-run", action="store_true", help="コマンドを表示するのみ")
    parser.add_argument("--skip-primary", action="store_true")
    parser.add_argument("--skip-shadow", action="store_true")
    parser.add_argument("--date-tag", default="", help="P1 差分 JSON 出力ディレクトリ用 YYYYMMDD")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result = run_layer_a_weekly(
        week_label=str(args.week_label),
        dry_run=bool(args.dry_run),
        skip_primary=bool(args.skip_primary),
        skip_shadow=bool(args.skip_shadow),
        date_tag=str(args.date_tag).strip() or None,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        logger.error("層 A 週次パイプライン失敗", returncode=exc.returncode)
        raise SystemExit(exc.returncode) from exc
