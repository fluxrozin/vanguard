"""Phase R3 バッチ: 市場オッズ baseline."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_r3_market_baseline import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_PRO_QUINT_JSON,
    DEFAULT_Q6_GATE_JSON,
    DEFAULT_R2_JSON,
    run_phase_r3_market_baseline,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R3 市場オッズ baseline")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--pro-quint-json", type=Path, default=DEFAULT_PRO_QUINT_JSON)
    parser.add_argument("--q6-json", type=Path, default=DEFAULT_Q6_GATE_JSON)
    parser.add_argument("--r2-json", type=Path, default=DEFAULT_R2_JSON)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_r3_market_baseline(
        json_path=args.json_path,
        md_path=args.md_path,
        pro_quint_json=args.pro_quint_json,
        q6_json=args.q6_json,
        r2_json=args.r2_json,
    )
    g_r3 = as_dict(artifact.get("g_r3"))
    logger.info(
        "phase_r3_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        verdict=g_r3.get("verdict"),
    )


if __name__ == "__main__":
    main()
