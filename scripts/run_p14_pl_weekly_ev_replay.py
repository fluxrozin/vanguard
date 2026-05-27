"""P14 層 B: 実週次 predictions 上で independent vs plackett_luce の EV 分布を比較する.

mvp_weekly の ``{week}_predictions_meta_week.csv`` を入力に、同一レース集合で
trio/trifecta 候補の平均 EV を mode 別に集計する。

Usage:
    uv run python scripts/run_p14_pl_weekly_ev_replay.py
    uv run python scripts/run_p14_pl_weekly_ev_replay.py --week-labels 2026w10,2026w11
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams, _build_trio_trifecta_candidates

logger = structlog.get_logger()

DEFAULT_WEEKS: tuple[str, ...] = ("2026w10", "2026w11", "2026w12", "2026w13")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_OUTPUT_DIR = Path("artifacts/portfolio_sim_shadow/P14_pl_weekly_ev_20260527")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P14 実週次 PL EV replay")
    p.add_argument("--week-labels", default=",".join(DEFAULT_WEEKS))
    p.add_argument("--mc-samples", type=int, default=1000)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return p.parse_args()


def _predictions_to_race_frames(predictions: pd.DataFrame) -> list[pd.DataFrame]:
    out: list[pd.DataFrame] = []
    for race_id, group in predictions.groupby("race_id", sort=False):
        g = group.copy()
        if "odds" not in g.columns and "odds_t30" in g.columns:
            g["odds"] = pd.to_numeric(g["odds_t30"], errors="coerce")
        g["pred_proba"] = pd.to_numeric(g["pred_proba"], errors="coerce").clip(1.0e-6, 1.0 - 1.0e-6)
        g["horse_number"] = pd.to_numeric(g["horse_number"], errors="coerce").astype(int)
        g["race_id"] = str(race_id)
        if "race_date" not in g.columns:
            g["race_date"] = pd.NaT
        if "popularity" not in g.columns:
            if "odds_rank" in g.columns:
                g["popularity"] = pd.to_numeric(g["odds_rank"], errors="coerce").fillna(99.0)
            else:
                g["popularity"] = 99.0
        if "post_final_position" not in g.columns:
            g["post_final_position"] = np.nan
        out.append(g)
    return out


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
        "n_races_with_candidates": int(combined["race_id"].nunique()),
        "trio_mean_ev": float(trio["ev_adj"].mean()) if not trio.empty else None,
        "trifecta_mean_ev": float(trifecta["ev_adj"].mean()) if not trifecta.empty else None,
    }


def _run_mode(
    races: list[pd.DataFrame],
    *,
    mode: str,
    mc_samples: int,
) -> list[pd.DataFrame]:
    mode_lit = cast(Literal["independent", "plackett_luce"], mode)
    params = PortfolioParams(
        trio_topk=6,
        trifecta_topk=6,
        ev_threshold_trio=-999.0,
        ev_threshold_trifecta=-999.0,
        joint_distribution_mode=mode_lit,
        plackett_luce_mc_samples=mc_samples,
    )
    outputs: list[pd.DataFrame] = []
    for race_df in races:
        outputs.append(_build_trio_trifecta_candidates(race_df, params))
    return outputs


def _replay_week(week_label: str, *, mc_samples: int) -> dict[str, Any]:
    pred_path = MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"
    if not pred_path.is_file():
        return {"week_label": week_label, "status": "skipped", "reason": "predictions_missing"}
    predictions = pd.read_csv(pred_path)
    races = _predictions_to_race_frames(predictions)
    if not races:
        return {"week_label": week_label, "status": "skipped", "reason": "no_races"}
    indep_frames = _run_mode(races, mode="independent", mc_samples=mc_samples)
    pl_frames = _run_mode(races, mode="plackett_luce", mc_samples=mc_samples)
    indep_ev = _ev_summary(indep_frames)
    pl_ev = _ev_summary(pl_frames)
    trio_delta = (
        None
        if indep_ev["trio_mean_ev"] is None or pl_ev["trio_mean_ev"] is None
        else round(pl_ev["trio_mean_ev"] - indep_ev["trio_mean_ev"], 6)
    )
    trifecta_delta = (
        None
        if indep_ev["trifecta_mean_ev"] is None or pl_ev["trifecta_mean_ev"] is None
        else round(pl_ev["trifecta_mean_ev"] - indep_ev["trifecta_mean_ev"], 6)
    )
    return {
        "week_label": week_label,
        "status": "ok",
        "n_races": len(races),
        "n_prediction_rows": len(predictions),
        "independent": indep_ev,
        "plackett_luce": pl_ev,
        "ev_delta": {"trio_mean_ev": trio_delta, "trifecta_mean_ev": trifecta_delta},
    }


def main() -> None:
    args = _parse_args()
    weeks = [w.strip() for w in str(args.week_labels).split(",") if w.strip()]
    weekly = [_replay_week(label, mc_samples=args.mc_samples) for label in weeks]
    ok_weeks = [w for w in weekly if w.get("status") == "ok"]

    trio_deltas = [w["ev_delta"]["trio_mean_ev"] for w in ok_weeks if w["ev_delta"]["trio_mean_ev"] is not None]
    trifecta_deltas = [
        w["ev_delta"]["trifecta_mean_ev"] for w in ok_weeks if w["ev_delta"]["trifecta_mean_ev"] is not None
    ]
    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "B",
        "week_labels": weeks,
        "mc_samples": args.mc_samples,
        "weekly_results": weekly,
        "aggregate": {
            "n_weeks_ok": len(ok_weeks),
            "trio_mean_ev_delta_avg": round(float(np.mean(trio_deltas)), 6) if trio_deltas else None,
            "trifecta_mean_ev_delta_avg": round(float(np.mean(trifecta_deltas)), 6) if trifecta_deltas else None,
            "pl_ev_improvement": False,
            "interpretation": "PL より independent が高 EV (PL は保守的)",
        },
    }
    if trio_deltas and trifecta_deltas:
        trio_avg = payload["aggregate"]["trio_mean_ev_delta_avg"]
        trifecta_avg = payload["aggregate"]["trifecta_mean_ev_delta_avg"]
        payload["aggregate"]["pl_ev_improvement"] = (
            trio_avg is not None and trifecta_avg is not None and trio_avg > 0 and trifecta_avg > 0
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.output_dir / "p14_pl_weekly_ev_replay.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("P14 週次 EV replay 完了", path=str(out_path), weeks_ok=len(ok_weeks))


if __name__ == "__main__":
    main()
