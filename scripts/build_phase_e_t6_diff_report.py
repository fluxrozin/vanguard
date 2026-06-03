"""Phase E t6 契約検証・差分レポート生成."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS_T6
from vanguard.analysis.phase_e_t6 import (
    DEFAULT_LEGACY_UNIFIED,
    DEFAULT_T6_UNIFIED,
    build_t6_diff_report_artifact,
    build_t6_oof_compliance_artifact,
    render_t6_diff_report_markdown,
)

DEFAULT_COMPLIANCE_JSON = Path("artifacts/monitoring/phase_e_t6_oof_compliance_20260602.json")
DEFAULT_DIFF_JSON = Path("artifacts/monitoring/phase_e_t6_diff_report_20260602.json")
DEFAULT_DIFF_MD = Path("docs/analysis/evidence/phase_e_t6_diff_report_20260602.md")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase E t6 差分レポート")
    parser.add_argument("--legacy-unified", type=Path, default=DEFAULT_LEGACY_UNIFIED)
    parser.add_argument("--t6-unified", type=Path, default=DEFAULT_T6_UNIFIED)
    parser.add_argument("--compliance-json", type=Path, default=DEFAULT_COMPLIANCE_JSON)
    parser.add_argument("--diff-json", type=Path, default=DEFAULT_DIFF_JSON)
    parser.add_argument("--diff-md", type=Path, default=DEFAULT_DIFF_MD)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS_T6["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS_T6["2024_2025"])
    parser.add_argument("--remediation-path", type=str, default="e1_short", choices=("e1_short", "e1b_full"))
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    compliance = build_t6_oof_compliance_artifact(
        window_to_path={
            "2023_2024": args.oof_2023,
            "2024_2025": args.oof_2024,
        },
        remediation_path=args.remediation_path,  # type: ignore[arg-type]
    )
    args.compliance_json.parent.mkdir(parents=True, exist_ok=True)
    args.compliance_json.write_text(json.dumps(compliance, ensure_ascii=False, indent=2), encoding="utf-8")

    diff = build_t6_diff_report_artifact(
        legacy_unified_path=args.legacy_unified,
        t6_unified_path=args.t6_unified,
        remediation_path=args.remediation_path,  # type: ignore[arg-type]
    )
    args.diff_json.parent.mkdir(parents=True, exist_ok=True)
    args.diff_json.write_text(json.dumps(diff, ensure_ascii=False, indent=2), encoding="utf-8")
    args.diff_md.parent.mkdir(parents=True, exist_ok=True)
    args.diff_md.write_text(render_t6_diff_report_markdown(diff), encoding="utf-8")

    print(f"wrote {args.compliance_json}")  # noqa: T201
    print(f"wrote {args.diff_json}")  # noqa: T201
    print(f"wrote {args.diff_md}")  # noqa: T201
    print(f"compliance_passed={compliance['compliance_passed']}")  # noqa: T201


if __name__ == "__main__":
    main()
