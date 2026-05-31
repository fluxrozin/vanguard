"""OTP-E Sprint 3: プロキシ ablation・replay 突合・人気データ調査."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.odds_trajectory_ablation import (
    evaluate_proxy_ablation_holdout,
    proxy_ablation_summary,
)
from vanguard.analysis.odds_trajectory_eval import (
    DEFAULT_W19_W21_PREDICTIONS,
    OAKS_SAMPLE_RACE_ID,
    run_trajectory_ic_batch,
)
from vanguard.analysis.odds_trajectory_popularity_probe import probe_popularity_shift_data
from vanguard.analysis.odds_trajectory_replay_strata import evaluate_replay_strata_alignment

logger = structlog.get_logger()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OTP-E Sprint 3 バッチ")
    parser.add_argument(
        "--holdout-csv",
        type=Path,
        default=Path("artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv"),
        help="Sprint 2 JOIN CSV (無ければ IC バッチから再生成)",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/otp_e/trajectory_sprint3_w19_w21.json"),
    )
    parser.add_argument(
        "--sample-race-id",
        default=OAKS_SAMPLE_RACE_ID,
    )
    parser.add_argument(
        "--replay-ref",
        type=Path,
        default=Path("artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json"),
    )
    parser.add_argument(
        "--regenerate-join",
        action="store_true",
        help="holdout CSV を使わず IC バッチで JOIN を再生成する",
    )
    return parser.parse_args(argv)


def _load_joined(holdout: Path, *, regenerate: bool) -> pd.DataFrame:
    if regenerate or not holdout.is_file():
        logger.info("JOIN を再生成", regenerate=regenerate, holdout=str(holdout))
        result = run_trajectory_ic_batch(
            week_paths=DEFAULT_W19_W21_PREDICTIONS,
            holdout_csv=holdout,
        )
        return result.joined_frame
    return pd.read_csv(holdout)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    holdout = Path(args.holdout_csv)
    sample_race = str(args.sample_race_id).strip()

    try:
        joined = _load_joined(holdout, regenerate=args.regenerate_join)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        logger.error("JOIN 読込失敗", error=str(exc))
        return 1

    ablation_rows = evaluate_proxy_ablation_holdout(joined)
    ablation_summary = proxy_ablation_summary(ablation_rows)
    replay_alignment = evaluate_replay_strata_alignment(
        joined,
        replay_ref_path=Path(args.replay_ref),
    )
    popularity = probe_popularity_shift_data(race_id=sample_race)

    adoption = "no_go_production"
    if ablation_summary.get("proxy_pass"):
        adoption = "research_continue_no_production"
    elif ablation_summary.get("best_delta_auc_test") is not None:
        adoption = "no_go_production"

    payload = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "sprint": 3,
        "week_labels": ["2026w19", "2026w20", "2026w21"],
        "train_weeks": ["2026w19", "2026w20"],
        "test_week": "2026w21",
        "sample_race_id": sample_race,
        "holdout_csv": str(holdout),
        "proxy_ablation_note": (
            "凍結 predictions + pred_proba へのロジスティック増分。本番 Stage1 walk-forward の再学習は含まない。"
        ),
        "proxy_ablation": [dict(row) for row in ablation_rows],
        "proxy_ablation_summary": ablation_summary,
        "replay_strata_alignment": replay_alignment,
        "popularity_probe": popularity,
        "adoption_recommendation": adoption,
    }

    out_path = Path(args.output_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "OTP-E Sprint 3 完了",
        output_json=str(out_path),
        adoption=adoption,
        best_delta=ablation_summary.get("best_delta_auc_test"),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
