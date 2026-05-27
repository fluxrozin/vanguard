"""P14 層 B: Plackett-Luce Portfolio Shadow ベンチマーク.

``joint_distribution_mode`` の independent vs plackett_luce を同一合成レース集合で
計測し、計算時間比 (PL / independent) と trio/trifecta EV 分布差分を JSON 出力する。

Usage:
    uv run python scripts/run_p14_pl_shadow_benchmark.py
    uv run python scripts/run_p14_pl_shadow_benchmark.py --n-races 200 --mc-samples 1000
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams, _build_trio_trifecta_candidates

logger = structlog.get_logger()

DEFAULT_OUTPUT_DIR = Path("artifacts/portfolio_sim_shadow/P14_pl_benchmark_20260527")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P14 Plackett-Luce Portfolio Shadow ベンチマーク")
    p.add_argument("--n-races", type=int, default=120, help="合成レース数")
    p.add_argument("--n-horses", type=int, default=16, help="1 レースあたりの出走頭数")
    p.add_argument("--mc-samples", type=int, default=1000, help="PL MC サンプル数")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    p.add_argument("--time-ratio-max", type=float, default=1.3, help="合格ライン (PL/independent)")
    return p.parse_args()


def _make_synthetic_race_df(*, race_id: str, n_horses: int, rng: np.random.Generator) -> pd.DataFrame:
    probas = np.sort(rng.uniform(0.02, 0.25, n_horses))[::-1]
    probas = probas / probas.sum()
    odds = np.clip(1.0 / probas * rng.uniform(0.75, 0.95), 1.5, 200.0)
    positions = rng.permutation(n_horses) + 1
    return pd.DataFrame(
        {
            "race_id": [race_id] * n_horses,
            "race_date": pd.Timestamp("2026-01-01"),
            "horse_number": list(range(1, n_horses + 1)),
            "pred_proba": probas,
            "odds": odds,
            "popularity": list(range(1, n_horses + 1)),
            "post_final_position": positions,
        }
    )


def _run_mode(
    *,
    races: list[pd.DataFrame],
    mode: str,
    mc_samples: int,
) -> tuple[float, list[pd.DataFrame]]:
    mode_lit = cast(Literal["independent", "plackett_luce"], mode)
    params = PortfolioParams(
        trio_topk=6,
        trifecta_topk=6,
        ev_threshold_trio=-999.0,
        ev_threshold_trifecta=-999.0,
        joint_distribution_mode=mode_lit,
        plackett_luce_mc_samples=mc_samples,
    )
    t0 = time.perf_counter()
    outputs: list[pd.DataFrame] = []
    for race_df in races:
        outputs.append(_build_trio_trifecta_candidates(race_df, params))
    elapsed = time.perf_counter() - t0
    return elapsed, outputs


def _ev_summary(frames: list[pd.DataFrame]) -> dict[str, Any]:
    if not frames:
        return {"trio_mean_ev": None, "trifecta_mean_ev": None, "n_candidates": 0}
    combined = pd.concat(frames, ignore_index=True)
    if combined.empty:
        return {"trio_mean_ev": None, "trifecta_mean_ev": None, "n_candidates": 0}
    trio = combined[combined["bet_type"] == "trio"]
    trifecta = combined[combined["bet_type"] == "trifecta"]
    return {
        "n_candidates": len(combined),
        "trio_mean_ev": float(trio["ev_adj"].mean()) if not trio.empty else None,
        "trifecta_mean_ev": float(trifecta["ev_adj"].mean()) if not trifecta.empty else None,
        "trio_mean_p_hit": float(trio["p_hit"].mean()) if not trio.empty else None,
        "trifecta_mean_p_hit": float(trifecta["p_hit"].mean()) if not trifecta.empty else None,
    }


def main() -> None:
    args = _parse_args()
    rng = np.random.default_rng(42)
    races = [_make_synthetic_race_df(race_id=f"R{i:04d}", n_horses=args.n_horses, rng=rng) for i in range(args.n_races)]

    indep_elapsed, indep_frames = _run_mode(races=races, mode="independent", mc_samples=args.mc_samples)
    pl_elapsed, pl_frames = _run_mode(races=races, mode="plackett_luce", mc_samples=args.mc_samples)

    time_ratio = pl_elapsed / indep_elapsed if indep_elapsed > 0 else float("inf")
    pass_time = time_ratio <= args.time_ratio_max

    indep_ev = _ev_summary(indep_frames)
    pl_ev = _ev_summary(pl_frames)

    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "n_races": args.n_races,
        "n_horses": args.n_horses,
        "mc_samples": args.mc_samples,
        "elapsed_seconds": {
            "independent": round(indep_elapsed, 4),
            "plackett_luce": round(pl_elapsed, 4),
            "ratio_pl_over_independent": round(time_ratio, 4),
        },
        "time_ratio_pass": pass_time,
        "time_ratio_max": args.time_ratio_max,
        "ev_summary": {
            "independent": indep_ev,
            "plackett_luce": pl_ev,
        },
        "ev_delta": {
            "trio_mean_ev": (
                None
                if indep_ev["trio_mean_ev"] is None or pl_ev["trio_mean_ev"] is None
                else round(pl_ev["trio_mean_ev"] - indep_ev["trio_mean_ev"], 6)
            ),
            "trifecta_mean_ev": (
                None
                if indep_ev["trifecta_mean_ev"] is None or pl_ev["trifecta_mean_ev"] is None
                else round(pl_ev["trifecta_mean_ev"] - indep_ev["trifecta_mean_ev"], 6)
            ),
        },
        "status": "PASS" if pass_time else "FAIL_TIME",
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.output_dir / "p14_pl_shadow_benchmark.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "P14 ベンチマーク完了",
        path=str(out_path),
        time_ratio=time_ratio,
        pass_time=pass_time,
    )
    if not pass_time:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
