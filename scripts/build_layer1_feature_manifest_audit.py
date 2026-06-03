"""Layer1 feature manifest 監査 JSON/MD 生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_feature_manifest_audit import (
    DEFAULT_MANIFEST_JSON,
    DEFAULT_MANIFEST_MD,
    write_layer1_feature_manifest_audit_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Layer1 feature manifest 監査")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_MANIFEST_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MANIFEST_MD)
    parser.add_argument(
        "--config-2023",
        type=Path,
        default=Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024.toml"),
    )
    parser.add_argument(
        "--config-2024",
        type=Path,
        default=Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025.toml"),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = write_layer1_feature_manifest_audit_artifact(
        json_path=args.json_path,
        md_path=args.md_path,
        config_by_window={
            "2023_2024": args.config_2023,
            "2024_2025": args.config_2024,
        },
    )
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"e1b_full_required={artifact['e1b_full_required']}")  # noqa: T201


if __name__ == "__main__":
    main()
