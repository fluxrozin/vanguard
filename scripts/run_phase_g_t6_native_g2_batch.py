"""Phase G G2-full: Layer1 t6 WF OOF + 統合 BT + 本判定ゲート."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from vanguard.analysis.layer1_feature_manifest_audit import write_layer1_feature_manifest_audit_artifact
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_T6_NATIVE_BASELINE_ROOT,
    DEFAULT_T6_NATIVE_WF_CONFIGS,
    default_t6_native_oof_window_paths,
    freeze_t6_native_baseline_full,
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
    DEFAULT_COMPLIANCE_JSON_G2,
    DEFAULT_GATE_JSON_G2,
    DEFAULT_LAYER1_MANIFEST_G2,
    DEFAULT_UNIFIED_JSON_G2,
    build_g2_full_compliance,
    build_t6_native_d6_gate_artifact,
)
from vanguard.analysis.t6_native_window import write_t6_native_window_artifact

DEFAULT_WINDOW_JSON = Path("artifacts/monitoring/t6_native_window_definition_g2_20260603.json")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_native_g2"
DEFAULT_LAYER1_MANIFEST_MD = Path("docs/analysis/evidence/layer1_feature_manifest_audit_t6_native_g2_20260603.md")
DEFAULT_AUDIT_JSON = Path("artifacts/monitoring/standard_v31_design_audit_t6_native_g2_20260603.json")
DEFAULT_AUDIT_MD = Path("docs/analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase G G2-full t6-native バッチ")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_T6_NATIVE_BASELINE_ROOT / "full")
    parser.add_argument("--unified-json", type=Path, default=DEFAULT_UNIFIED_JSON_G2)
    parser.add_argument("--compliance-json", type=Path, default=DEFAULT_COMPLIANCE_JSON_G2)
    parser.add_argument("--gate-json", type=Path, default=DEFAULT_GATE_JSON_G2)
    parser.add_argument("--window-json", type=Path, default=DEFAULT_WINDOW_JSON)
    parser.add_argument("--skip-freeze", action="store_true")
    parser.add_argument("--force-wf-rerun", action="store_true")
    parser.add_argument("--skip-unified", action="store_true")
    parser.add_argument("--skip-parity", action="store_true")
    parser.add_argument("--skip-audit", action="store_true")
    return parser.parse_args()


def _run(cmd: list[str]) -> None:
    print(" ".join(cmd))  # noqa: T201
    subprocess.run(cmd, check=True)


def main() -> None:
    args = _parse_args()
    window_to_path = default_t6_native_oof_window_paths(mode="full")

    write_layer1_feature_manifest_audit_artifact(
        json_path=DEFAULT_LAYER1_MANIFEST_G2,
        md_path=DEFAULT_LAYER1_MANIFEST_MD,
        config_by_window=DEFAULT_T6_NATIVE_WF_CONFIGS,
    )

    if not args.skip_freeze:
        freeze_t6_native_baseline_full(
            output_root=args.output_root,
            force_wf_rerun=args.force_wf_rerun,
            manifest_path=DEFAULT_MANIFEST_PATH_FULL,
        )

    for path in window_to_path.values():
        if not path.is_file():
            msg = f"t6-native full OOF 未生成: {path}"
            print(msg, file=sys.stderr)  # noqa: T201
            raise SystemExit(1)

    import pandas as pd

    pool_frames = [pd.read_csv(p) for p in window_to_path.values()]
    pool = pd.concat(pool_frames, ignore_index=True)
    write_t6_native_window_artifact(pool, args.window_json)

    compliance = build_g2_full_compliance(
        window_to_path=window_to_path,
        layer1_manifest_json=DEFAULT_LAYER1_MANIFEST_G2,
    )
    args.compliance_json.parent.mkdir(parents=True, exist_ok=True)
    args.compliance_json.write_text(json.dumps(compliance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {args.compliance_json} compliance_passed={compliance['compliance_passed']}")  # noqa: T201
    if not compliance["compliance_passed"]:
        print("t6 full OOF 契約 NG — BT を中止", file=sys.stderr)  # noqa: T201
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
                "t6-native v1 G2-full。Layer1 pred_proba (use_pre_race_odds_t6_for_layer1) + pre_race_odds_t6。"
                "legacy 2 窓 BT / G1-short とは別系列。"
            ),
        )
        save_unified_longterm_artifact(artifact, args.unified_json)
        print(f"wrote {args.unified_json}")  # noqa: T201

    parity_d6 = Path("artifacts/monitoring/v31_production_parity_d6_t6_native_g2_20260603.json")
    parity_d3 = Path("artifacts/monitoring/v31_production_parity_d3_t6_native_g2_20260603.json")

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

    if not args.skip_audit:
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/build_standard_v31_design_audit.py",
                "--parity-d6",
                str(parity_d6),
                "--parity-d3",
                str(parity_d3),
                "--json-path",
                str(DEFAULT_AUDIT_JSON),
                "--md-path",
                str(DEFAULT_AUDIT_MD),
                "--odds-contract",
                "t6",
                "--remediation-path",
                "e1b_full",
            ]
        )

    if not args.unified_json.is_file():
        msg = f"unified artifact 未生成: {args.unified_json}"
        print(msg, file=sys.stderr)  # noqa: T201
        raise SystemExit(1)

    gate = build_t6_native_d6_gate_artifact(
        unified_path=args.unified_json,
        compliance_path=args.compliance_json,
        phase="g2_full",
        audit_path=DEFAULT_AUDIT_JSON,
        output_path=args.gate_json,
    )
    print(f"wrote {args.gate_json} all_passed={gate['all_passed']}")  # noqa: T201
    print(gate["verdict"])  # noqa: T201
    print("Phase G G2-full batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
