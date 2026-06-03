"""Phase I5: 再設計 Layer1 OOF 凍結 + 4 preset 再 BT + D6 ゲート."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i5_preset_backtest import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_i5_preset_backtest_artifact,
    render_layer1_t6_i5_preset_backtest_markdown,
)

DEFAULT_AUDIT_G2 = Path("artifacts/monitoring/standard_v31_design_audit_t6_native_g2_20260603.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I5: Layer1 再設計 4 preset 再 BT")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--audit-path", type=Path, default=DEFAULT_AUDIT_G2)
    parser.add_argument("--force-oof-rewrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    audit = args.audit_path if args.audit_path.is_file() else None
    artifact = build_layer1_t6_i5_preset_backtest_artifact(
        force_oof_rewrite=args.force_oof_rewrite,
        audit_path=audit,
        json_path=args.json_path,
    )
    md = render_layer1_t6_i5_preset_backtest_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    gate = artifact.get("gate", {})
    judgment = artifact.get("judgment", {})
    if isinstance(gate, dict):
        print(f"d6_gate_all_passed={gate.get('all_passed')}")  # noqa: T201
    if isinstance(judgment, dict):
        print(f"d6_roi_i5={judgment.get('d6_roi_i5_pct')}")  # noqa: T201
        print(f"d6_delta_vs_g2={judgment.get('d6_delta_pt')}")  # noqa: T201
    print("Phase I5 preset backtest batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
