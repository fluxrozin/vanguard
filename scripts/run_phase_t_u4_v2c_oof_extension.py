"""Phase T U4 v2c OOF 延伸バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u4_v2c_oof_extension import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_TOML,
    U4Mode,
    run_phase_t_u4_v2c_oof_extension,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U4 v2c OOF extension")
    parser.add_argument("--mode", choices=["preflight", "extend", "finalize", "full"], default="full")
    parser.add_argument("--toml-path", type=Path, default=DEFAULT_TOML)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--no-backup", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    mode: U4Mode = "full" if args.mode == "full" else args.mode
    artifact = run_phase_t_u4_v2c_oof_extension(
        mode=mode,
        toml_path=args.toml_path,
        json_path=args.json_path,
        md_path=args.md_path,
        backup=not args.no_backup,
    )
    coverage = as_dict(artifact.get("coverage"))
    logger.info(
        "phase_t_u4_v2c_oof_extension_script_complete",
        status=artifact.get("status"),
        extension_races=coverage.get("extension_race_count"),
    )


if __name__ == "__main__":
    main()
