"""v3.1 §10.1 設計監査レポート (MD + JSON) を生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.standard_v31_design_audit import (
    build_standard_v31_design_audit_artifact,
    render_standard_v31_design_audit_markdown,
    save_standard_v31_design_audit_artifact,
)

DEFAULT_JSON = Path("artifacts/monitoring/standard_v31_design_audit_20260602.json")
DEFAULT_MD = Path("docs/analysis/evidence/standard_v31_design_audit_20260602.md")


DEFAULT_PARITY_D6 = Path("artifacts/monitoring/v31_production_parity_d6_20260602.json")
DEFAULT_PARITY_D3 = Path("artifacts/monitoring/v31_production_parity_d3_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3.1 §10.1 設計監査レポート生成")
    parser.add_argument("--parity-d6", type=Path, default=DEFAULT_PARITY_D6)
    parser.add_argument("--parity-d3", type=Path, default=DEFAULT_PARITY_D3)
    parser.add_argument(
        "--selector-d6",
        type=Path,
        default=Path("artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json"),
    )
    parser.add_argument(
        "--selector-d3",
        type=Path,
        default=Path("artifacts/monitoring/standard_v31_selector_matrix_d3_20260602.json"),
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--odds-contract",
        type=str,
        choices=("legacy", "t6"),
        default="legacy",
        help="t6 再監査時は t6 を指定",
    )
    parser.add_argument(
        "--remediation-path",
        type=str,
        choices=("legacy", "e1_short", "e1b_full"),
        default=None,
        help="未指定時: t6 なら e1_short, legacy なら legacy",
    )
    parser.add_argument(
        "--cancellation-refund-remediated",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="取消・返還 remediation 済みなら cancellation_refund=pass (default: true)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_standard_v31_design_audit_artifact(
        parity_d6_path=args.parity_d6,
        parity_d3_path=args.parity_d3,
        selector_d6_path=args.selector_d6,
        selector_d3_path=args.selector_d3,
        odds_contract=args.odds_contract,  # type: ignore[arg-type]
        remediation_path=args.remediation_path,  # type: ignore[arg-type]
        cancellation_refund_remediated=args.cancellation_refund_remediated,
    )
    save_standard_v31_design_audit_artifact(artifact, args.json_path)
    md = render_standard_v31_design_audit_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"overall_status={artifact['overall_status']}")  # noqa: T201


if __name__ == "__main__":
    main()
