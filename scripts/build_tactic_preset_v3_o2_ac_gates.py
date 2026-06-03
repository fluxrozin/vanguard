"""戦術プリセット v3 O2-c — AC 回帰 · §6.3 GO 基準 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest_milp import DEFAULT_ARTIFACT_PATH
from vanguard.analysis.tactic_preset_v3_o2_ac_gates import (
    DEFAULT_AC_GATES_ARTIFACT_PATH,
    build_tactic_preset_v3_o2_ac_gates_artifact,
    write_tactic_preset_v3_o2_ac_gates_artifact,
)
from vanguard.analysis.tactic_preset_v3_oof_analysis import (
    DEFAULT_STRUCTURE_ARTIFACT_PATH,
    DEFAULT_V2_BASELINE_PATH,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3 O2-c AC 回帰 · §6.3 artifact を生成する")
    parser.add_argument("--v3-artifact", type=Path, default=DEFAULT_ARTIFACT_PATH)
    parser.add_argument("--v2-baseline", type=Path, default=DEFAULT_V2_BASELINE_PATH)
    parser.add_argument("--structure-artifact", type=Path, default=DEFAULT_STRUCTURE_ARTIFACT_PATH)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_AC_GATES_ARTIFACT_PATH)
    parser.add_argument(
        "--skip-pytest",
        action="store_true",
        help="AC pytest をスキップ (6.3 のみ / CI デバッグ)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_tactic_preset_v3_o2_ac_gates_artifact(
        v3_artifact_path=args.v3_artifact,
        v2_baseline_path=args.v2_baseline,
        structure_artifact_path=args.structure_artifact,
        skip_pytest=bool(args.skip_pytest),
    )
    write_tactic_preset_v3_o2_ac_gates_artifact(artifact, output_path=args.output_path)
    print(  # noqa: T201
        f"wrote {args.output_path} "
        f"(ac={artifact.ac_pass_count}/{artifact.ac_total}, "
        f"section_63_gate={artifact.section_63_gate_pass})"
    )


if __name__ == "__main__":
    main()
