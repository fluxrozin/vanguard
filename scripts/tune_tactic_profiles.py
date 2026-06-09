"""保守・積極戦術プリセットの Optuna チューニング (Phase T OOF 既定)."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.experimental_tactic_tuning import TacticTuneTarget
from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.tactic_profile_tuning import (
    PeerPurchaseRates,
    run_baseline_peer_purchase_rates,
    run_baseline_tactic_metrics,
    run_optuna_tactic_tuning,
    run_optuna_tactic_two_stage,
)

logger = structlog.get_logger()

DEFAULT_PHASE_T_OOF_2023 = Path(
    "artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2023_2024.csv"
)
DEFAULT_PHASE_T_OOF_2024 = Path(
    "artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2024_2025.csv"
)
DEFAULT_OUTPUT = Path("artifacts/monitoring/tactic_profile_tune_phase_t_20260609.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="保守・積極戦術 Optuna チューニング")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_PHASE_T_OOF_2023)
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_PHASE_T_OOF_2024)
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--tactic",
        choices=("aggressive", "conservative", "both"),
        default="both",
        help="最適化対象 (both は積極→保守の順)",
    )
    parser.add_argument(
        "--mode",
        choices=("baseline", "optuna", "optuna-2stage"),
        default="optuna-2stage",
    )
    parser.add_argument("--trials", type=int, default=30, help="単段 Optuna 試行数")
    parser.add_argument("--trials-wide", type=int, default=40, help="2段階: 広探索")
    parser.add_argument("--trials-narrow", type=int, default=20, help="2段階: 狭探索")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--max-races-per-window",
        type=int,
        default=0,
        help="0 で全件。2段階広探索は --wide-max-races を優先",
    )
    parser.add_argument(
        "--wide-max-races-per-window",
        type=int,
        default=500,
        help="2段階広探索の窓あたりレース上限 (0 で全件)",
    )
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--skip-peer-baseline", action="store_true", help="積極用ピア購入率計測を省略")
    parser.add_argument("--export-settlement", action="store_true")
    return parser.parse_args()


def _windows(args: argparse.Namespace) -> dict[str, Path]:
    return {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }


def _run_for_tactic(
    *,
    tactic: TacticTuneTarget,
    args: argparse.Namespace,
    base_params: Any,
    windows: dict[str, Path],
    supplements: dict[str, Path] | None,
    peer_rates: PeerPurchaseRates | None,
) -> dict[str, object]:
    norm = int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None
    max_races = int(args.max_races_per_window)

    if args.mode == "baseline":
        return run_baseline_tactic_metrics(
            tactic=tactic,
            base_params=base_params,
            window_to_path=windows,
            settlement_supplements=supplements,
            max_races_per_window=max_races,
            normalize_budget_jpy=norm,
        )

    peer = peer_rates if tactic == "aggressive" else None

    if args.mode == "optuna":
        return run_optuna_tactic_tuning(
            tactic=tactic,
            base_params=base_params,
            window_to_path=windows,
            settlement_supplements=supplements,
            max_races_per_window=max_races,
            normalize_budget_jpy=norm,
            n_trials=int(args.trials),
            seed=int(args.seed),
            peer_purchase_rates=peer,
        )

    wide_max = int(args.wide_max_races_per_window)
    narrow_max = max_races
    return run_optuna_tactic_two_stage(
        tactic=tactic,
        base_params=base_params,
        window_to_path=windows,
        settlement_supplements=supplements,
        max_races_per_window_wide=wide_max,
        max_races_per_window_narrow=narrow_max,
        normalize_budget_jpy=norm,
        trials_wide=int(args.trials_wide),
        trials_narrow=int(args.trials_narrow),
        seed=int(args.seed),
        peer_purchase_rates=peer,
    )


def main() -> None:
    args = _parse_args()
    windows = _windows(args)
    base_params = load_params_from_toml(args.params_toml)
    supplements = resolve_settlement_supplements(
        window_to_path=windows,
        settlement_dir=args.settlement_dir,
        export_missing=args.export_settlement,
    )

    tactics: list[TacticTuneTarget] = ["aggressive", "conservative"] if args.tactic == "both" else [args.tactic]

    peer_rates: PeerPurchaseRates | None = None
    if "aggressive" in tactics and not args.skip_peer_baseline and args.mode != "baseline":
        logger.info("積極スコア用ピア購入率を計測")
        peer_rates = run_baseline_peer_purchase_rates(
            base_params=base_params,
            window_to_path=windows,
            settlement_supplements=supplements,
            max_races_per_window=int(args.max_races_per_window) or int(args.wide_max_races_per_window),
            normalize_budget_jpy=int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None,
        )
        logger.info(
            "ピア購入率",
            diversified=peer_rates["diversified"],
            conservative=peer_rates["conservative"],
        )

    runs: list[dict[str, object]] = []
    for tactic in tactics:
        logger.info("戦術チューニング開始", tactic=tactic, mode=args.mode)
        result = _run_for_tactic(
            tactic=tactic,
            args=args,
            base_params=base_params,
            windows=windows,
            supplements=supplements,
            peer_rates=peer_rates,
        )
        runs.append(result)
        best_metrics_raw = result.get("best_metrics") or result.get("metrics")
        best_metrics = as_dict(best_metrics_raw)
        if best_metrics:
            logger.info(
                "戦術チューニング完了",
                tactic=tactic,
                roi=as_float(best_metrics.get("roi")),
                purchase_rate=as_float(best_metrics.get("purchase_rate")),
                score=result.get("best_score") or result.get("score"),
            )

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": "tactic_profile_optuna",
        "mode": args.mode,
        "params_toml": str(args.params_toml),
        "predictions": {k: str(v) for k, v in windows.items()},
        "normalize_budget_jpy": int(args.normalize_budget_jpy),
        "peer_purchase_rates": peer_rates,
        "runs": runs,
    }
    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    args.output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("artifact 出力", path=str(args.output_path))


if __name__ == "__main__":
    main()
