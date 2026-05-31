#!/usr/bin/env python3
"""リアルタイム ML とパイプライン CSV の予測ソース乖離を監査する."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.inference_engine import predict_race as ml_predict_race
from vanguard.services.prediction_service import (
    _apply_runtime_snapshot_odds,
    _build_pipeline_candidates,
    _load_portfolio_params,
    _resolve_runtime_adjustments,
    _runtime_minute_correction_profile,
)
from vanguard.services.race_service import get_race_detail

logger = structlog.get_logger()

DEFAULT_WARN_L1 = 0.15
DEFAULT_WARN_TOP_MATCH = 0.70
DEFAULT_WARN_RT_FAILURE = 0.10


@dataclass(frozen=True, slots=True)
class RaceDivergenceRow:
    """1 レース分の乖離監査行."""

    race_id: str
    pipeline_available: bool
    realtime_attempted: bool
    realtime_success: bool
    l1_win_prob: float | None
    top_horse_match: bool | None
    pipeline_top_horse: int | None
    realtime_top_horse: int | None


def _win_prob_vector(
    predictions: list[tuple[int, float]],
) -> dict[int, float]:
    total = sum(p for _, p in predictions)
    if total <= 0:
        return {}
    return {hn: p / total for hn, p in predictions}


def _top_horse(probs: dict[int, float]) -> int | None:
    if not probs:
        return None
    return max(probs.items(), key=lambda item: (item[1], -item[0]))[0]


def _l1_distance(a: dict[int, float], b: dict[int, float]) -> float | None:
    if not a or not b:
        return None
    keys = set(a) | set(b)
    return float(sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys))


def audit_race(
    *,
    race_id: str,
    params: PortfolioParams,
    runtime_odds_factor: float,
    runtime_slippage_rate: float | None,
    runtime_minute_bucket: str,
    runtime_correction_profile: dict[str, float],
) -> RaceDivergenceRow | None:
    detail = get_race_detail(race_id)
    if detail is None:
        return None
    detail, _, applied_minutes, _observations = _apply_runtime_snapshot_odds(detail)
    odds_factor, slippage, bucket = _resolve_runtime_adjustments(
        applied_minutes_before=applied_minutes,
        base_slippage_rate=params.odds_slippage_rate,
        profile=runtime_correction_profile,
    )
    _ = odds_factor, slippage, bucket

    pipeline_tickets, _ = _build_pipeline_candidates(
        detail,
        params=params,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
    )
    pipeline_available = bool(pipeline_tickets)

    rt_outcome = ml_predict_race(race_id)
    realtime_attempted = True
    realtime_success = rt_outcome.predictions is not None and bool(rt_outcome.predictions)

    pipeline_probs: dict[int, float] = {}
    if pipeline_available:
        from vanguard.services.prediction_service import _load_pipeline_predictions

        dataset = _load_pipeline_predictions()
        if dataset is not None:
            rows = dataset[dataset["race_id"] == str(race_id)].copy()
            rows = rows.dropna(subset=["horse_number", "pred_proba"])
            if not rows.empty:
                rows["horse_number"] = rows["horse_number"].astype(int)
                rows["pred_proba"] = rows["pred_proba"].astype(float)
                total = float(rows["pred_proba"].sum())
                if total > 0:
                    for row in rows.itertuples(index=False):
                        pipeline_probs[int(row.horse_number)] = float(row.pred_proba) / total

    realtime_probs: dict[int, float] = {}
    if realtime_success and rt_outcome.predictions is not None:
        realtime_probs = _win_prob_vector(rt_outcome.predictions)

    l1 = _l1_distance(pipeline_probs, realtime_probs)
    p_top = _top_horse(pipeline_probs)
    r_top = _top_horse(realtime_probs)
    top_match = p_top == r_top if p_top is not None and r_top is not None else None

    return RaceDivergenceRow(
        race_id=str(race_id),
        pipeline_available=pipeline_available,
        realtime_attempted=realtime_attempted,
        realtime_success=realtime_success,
        l1_win_prob=l1,
        top_horse_match=top_match,
        pipeline_top_horse=p_top,
        realtime_top_horse=r_top,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="予測ソース乖離監査")
    parser.add_argument("--predictions-meta-path", required=True, help="predictions_meta.csv のパス")
    parser.add_argument("--max-races", type=int, default=100, help="監査する最大レース数")
    parser.add_argument("--output-path", required=True, help="JSON 出力パス")
    parser.add_argument("--warn-l1", type=float, default=DEFAULT_WARN_L1)
    parser.add_argument("--warn-top-match-rate", type=float, default=DEFAULT_WARN_TOP_MATCH)
    parser.add_argument("--warn-realtime-failure-rate", type=float, default=DEFAULT_WARN_RT_FAILURE)
    args = parser.parse_args()

    meta_path = Path(args.predictions_meta_path)
    df = pd.read_csv(meta_path, usecols=["race_id"])
    race_ids = df["race_id"].astype(str).drop_duplicates().head(args.max_races).tolist()

    params = _load_portfolio_params()
    profile = _runtime_minute_correction_profile()
    runtime_odds_factor, runtime_slippage_rate, runtime_minute_bucket = _resolve_runtime_adjustments(
        applied_minutes_before=30,
        base_slippage_rate=params.odds_slippage_rate,
        profile=profile,
    )

    rows: list[RaceDivergenceRow] = []
    for race_id in race_ids:
        row = audit_race(
            race_id=race_id,
            params=params,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=profile,
        )
        if row is not None:
            rows.append(row)

    l1_values = [r.l1_win_prob for r in rows if r.l1_win_prob is not None]
    top_matches = [r.top_horse_match for r in rows if r.top_horse_match is not None]
    rt_failures = [not r.realtime_success for r in rows if r.realtime_attempted]

    mean_l1 = float(sum(l1_values) / len(l1_values)) if l1_values else None
    top_match_rate = float(sum(1 for m in top_matches if m) / len(top_matches)) if top_matches else None
    rt_failure_rate = float(sum(rt_failures) / len(rt_failures)) if rt_failures else None

    warnings: list[str] = []
    if mean_l1 is not None and mean_l1 > args.warn_l1:
        warnings.append(f"mean_l1_win_prob={mean_l1:.4f} > {args.warn_l1}")
    if top_match_rate is not None and top_match_rate < args.warn_top_match_rate:
        warnings.append(f"top_horse_match_rate={top_match_rate:.4f} < {args.warn_top_match_rate}")
    if rt_failure_rate is not None and rt_failure_rate > args.warn_realtime_failure_rate:
        warnings.append(f"realtime_failure_rate={rt_failure_rate:.4f} > {args.warn_realtime_failure_rate}")

    payload = {
        "generated_at": datetime.now().isoformat(),
        "predictions_meta_path": str(meta_path.resolve()),
        "n_races_requested": len(race_ids),
        "n_races_audited": len(rows),
        "mean_l1_win_prob": mean_l1,
        "top_horse_match_rate": top_match_rate,
        "realtime_failure_rate": rt_failure_rate,
        "warnings": warnings,
        "thresholds": {
            "warn_l1": args.warn_l1,
            "warn_top_match_rate": args.warn_top_match_rate,
            "warn_realtime_failure_rate": args.warn_realtime_failure_rate,
        },
        "rows": [asdict(r) for r in rows],
    }

    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "予測ソース乖離監査を完了",
        output_path=str(out_path.resolve()),
        n_audited=len(rows),
        warnings=warnings,
    )


if __name__ == "__main__":
    main()
