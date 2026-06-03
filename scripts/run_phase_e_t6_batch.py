"""Phase E t6 batch — 契約検証 → BT → diff → 暫定監査."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from vanguard.analysis.layer1_feature_manifest_audit import (
    DEFAULT_MANIFEST_JSON,
    write_layer1_feature_manifest_audit_artifact,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS_T6
from vanguard.analysis.phase_e_t6 import build_t6_oof_compliance_artifact

DEFAULT_UNIFIED_JSON = Path("artifacts/monitoring/standard_v3_unified_quad_t6_20260602.json")
DEFAULT_PARITY_D6 = Path("artifacts/monitoring/v31_production_parity_d6_t6_20260602.json")
DEFAULT_PARITY_D3 = Path("artifacts/monitoring/v31_production_parity_d3_t6_20260602.json")
DEFAULT_AUDIT_JSON = Path("artifacts/monitoring/standard_v31_design_audit_t6_20260602.json")
DEFAULT_AUDIT_MD = Path("docs/analysis/evidence/standard_v31_design_audit_t6_20260602.md")
DEFAULT_COMPLIANCE_JSON = Path("artifacts/monitoring/phase_e_t6_oof_compliance_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase E t6 再評価バッチ (E1-short)")
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS_T6["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS_T6["2024_2025"])
    parser.add_argument("--unified-json", type=Path, default=DEFAULT_UNIFIED_JSON)
    parser.add_argument("--parity-d6-json", type=Path, default=DEFAULT_PARITY_D6)
    parser.add_argument("--parity-d3-json", type=Path, default=DEFAULT_PARITY_D3)
    parser.add_argument("--audit-json", type=Path, default=DEFAULT_AUDIT_JSON)
    parser.add_argument("--audit-md", type=Path, default=DEFAULT_AUDIT_MD)
    parser.add_argument("--compliance-json", type=Path, default=DEFAULT_COMPLIANCE_JSON)
    parser.add_argument(
        "--remediation-path",
        type=str,
        default="e1_short",
        choices=("e1_short", "e1b_full"),
        help="E1-short=購入判断 odds remediation 暫定評価",
    )
    parser.add_argument("--skip-unified", action="store_true")
    parser.add_argument("--skip-parity", action="store_true")
    parser.add_argument("--skip-audit", action="store_true")
    parser.add_argument("--skip-diff", action="store_true")
    return parser.parse_args()


def _run(cmd: list[str]) -> None:
    print(" ".join(cmd))  # noqa: T201
    subprocess.run(cmd, check=True)


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    for path in window_to_path.values():
        if not path.is_file():
            msg = f"t6 OOF が未生成: {path} — 先に freeze_oof_baseline_t6 を実行すること"
            print(msg, file=sys.stderr)  # noqa: T201
            raise SystemExit(1)

    write_layer1_feature_manifest_audit_artifact(json_path=DEFAULT_MANIFEST_JSON)

    compliance = build_t6_oof_compliance_artifact(
        window_to_path=window_to_path,
        remediation_path=args.remediation_path,  # type: ignore[arg-type]
        layer1_feature_manifest_json=DEFAULT_MANIFEST_JSON,
    )
    args.compliance_json.parent.mkdir(parents=True, exist_ok=True)
    args.compliance_json.write_text(json.dumps(compliance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {args.compliance_json}")  # noqa: T201
    if not compliance["compliance_passed"]:
        print("t6 OOF 契約検証 NG — BT を中止する", file=sys.stderr)  # noqa: T201
        raise SystemExit(1)

    if not args.skip_unified:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_standard_v3_unified_comparison.py",
                "--oof-2023",
                str(args.oof_2023),
                "--oof-2024",
                str(args.oof_2024),
                "--json-path",
                str(args.unified_json),
            ]
        )

    if not args.skip_parity:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_v31_production_parity_report.py",
                "--preset-key",
                "standard_v31_balanced",
                "--oof-2023",
                str(args.oof_2023),
                "--oof-2024",
                str(args.oof_2024),
                "--output-path",
                str(args.parity_d6_json),
            ]
        )
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_v31_production_parity_report.py",
                "--preset-key",
                "standard_v31_strict",
                "--oof-2023",
                str(args.oof_2023),
                "--oof-2024",
                str(args.oof_2024),
                "--output-path",
                str(args.parity_d3_json),
            ]
        )

    if not args.skip_diff:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_phase_e_t6_diff_report.py",
                "--t6-unified",
                str(args.unified_json),
                "--oof-2023",
                str(args.oof_2023),
                "--oof-2024",
                str(args.oof_2024),
                "--remediation-path",
                args.remediation_path,
            ]
        )

    if not args.skip_audit:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_standard_v31_design_audit.py",
                "--parity-d6",
                str(args.parity_d6_json),
                "--parity-d3",
                str(args.parity_d3_json),
                "--json-path",
                str(args.audit_json),
                "--md-path",
                str(args.audit_md),
                "--odds-contract",
                "t6",
                "--remediation-path",
                args.remediation_path,
            ]
        )

    print(f"Phase E t6 batch completed ({args.remediation_path})")  # noqa: T201


if __name__ == "__main__":
    main()
