"""U4 本番 3 プリセット Shadow BT (標準+利益最大+別券種)."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.stage1_deploy_remediation import (
    load_deploy_remediation_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRESET_PACKAGE_VERSION,
    U4_PRODUCTION_LINEUP_SLOTS,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

DEFAULT_OUTPUT = Path("artifacts/monitoring/u4_triple_preset_shadow_bt.json")
DEFAULT_REMEDIATION_CONFIG = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="U4 本番 3 プリセット Shadow BT")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--performance-test-start", default=PERFORMANCE_TEST_START)
    parser.add_argument("--performance-test-end", default=PERFORMANCE_TEST_END)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--remediation-config",
        type=Path,
        default=DEFAULT_REMEDIATION_CONFIG,
        help="deploy joint 是正 JSON (FPA 監査正本)",
    )
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--run-id",
        default=None,
        help="出力ファイル名に付与する run_id (省略時は日時)",
    )
    parser.add_argument(
        "--no-standard-psych-v1",
        action="store_true",
        help="標準スロットに psych オーバーレイを適用しない (PSY-V1-1 B3 比較用 · --psych-profile off と同等)",
    )
    parser.add_argument(
        "--psych-profile",
        choices=["v1", "v2", "off"],
        default=None,
        help="標準 psych プロファイル: v1=現行 · v2=参戦重視 · off=なし",
    )
    parser.add_argument(
        "--standard-force-milp",
        action="store_true",
        help="標準スロットの selector を MILP に固定する (greedy 比較用)",
    )
    return parser.parse_args()


def _resolve_psych_profile(args: argparse.Namespace) -> StandardPsychProfile:
    if args.psych_profile is not None:
        return cast(StandardPsychProfile, args.psych_profile)
    if args.no_standard_psych_v1:
        return "off"
    return "v1"


def _coerce_float(value: object, default: float = 0.0) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return default


def _coerce_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return default


def _format_preset_summary(presets: list[dict[str, object]]) -> str:
    lines = [
        "preset          ROI%    hit%   purchase%   n_bets  profit_jpy",
        "--------------  ------  -----  ----------  ------  ----------",
    ]
    for preset in presets:
        key = str(preset.get("key", ""))
        roi_pct = _coerce_float(preset.get("roi")) * 100.0
        hit = _coerce_float(preset.get("hit_rate")) * 100.0
        purchase = _coerce_float(preset.get("purchase_rate")) * 100.0
        n_bets = _coerce_int(preset.get("n_bets"))
        profit = _coerce_int(preset.get("total_profit"))
        lines.append(
            f"{key:14}  {roi_pct:6.1f}  {hit:5.1f}  {purchase:10.1f}  {n_bets:6d}  {profit:10d}",
        )
    return "\n".join(lines)


def main() -> None:
    args = _parse_args()
    run_id = args.run_id or datetime.now(tz=UTC).strftime("%Y%m%d_%H%M%S")
    output_path = args.output_path
    if output_path == DEFAULT_OUTPUT:
        output_path = DEFAULT_OUTPUT.with_name(f"u4_triple_preset_shadow_bt_{run_id}.json")

    cfg = PerformanceAuditConfig(
        performance_test_start=args.performance_test_start,
        performance_test_end=args.performance_test_end,
        params_toml=args.params_toml,
        oof_path=args.oof_path,
        normalize_budget_jpy=int(args.normalize_budget_jpy),
        max_races_per_window=int(args.max_races_per_window),
        lineup_mode="u4_production",
    )
    oof_df, coverage = load_performance_audit_oof(cfg)
    tmp_root = Path(f"artifacts/baseline_phase_t/u4_triple_shadow_bt_{run_id}")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/u4_triple_shadow_bt_{run_id}"),
    )
    remediation = None
    if args.remediation_config.is_file():
        remediation = load_deploy_remediation_config(args.remediation_config)
    standard_psych_profile = _resolve_psych_profile(args)
    standard_force_milp = bool(args.standard_force_milp)
    run_cfg = LongtermRunConfig(
        params_toml=cfg.params_toml,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
        max_races_per_window=cfg.max_races_per_window,
    )
    logger.info(
        "U4 3 プリセット Shadow BT 開始",
        run_id=run_id,
        races=coverage.get("race_count"),
        remediation=str(args.remediation_config) if remediation is not None else None,
        psych_profile=standard_psych_profile,
        standard_force_milp=standard_force_milp,
    )
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=cfg.params_toml,
        settlement_supplements=supplements,
        config=run_cfg,
        remediation=remediation,
        standard_psych_profile=standard_psych_profile,
        standard_force_milp=standard_force_milp,
    )
    artifact: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "run_id": run_id,
        "approach": "u4_triple_preset_shadow_bt",
        "preset_package_version": U4_PRESET_PACKAGE_VERSION,
        "lineup": [slot.key for slot in U4_PRODUCTION_LINEUP_SLOTS],
        "performance_test_period": f"{cfg.performance_test_start}--{cfg.performance_test_end}",
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "params_toml": str(cfg.params_toml),
        "remediation_config": str(args.remediation_config) if remediation is not None else None,
        "standard_psych_profile": standard_psych_profile,
        "standard_force_milp": standard_force_milp,
        "standard_psych_v1": standard_psych_profile == "v1",
        "coverage": coverage,
        "presets": run.presets_out,
        "comparison": run.guide_comparison_stats,
        "preset_extended": run.preset_extended,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = _format_preset_summary(run.presets_out)
    print(summary)  # noqa: T201
    print(f"\nwrote {output_path}")  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("U4 Shadow BT に失敗", error=str(exc))
        sys.exit(1)
