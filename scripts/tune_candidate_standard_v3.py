"""候補標準 v3 の grid / Optuna チューニング (固定 OOF)."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.candidate_v3_tuning import (
    count_oof_races,
    grid_search_ev_offset_track,
    grid_search_gate4_strict_track,
    grid_search_or_hit_track,
    grid_search_tuning_specs,
    grid_search_tuning_specs_quick,
    grid_search_tuning_specs_rebalance,
    pick_best_tuning_result,
    run_candidate_tuning_metrics,
    run_optuna_two_stage,
    run_three_track_grid,
    score_candidate_experiment_metrics,
    tuning_from_optuna_trial,
)
from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_V3_TUNING,
    CandidateTuningParams,
)
from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_OOF_WINDOWS,
    DEFAULT_PARAMS_TOML,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml

logger = structlog.get_logger()

DEFAULT_OUTPUT = Path("artifacts/monitoring/candidate_v3_tune_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="候補標準 v3 チューニング (grid / Optuna)")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--mode",
        choices=(
            "grid",
            "grid-rebalance",
            "grid-tracks",
            "grid-or-hit",
            "grid-gate4",
            "grid-ev",
            "optuna",
            "optuna-2stage",
            "baseline",
        ),
        default="grid",
    )
    parser.add_argument("--quick-grid", action="store_true", help="狭い格子 (スモーク)")
    parser.add_argument("--trials", type=int, default=40, help="Optuna 試行数 (単段)")
    parser.add_argument("--trials-wide", type=int, default=80, help="2段階: 広探索 trial 数")
    parser.add_argument("--trials-narrow", type=int, default=40, help="2段階: 狭探索 trial 数")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--normalize-budget-jpy",
        type=int,
        default=3000,
        help="レース予算 (0 で各 tuning の race_budget を使用)",
    )
    parser.add_argument("--export-settlement", action="store_true")
    return parser.parse_args()


def _tuning_to_dict(tuning: CandidateTuningParams) -> dict[str, object]:
    return asdict(tuning)


def _run_one(
    *,
    name: str,
    tuning: CandidateTuningParams,
    base_params: Any,
    windows: dict[str, Path],
    supplements: dict[str, Path] | None,
    max_races: int,
    normalize_budget: int | None,
    total_oof_races: int = 0,
    rebalance_score: bool = False,
) -> dict[str, object]:
    metrics = run_candidate_tuning_metrics(
        tuning=tuning,
        base_params=base_params,
        window_to_path=windows,
        settlement_supplements=supplements,
        max_races_per_window=max_races,
        normalize_budget_jpy=normalize_budget,
    )
    score = score_candidate_experiment_metrics(
        metrics,
        util_target=tuning.budget_util_target,
        total_oof_races=total_oof_races,
        rebalance=rebalance_score,
    )
    return {
        "name": name,
        "score": score,
        "tuning": _tuning_to_dict(tuning),
        "metrics": dict(metrics),
    }


def _track_specs(mode: str) -> list[tuple[str, CandidateTuningParams]]:
    if mode == "grid-or-hit":
        return grid_search_or_hit_track()
    if mode == "grid-gate4":
        return grid_search_gate4_strict_track()
    if mode == "grid-ev":
        return grid_search_ev_offset_track()
    msg = f"unsupported track mode: {mode}"
    raise ValueError(msg)


def _run_grid(
    args: argparse.Namespace,
    windows: dict[str, Path],
    supplements: dict[str, Path] | None,
    *,
    rebalance: bool = False,
    track_mode: str | None = None,
) -> list[dict[str, object]]:
    if track_mode is not None:
        specs = _track_specs(track_mode)
    elif rebalance:
        specs = grid_search_tuning_specs_rebalance()
    elif args.quick_grid:
        specs = grid_search_tuning_specs_quick()
    else:
        specs = grid_search_tuning_specs()
    base_params = load_params_from_toml(args.params_toml)
    norm = int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None
    oof_races = count_oof_races(windows, max_races_per_window=int(args.max_races_per_window))
    results: list[dict[str, object]] = []
    for idx, (name, tuning) in enumerate(specs):
        logger.info("grid 試行", index=idx + 1, total=len(specs), name=name)
        results.append(
            _run_one(
                name=name,
                tuning=tuning,
                base_params=base_params,
                windows=windows,
                supplements=supplements,
                max_races=int(args.max_races_per_window),
                normalize_budget=norm,
                total_oof_races=oof_races,
                rebalance_score=rebalance,
            )
        )
    results.sort(key=lambda row: float(row["score"]), reverse=True)
    return results


def _run_optuna(
    args: argparse.Namespace,
    windows: dict[str, Path],
    supplements: dict[str, Path] | None,
) -> list[dict[str, object]]:
    import optuna

    base_params = load_params_from_toml(args.params_toml)
    norm = int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None
    trial_rows: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        tuning = tuning_from_optuna_trial(trial)
        metrics = run_candidate_tuning_metrics(
            tuning=tuning,
            base_params=base_params,
            window_to_path=windows,
            settlement_supplements=supplements,
            max_races_per_window=int(args.max_races_per_window),
            normalize_budget_jpy=norm,
        )
        score = score_candidate_experiment_metrics(metrics)
        trial.set_user_attr("metrics", dict(metrics))
        trial.set_user_attr("tuning", _tuning_to_dict(tuning))
        trial_rows.append(
            {
                "trial": trial.number,
                "score": score,
                "tuning": _tuning_to_dict(tuning),
                "metrics": dict(metrics),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=int(args.seed))
    study = optuna.create_study(direction="maximize", sampler=sampler)
    study.optimize(objective, n_trials=int(args.trials), show_progress_bar=False)

    best = study.best_trial
    return [
        {
            "mode": "optuna",
            "best_trial": best.number,
            "best_score": best.value,
            "best_tuning": best.user_attrs.get("tuning"),
            "best_metrics": best.user_attrs.get("metrics"),
            "trials": trial_rows,
        }
    ]


def _run_baseline(
    args: argparse.Namespace,
    windows: dict[str, Path],
    supplements: dict[str, Path] | None,
) -> list[dict[str, object]]:
    from vanguard.analysis.experimental_preset_candidate import CandidateTuningParams

    base_params = load_params_from_toml(args.params_toml)
    norm = int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None
    rows: list[dict[str, object]] = []
    for label, tuning in (
        ("v2_defaults", CandidateTuningParams.v2_defaults()),
        ("v3_defaults", CANDIDATE_V3_TUNING),
    ):
        rows.append(
            _run_one(
                name=label,
                tuning=tuning,
                base_params=base_params,
                windows=windows,
                supplements=supplements,
                max_races=int(args.max_races_per_window),
                normalize_budget=norm,
            )
        )
    rows.sort(key=lambda row: float(row["score"]), reverse=True)
    return rows


def main() -> None:
    args = _parse_args()
    window_to_path = {"2023_2024": args.oof_2023, "2024_2025": args.oof_2024}
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)

    supplements = resolve_settlement_supplements(
        window_to_path=resolved,
        settlement_dir=args.settlement_dir,
        export_missing=bool(args.export_settlement),
        force_export=False,
    )

    if args.mode == "grid":
        results = _run_grid(args, resolved, supplements)
    elif args.mode == "grid-rebalance":
        results = _run_grid(args, resolved, supplements, rebalance=True)
    elif args.mode in ("grid-or-hit", "grid-gate4", "grid-ev"):
        results = _run_grid(args, resolved, supplements, rebalance=True, track_mode=args.mode)
    elif args.mode == "grid-tracks":
        base_params = load_params_from_toml(args.params_toml)
        norm = int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None
        oof_races = count_oof_races(resolved, max_races_per_window=int(args.max_races_per_window))

        def _run_one_tracks(name: str, tuning: CandidateTuningParams) -> dict[str, object]:
            return _run_one(
                name=name,
                tuning=tuning,
                base_params=base_params,
                windows=resolved,
                supplements=supplements,
                max_races=int(args.max_races_per_window),
                normalize_budget=norm,
                total_oof_races=oof_races,
                rebalance_score=True,
            )

        tracks_payload = run_three_track_grid(run_one_fn=_run_one_tracks)
        results = [{"mode": "grid-tracks", "tracks": tracks_payload}]
    elif args.mode == "optuna":
        results = _run_optuna(args, resolved, supplements)
    elif args.mode == "optuna-2stage":
        base_params = load_params_from_toml(args.params_toml)
        norm = int(args.normalize_budget_jpy) if int(args.normalize_budget_jpy) > 0 else None
        results = [
            run_optuna_two_stage(
                base_params=base_params,
                window_to_path=resolved,
                settlement_supplements=supplements,
                max_races_per_window=int(args.max_races_per_window),
                normalize_budget_jpy=norm,
                trials_wide=int(args.trials_wide),
                trials_narrow=int(args.trials_narrow),
                seed=int(args.seed),
            )
        ]
    else:
        results = _run_baseline(args, resolved, supplements)

    payload: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "mode": args.mode,
        "quick_grid": bool(args.quick_grid),
        "max_races_per_window": int(args.max_races_per_window),
        "normalize_budget_jpy": int(args.normalize_budget_jpy),
        "params_toml": str(args.params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "score_util_target": 0.85,
        "score_util_min": 0.72,
        "results": results,
    }
    if args.mode == "grid-tracks" and results:
        payload["oof_race_count"] = count_oof_races(
            resolved,
            max_races_per_window=int(args.max_races_per_window),
        )
        tracks = as_dict(results[0].get("tracks"))
        if tracks:
            payload["tracks"] = tracks
            for key in ("or_hit", "gate4_strict", "ev_offset"):
                block = as_dict(tracks.get(key))
                best = block.get("best")
                if best is not None:
                    payload[f"best_{key}"] = best
    elif results and args.mode in (
        "grid",
        "grid-rebalance",
        "grid-or-hit",
        "grid-gate4",
        "grid-ev",
        "baseline",
        "optuna",
        "optuna-2stage",
    ):
        if args.mode.startswith("grid-"):
            best = pick_best_tuning_result(cast(list[dict[str, object]], results))
        else:
            best = results[0]
        payload["best"] = best if best is not None else results[0]
    if args.mode in ("grid-rebalance", "grid-tracks", "grid-or-hit", "grid-gate4", "grid-ev", "optuna-2stage"):
        payload["score_rebalance"] = True

    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    args.output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("チューニング artifact を出力", path=str(args.output_path), mode=args.mode)
    print(f"wrote {args.output_path} mode={args.mode}")  # noqa: T201


if __name__ == "__main__":
    main()
