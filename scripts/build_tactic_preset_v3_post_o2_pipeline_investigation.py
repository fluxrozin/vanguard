"""戦術プリセット v3 Post-O2 — pipeline drift 調査 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import DEFAULT_ARTIFACT_PATH
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import DEFAULT_V2_BASELINE_PATH
from vanguard.analysis.tactic_preset_v3_post_o2_pipeline_investigation import (
    DEFAULT_PIPELINE_ARTIFACT_PATH,
    build_tactic_preset_v3_post_o2_pipeline_investigation_artifact,
    write_tactic_preset_v3_post_o2_pipeline_investigation_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3 Post-O2 standard パイプライン drift 調査")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--v3-artifact", type=Path, default=DEFAULT_ARTIFACT_PATH)
    parser.add_argument("--v2-baseline", type=Path, default=DEFAULT_V2_BASELINE_PATH)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_PIPELINE_ARTIFACT_PATH)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_tactic_preset_v3_post_o2_pipeline_investigation_artifact(
        params_toml=args.params_toml,
        v3_artifact_path=args.v3_artifact,
        v2_baseline_path=args.v2_baseline,
    )
    write_tactic_preset_v3_post_o2_pipeline_investigation_artifact(artifact, output_path=args.output_path)
    print(f"wrote {args.output_path} standard_rel={artifact.standard_n_bets_rel_delta_pct}")  # noqa: T201


if __name__ == "__main__":
    main()
