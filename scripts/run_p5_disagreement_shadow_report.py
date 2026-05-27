"""P5 Phase 5.C — Decision vs Portfolio disagreement 集計 (層 B).

``race_decision_snapshot.csv`` と Decision モデルスコアを突合し、
runbook §5.3 Phase 5.C の不一致レース事後解析テンプレを出力する。

Usage:
    uv run task analysis:p5-disagreement-shadow-report
    uv run python scripts/run_p5_disagreement_shadow_report.py --week-labels 2026w10,2026w11
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.decision_read_shadow import normalize_weekly_predictions_for_decision
from vanguard.analysis.decision_scorer import compare_decisions, score_predictions, score_race_decision

logger = structlog.get_logger()

DEFAULT_WEEKS: tuple[str, ...] = ("2026w10", "2026w11", "2026w12", "2026w13")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_MODEL = Path("artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl")
DEFAULT_OUTPUT_DIR = Path("artifacts/decision_dataset/p5_disagreement_shadow_20260527")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P5 disagreement shadow report (層 B)")
    p.add_argument("--week-labels", default=",".join(DEFAULT_WEEKS))
    p.add_argument("--model-path", type=Path, default=DEFAULT_MODEL)
    p.add_argument("--threshold", type=float, default=0.05, help="decision_recommend_race の BET 閾値")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    p.add_argument("--mvp-weekly-dir", type=Path, default=MVP_WEEKLY_DIR)
    return p.parse_args()


def _load_week_inputs(
    week_label: str,
    *,
    mvp_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    snap_path = mvp_dir / f"{week_label}_race_decision_snapshot.csv"
    pred_path = mvp_dir / f"{week_label}_predictions_meta_week.csv"
    if not snap_path.is_file():
        logger.warning("snapshot_missing", week=week_label, path=str(snap_path))
        return None
    if not pred_path.is_file():
        logger.warning("predictions_missing", week=week_label, path=str(pred_path))
        return None
    snap = pd.read_csv(snap_path)
    pred = pd.read_csv(pred_path)
    return snap, pred


def _analyze_week(
    week_label: str,
    *,
    snap: pd.DataFrame,
    pred: pd.DataFrame,
    model_path: Path,
    threshold: float,
) -> dict[str, Any]:
    race_decision = snap[["race_id", "decision", "no_bet_reason"]].copy()
    race_decision["race_id"] = race_decision["race_id"].astype(str)

    normalized = normalize_weekly_predictions_for_decision(pred)
    scored = score_predictions(normalized, model_path, threshold=threshold, feature_set="v0_2")
    scored["race_id"] = scored["race_id"].astype(str)
    merged = score_race_decision(race_decision, scored)
    cmp = compare_decisions(merged)

    rule_only_ids = cmp.get("rule_bet_decision_nobet_race_ids", [])
    decision_only_ids = cmp.get("rule_nobet_decision_bet_race_ids", [])

    rule_only_detail: list[dict[str, str | float]] = []
    if isinstance(rule_only_ids, list) and rule_only_ids:
        subset = merged[merged["race_id"].isin(rule_only_ids)]
        for _, row in subset.iterrows():
            rule_only_detail.append(
                {
                    "race_id": str(row["race_id"]),
                    "portfolio_decision": str(row["decision"]),
                    "decision_recommend_race": str(row["decision_recommend_race"]),
                    "decision_score_max": float(row["decision_score_max"]),
                    "no_bet_reason": str(row.get("no_bet_reason", "") or ""),
                }
            )

    decision_only_detail: list[dict[str, str | float]] = []
    if isinstance(decision_only_ids, list) and decision_only_ids:
        subset = merged[merged["race_id"].isin(decision_only_ids)]
        for _, row in subset.iterrows():
            decision_only_detail.append(
                {
                    "race_id": str(row["race_id"]),
                    "portfolio_decision": str(row["decision"]),
                    "decision_recommend_race": str(row["decision_recommend_race"]),
                    "decision_score_max": float(row["decision_score_max"]),
                    "no_bet_reason": str(row.get("no_bet_reason", "") or ""),
                }
            )

    return {
        "week_label": week_label,
        "n_races_snapshot": len(race_decision),
        "threshold": threshold,
        "compare": cmp,
        "rule_bet_decision_nobet_detail": rule_only_detail,
        "rule_nobet_decision_bet_detail": decision_only_detail,
    }


def _aggregate(week_results: list[dict[str, Any]]) -> dict[str, Any]:
    total_races = 0
    total_agree = 0
    total_rule_only = 0
    total_decision_only = 0
    for wr in week_results:
        cmp = wr.get("compare", {})
        if cmp.get("status") != "ok":
            continue
        n = int(cmp.get("n_races", 0))
        total_races += n
        total_agree += int(cmp.get("agree_bet", 0)) + int(cmp.get("agree_nobet", 0))
        total_rule_only += int(cmp.get("rule_bet_decision_nobet", 0))
        total_decision_only += int(cmp.get("rule_nobet_decision_bet", 0))
    return {
        "n_weeks": len(week_results),
        "total_races": total_races,
        "total_agreement_rate": total_agree / total_races if total_races > 0 else 0.0,
        "total_rule_bet_decision_nobet": total_rule_only,
        "total_rule_nobet_decision_bet": total_decision_only,
    }


def main() -> None:
    args = _parse_args()
    if not args.model_path.is_file():
        msg = f"モデルが見つからない: {args.model_path}"
        raise FileNotFoundError(msg)

    week_labels = [w.strip() for w in args.week_labels.split(",") if w.strip()]
    week_results: list[dict[str, Any]] = []
    for week in week_labels:
        loaded = _load_week_inputs(week, mvp_dir=args.mvp_weekly_dir)
        if loaded is None:
            continue
        snap, pred = loaded
        week_results.append(
            _analyze_week(
                week,
                snap=snap,
                pred=pred,
                model_path=args.model_path,
                threshold=args.threshold,
            )
        )

    if not week_results:
        msg = "解析対象週が 0 件"
        raise RuntimeError(msg)

    summary: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "model_path": str(args.model_path),
        "threshold": args.threshold,
        "week_labels": week_labels,
        "weeks_analyzed": [w["week_label"] for w in week_results],
        "aggregate": _aggregate(week_results),
        "weeks": week_results,
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_json = args.output_dir / "p5_disagreement_shadow_report.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("report_written", path=str(out_json), weeks=len(week_results))


if __name__ == "__main__":
    main()
