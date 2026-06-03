"""Phase G G1-short: t6-native 統合 BT + 契約検証 + D6 ゲート."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH,
    DEFAULT_T6_NATIVE_BASELINE_ROOT,
    default_t6_native_oof_window_paths,
    freeze_t6_native_baseline_short,
    load_legacy_pred_proba_pool,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import (
    build_unified_longterm_artifact,
    save_unified_longterm_artifact,
)
from vanguard.analysis.t6_native_evaluation import (
    DEFAULT_COMPLIANCE_JSON,
    DEFAULT_GATE_JSON,
    DEFAULT_UNIFIED_JSON,
    build_g1_short_compliance,
    build_t6_native_d6_gate_artifact,
)
from vanguard.analysis.t6_native_window import write_t6_native_window_artifact

DEFAULT_WINDOW_JSON = Path("artifacts/monitoring/t6_native_window_definition_20260603.json")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_native_g1"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase G G1-short t6-native バッチ")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_T6_NATIVE_BASELINE_ROOT / "short")
    parser.add_argument("--unified-json", type=Path, default=DEFAULT_UNIFIED_JSON)
    parser.add_argument("--compliance-json", type=Path, default=DEFAULT_COMPLIANCE_JSON)
    parser.add_argument("--gate-json", type=Path, default=DEFAULT_GATE_JSON)
    parser.add_argument("--window-json", type=Path, default=DEFAULT_WINDOW_JSON)
    parser.add_argument("--skip-freeze", action="store_true")
    parser.add_argument("--skip-unified", action="store_true")
    parser.add_argument("--skip-parity", action="store_true")
    parser.add_argument("--skip-audit", action="store_true")
    return parser.parse_args()


def _run(cmd: list[str]) -> None:
    print(" ".join(cmd))  # noqa: T201
    subprocess.run(cmd, check=True)


def main() -> None:
    args = _parse_args()
    window_to_path = default_t6_native_oof_window_paths(mode="short")
    if not args.skip_freeze:
        freeze_t6_native_baseline_short(
            output_root=args.output_root,
            manifest_path=DEFAULT_MANIFEST_PATH,
        )

    for path in window_to_path.values():
        if not path.is_file():
            msg = f"t6-native OOF 未生成: {path}"
            print(msg, file=sys.stderr)  # noqa: T201
            raise SystemExit(1)

    pool = load_legacy_pred_proba_pool()
    write_t6_native_window_artifact(pool, args.window_json)

    compliance = build_g1_short_compliance(window_to_path=window_to_path)
    args.compliance_json.parent.mkdir(parents=True, exist_ok=True)
    args.compliance_json.write_text(json.dumps(compliance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {args.compliance_json} compliance_passed={compliance['compliance_passed']}")  # noqa: T201
    if not compliance["compliance_passed"]:
        print("t6 契約 NG — BT を中止", file=sys.stderr)  # noqa: T201
        raise SystemExit(1)

    if not args.skip_unified:
        supplements = resolve_settlement_supplements(
            window_to_path=window_to_path,
            settlement_dir=DEFAULT_SETTLEMENT_SUBDIR,
            export_missing=True,
        )
        cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
        artifact = build_unified_longterm_artifact(
            window_to_path=window_to_path,
            params_toml=DEFAULT_PARAMS_TOML,
            settlement_supplements=supplements,
            config=cfg,
            note=(
                "t6-native v1 G1-short。legacy pred_proba + pre_race_odds_t6。legacy 2 窓 BT とは別系列。採用判断不可。"
            ),
        )
        save_unified_longterm_artifact(artifact, args.unified_json)
        print(f"wrote {args.unified_json}")  # noqa: T201

    if not args.skip_parity:
        parity_d6 = Path("artifacts/monitoring/v31_production_parity_d6_t6_native_g1_20260603.json")
        parity_d3 = Path("artifacts/monitoring/v31_production_parity_d3_t6_native_g1_20260603.json")
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_v31_production_parity_report.py",
                "--preset-key",
                "standard_v31_balanced",
                "--oof-2023",
                str(window_to_path["eval_2025H2"]),
                "--oof-2024",
                str(window_to_path["eval_2026H1"]),
                "--settlement-dir",
                str(DEFAULT_SETTLEMENT_SUBDIR),
                "--export-settlement",
                "--output-path",
                str(parity_d6),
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
                str(window_to_path["eval_2025H2"]),
                "--oof-2024",
                str(window_to_path["eval_2026H1"]),
                "--settlement-dir",
                str(DEFAULT_SETTLEMENT_SUBDIR),
                "--export-settlement",
                "--output-path",
                str(parity_d3),
            ]
        )

    if not args.unified_json.is_file():
        msg = f"unified artifact 未生成: {args.unified_json}"
        print(msg, file=sys.stderr)  # noqa: T201
        raise SystemExit(1)

    gate = build_t6_native_d6_gate_artifact(
        unified_path=args.unified_json,
        compliance_path=args.compliance_json,
        phase="g1_short",
        output_path=args.gate_json,
    )
    print(f"wrote {args.gate_json} all_passed={gate['all_passed']}")  # noqa: T201
    print(gate["verdict"])  # noqa: T201

    if not args.skip_audit:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_standard_v31_design_audit.py",
                "--parity-d6",
                "artifacts/monitoring/v31_production_parity_d6_t6_native_g1_20260603.json",
                "--parity-d3",
                "artifacts/monitoring/v31_production_parity_d3_t6_native_g1_20260603.json",
                "--json-path",
                "artifacts/monitoring/standard_v31_design_audit_t6_native_g1_20260603.json",
                "--md-path",
                "docs/analysis/evidence/standard_v31_design_audit_t6_native_g1_20260603.md",
                "--odds-contract",
                "t6",
                "--remediation-path",
                "e1_short",
            ]
        )

    print("Phase G G1-short batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
