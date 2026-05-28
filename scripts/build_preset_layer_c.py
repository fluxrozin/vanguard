"""層 C (T_preset 以降本番) プリセット検証窓 artifact を生成する CLI."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from vanguard.analysis.performance_dashboard_layer_c import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_MVP_WEEKLY_BASE,
    DEFAULT_T_PRESET,
    run_and_save_layer_c_artifact,
)


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="層 C preset_layer_c.json を生成する")
    parser.add_argument(
        "--mvp-weekly-base",
        type=Path,
        default=DEFAULT_MVP_WEEKLY_BASE,
        help="mvp_weekly ディレクトリ",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=DEFAULT_ARTIFACT_PATH,
        help="出力 JSON パス",
    )
    parser.add_argument(
        "--t-preset",
        type=_parse_date,
        default=DEFAULT_T_PRESET,
        help="本番検証窓の起点日 (ISO)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_and_save_layer_c_artifact(
        output_path=args.output_path,
        mvp_weekly_base=args.mvp_weekly_base,
        t_preset=args.t_preset,
    )
    gates = artifact.get("closure_gates", {})
    print(  # noqa: T201
        f"wrote {args.output_path} "
        f"(n_bets={artifact.get('n_bets_total')}, "
        f"c2={gates.get('c2_met')}, c3={gates.get('c3_met')}, "
        f"v1_ready={gates.get('v1_numeric_freeze_ready')})",
    )


if __name__ == "__main__":
    main()
