"""Phase T U1 — 保守プリセット再設計 ablation 実行."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import (
    DEFAULT_JSON,
    DEFAULT_MD,
    AblationPhase,
    run_phase_t_u1_conservative_preset_ablation,
)

logger = structlog.get_logger()


def _parse_phases(raw: str) -> tuple[AblationPhase, ...]:
    if raw.strip().lower() == "all":
        return ("all",)
    out: list[AblationPhase] = []
    for part in raw.split(","):
        key = part.strip().lower()
        if not key:
            continue
        if key == "all":
            return ("all",)
        if key == "baseline":
            out.append("baseline")
        elif key == "a":
            out.append("A")
        elif key == "b":
            out.append("B")
        elif key == "c":
            out.append("C")
        else:
            msg = f"未知 phase: {part}"
            raise ValueError(msg)
    return tuple(out) if out else ("all",)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U1 conservative preset ablation (A→B→C)")
    parser.add_argument(
        "--mode",
        choices=["preflight", "evaluate", "full", "report"],
        default="full",
    )
    parser.add_argument(
        "--phase",
        default="all",
        help="baseline,A,B,C,all またはカンマ区切り (例: baseline,A)",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    phases = _parse_phases(args.phase)
    artifact = run_phase_t_u1_conservative_preset_ablation(
        mode=args.mode,
        phases=phases,
        json_path=args.json_path,
        md_path=args.md_path,
        max_races_per_window=args.max_races_per_window,
    )
    recommendation = as_dict(artifact.get("recommendation"))
    logger.info(
        "u1_conservative_ablation_complete",
        mode=args.mode,
        phases=phases,
        status=artifact.get("status"),
        best_variant=recommendation.get("best_variant_id"),
        passing=len(as_list(recommendation.get("passing_variant_ids"))),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
