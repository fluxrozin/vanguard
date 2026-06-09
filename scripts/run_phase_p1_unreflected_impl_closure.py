"""P1 AUD-6〜10: 優先順 BT · 組み合わせ · 開発 Shadow 採否クローズ CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_p1_unreflected_impl_closure import (
    DEFAULT_JSON,
    DEFAULT_MD,
    regenerate_phase_p1_closure_from_runs,
    run_phase_p1_unreflected_impl_closure,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P1 AUD-6〜10 未反映実装クローズ (優先順 BT + 採否)")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--from-runs",
        action="store_true",
        help="既存 BT 成果物から JSON / evidence のみ再生成 (BT 再実行なし)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.from_runs:
        artifact = regenerate_phase_p1_closure_from_runs(
            json_path=args.json_path,
            md_path=args.md_path,
        )
    else:
        artifact = run_phase_p1_unreflected_impl_closure(
            json_path=args.json_path,
            md_path=args.md_path,
        )
    logger.info(
        "phase_p1_closure_script_complete",
        closure_status=artifact.get("closure_status"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
