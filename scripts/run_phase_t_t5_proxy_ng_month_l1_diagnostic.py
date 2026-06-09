"""Phase T proxy NG 月 L1 診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_proxy_ng_month_l1_diagnostic import (
    APPROACH_VERSION_SHOW_TOP3,
    CALIBRATED_OOF,
    CALIBRATED_SHOW_TOP3_OOF,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_SHOW_TOP3_JSON,
    DEFAULT_SHOW_TOP3_MD,
    RAW_EXT_A_OOF,
    RAW_SHOW_TOP3_OOF,
    SHOW_TOP3_CANDIDATE_ID,
    T6_PROXY_SHOW_TOP3_JSON,
    run_and_save_proxy_ng_month_l1_diagnostic,
)

logger = structlog.get_logger()


class _DiagnosticProfile(TypedDict):
    raw_oof_path: Path
    calibrated_oof_path: Path
    json_path: Path
    md_path: Path
    v2d_ablation_complete: bool
    candidate_id: str | None
    t6_proxy_json: Path | None
    approach_version: str | None


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T proxy NG month L1 diagnostic")
    parser.add_argument(
        "--candidate-profile",
        choices=("ext_a_v2c", "show_top3_v2c"),
        default="ext_a_v2c",
        help="L1 候補プロファイル (show_top3_v2c は v2d 完走後の正本)",
    )
    parser.add_argument("--raw-oof-path", type=Path, default=None)
    parser.add_argument("--calibrated-oof-path", type=Path, default=None)
    parser.add_argument("--t6-proxy-json", type=Path, default=None)
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    return parser.parse_args()


def _resolve_profile(args: argparse.Namespace) -> _DiagnosticProfile:
    if args.candidate_profile == "show_top3_v2c":
        return _DiagnosticProfile(
            raw_oof_path=args.raw_oof_path or RAW_SHOW_TOP3_OOF,
            calibrated_oof_path=args.calibrated_oof_path or CALIBRATED_SHOW_TOP3_OOF,
            candidate_id=SHOW_TOP3_CANDIDATE_ID,
            t6_proxy_json=args.t6_proxy_json or T6_PROXY_SHOW_TOP3_JSON,
            approach_version=APPROACH_VERSION_SHOW_TOP3,
            v2d_ablation_complete=True,
            json_path=args.json_path or DEFAULT_SHOW_TOP3_JSON,
            md_path=args.md_path or DEFAULT_SHOW_TOP3_MD,
        )
    return _DiagnosticProfile(
        raw_oof_path=args.raw_oof_path or RAW_EXT_A_OOF,
        calibrated_oof_path=args.calibrated_oof_path or CALIBRATED_OOF,
        candidate_id=None,
        t6_proxy_json=args.t6_proxy_json,
        approach_version=None,
        v2d_ablation_complete=False,
        json_path=args.json_path or DEFAULT_JSON,
        md_path=args.md_path or DEFAULT_MD,
    )


def main() -> None:
    args = _parse_args()
    profile = _resolve_profile(args)
    if (
        profile["candidate_id"] is not None
        and profile["t6_proxy_json"] is not None
        and profile["approach_version"] is not None
    ):
        artifact = run_and_save_proxy_ng_month_l1_diagnostic(
            raw_oof_path=profile["raw_oof_path"],
            calibrated_oof_path=profile["calibrated_oof_path"],
            json_path=profile["json_path"],
            md_path=profile["md_path"],
            v2d_ablation_complete=profile["v2d_ablation_complete"],
            candidate_id=profile["candidate_id"],
            t6_proxy_json=profile["t6_proxy_json"],
            approach_version=profile["approach_version"],
        )
    else:
        artifact = run_and_save_proxy_ng_month_l1_diagnostic(
            raw_oof_path=profile["raw_oof_path"],
            calibrated_oof_path=profile["calibrated_oof_path"],
            json_path=profile["json_path"],
            md_path=profile["md_path"],
            v2d_ablation_complete=profile["v2d_ablation_complete"],
        )
    summary = as_dict(artifact.get("ng_vs_pass_summary"))
    logger.info(
        "phase_t_t5_proxy_ng_month_l1_diagnostic_script_complete",
        ng_months=summary.get("ng_months"),
        pass_months=summary.get("pass_months"),
        root_cause_count=len(artifact.get("root_cause") or []),
    )


if __name__ == "__main__":
    main()
