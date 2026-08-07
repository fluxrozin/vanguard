"""F3 / A4-3 EV レーン: eval_lomo 勝率でチケットを再計算し NO_BET を再評価する.

本番 TOML は変更しない。A4-2 の限界(NO_BET 時 tickets=[] で min_race_ev が過大発火)を解消する.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.cal_live_1_wp3_live_resimulation import confidence_gap, normalize_win_probs
from vanguard.analysis.live_portfolio_gates import evaluate_live_race_portfolio_no_bet_gates
from vanguard.analysis.live_ticket_from_probs import (
    build_runners_from_detail_and_probs,
    build_tickets_for_probs,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import PredictionTicket
from vanguard.services.inference_engine import RaceScoreLayers, RealtimeMlEngineResult, predict_race_score_layers
from vanguard.services.prediction_service import _load_portfolio_params
from vanguard.services.race_service import get_race_detail, get_races_by_date

logger = structlog.get_logger()

APPROACH = "f3_a4_ev_lane_shadow"
ENV_CALIBRATION_LAYER = "VANGUARD_STAGE1_CALIBRATION_LAYER"
SHADOW_LAYER = "shadow_dual"

DEFAULT_OUTPUT = Path("artifacts/monitoring/guardrail_streak_diagnosis/f3_a4_ev_lane_shadow_20260730.json")
DEFAULT_RACE_DATES: tuple[str, ...] = ("2026-07-18", "2026-07-19", "2026-07-25", "2026-07-26")

# 感度グリッド(本番閾値は実行時に先頭へ挿入する)
EV_SENSITIVITY_LEVELS: tuple[float, ...] = (0.05, 0.0, -0.05)

# 互換: 旧 import 経路を維持
__all__ = [
    "APPROACH",
    "DEFAULT_OUTPUT",
    "DEFAULT_RACE_DATES",
    "build_runners_from_detail_and_probs",
    "build_tickets_for_probs",
    "run_f3_a4_ev_lane_shadow",
]


def _params_with_min_race_ev(params: PortfolioParams, min_race_ev: float) -> PortfolioParams:
    no_bet = params.no_bet.model_copy(update={"min_race_ev": float(min_race_ev)})
    return params.model_copy(update={"no_bet": no_bet})


def _variant_probs(layers: RaceScoreLayers) -> dict[str, dict[int, float]]:
    wf = normalize_win_probs(layers.calibrated_proba_by_horse)
    eval_probs = (
        normalize_win_probs(layers.alternate_calibrated_proba_by_horse)
        if layers.alternate_calibrated_proba_by_horse
        else {}
    )
    return {"wf_default": wf, "eval_lomo_platt": eval_probs}


def _max_ticket_eri(tickets: list[PredictionTicket]) -> float | None:
    if not tickets:
        return None
    return max(float(t.expected_return_index) for t in tickets)


def _analyze_race_ev_lane(
    *,
    race_id: str,
    race_date: str,
    params: PortfolioParams,
    production_gap_threshold: float,
    production_min_race_ev: float,
    sensitivity_levels: tuple[float, ...],
) -> dict[str, Any]:
    detail = get_race_detail(race_id)
    if detail is None:
        return {"race_id": race_id, "race_date": race_date, "status": "race_not_found"}

    layers = predict_race_score_layers(race_id)
    if isinstance(layers, RealtimeMlEngineResult):
        return {
            "race_id": race_id,
            "race_date": race_date,
            "status": "inference_failed",
            "ml_status": layers.failure_code,
        }

    probs_by_variant = _variant_probs(layers)
    variant_payload: dict[str, Any] = {}
    for variant, probs in probs_by_variant.items():
        gap = confidence_gap(probs) if probs else None
        tickets = (
            build_tickets_for_probs(
                detail=detail,
                win_probs_by_horse=probs,
                params=params,
                reason_suffix=f"ev_lane/{variant}",
            )
            if probs
            else []
        )
        gate_reasons = (
            evaluate_live_race_portfolio_no_bet_gates(
                detail=detail,
                candidate_tickets=tickets,
                win_probs_by_horse=probs,
                feature_missing_rate=None,
                params=params,
            )
            if probs
            else ["missing_probs"]
        )
        sensitivity: dict[str, Any] = {}
        for level in sensitivity_levels:
            sens_params = _params_with_min_race_ev(params, level)
            sens_reasons = (
                evaluate_live_race_portfolio_no_bet_gates(
                    detail=detail,
                    candidate_tickets=tickets,
                    win_probs_by_horse=probs,
                    feature_missing_rate=None,
                    params=sens_params,
                )
                if probs
                else ["missing_probs"]
            )
            sensitivity[f"{level:g}"] = {
                "min_race_ev": level,
                "gate_reasons": sens_reasons,
                "would_bet": sens_reasons == [],
            }

        variant_payload[variant] = {
            "gap": gap,
            "gap_pass": gap is not None and gap >= production_gap_threshold,
            "n_candidate_tickets": len(tickets),
            "max_expected_return_index": _max_ticket_eri(tickets),
            "gate_reasons": gate_reasons,
            "would_bet": gate_reasons == [],
            "sensitivity_min_race_ev": sensitivity,
        }

    return {
        "race_id": race_id,
        "race_date": race_date,
        "status": "ok",
        "production_gap_threshold": production_gap_threshold,
        "production_min_race_ev": production_min_race_ev,
        "variants": variant_payload,
    }


def _stage_from_rows(rows: list[dict[str, Any]], *, variant: str) -> dict[str, Any]:
    ok = [r for r in rows if r.get("status") == "ok"]
    n = len(ok)
    gap_pass = 0
    gap_and_ev = 0
    final_bet = 0
    reason_counts: Counter[str] = Counter()
    max_eri_vals: list[float] = []
    for row in ok:
        variants = row.get("variants")
        if not isinstance(variants, dict):
            continue
        payload = variants.get(variant)
        if not isinstance(payload, dict):
            continue
        if payload.get("gap_pass"):
            gap_pass += 1
        reasons = payload.get("gate_reasons")
        tokens = [str(x) for x in reasons] if isinstance(reasons, list) else ["unknown"]
        if payload.get("gap_pass") and "min_race_ev" not in tokens:
            gap_and_ev += 1
        if payload.get("would_bet"):
            final_bet += 1
        for token in tokens:
            reason_counts[token] += 1
        max_eri = payload.get("max_expected_return_index")
        if isinstance(max_eri, (int, float)):
            max_eri_vals.append(float(max_eri))

    max_eri_vals_sorted = sorted(max_eri_vals)
    p50 = max_eri_vals_sorted[len(max_eri_vals_sorted) // 2] if max_eri_vals_sorted else None
    return {
        "variant": variant,
        "n_races": n,
        "gap_pass_count": gap_pass,
        "gap_pass_rate": gap_pass / max(n, 1),
        "gap_and_ev_ok_count": gap_and_ev,
        "gap_and_ev_ok_rate": gap_and_ev / max(n, 1),
        "final_bet_count": final_bet,
        "final_bet_rate": final_bet / max(n, 1),
        "gate_reason_counts": dict(reason_counts),
        "max_eri_p50": p50,
        "max_eri_gt_prod_threshold_count": sum(
            1 for v in max_eri_vals if v >= float(ok[0].get("production_min_race_ev", 0.0))
        )
        if ok
        else 0,
    }


def _sensitivity_summary(rows: list[dict[str, Any]], *, variant: str) -> dict[str, Any]:
    ok = [r for r in rows if r.get("status") == "ok"]
    n = len(ok)
    by_level: dict[str, dict[str, Any]] = {}
    for row in ok:
        variants = row.get("variants")
        if not isinstance(variants, dict):
            continue
        payload = variants.get(variant)
        if not isinstance(payload, dict):
            continue
        sens = payload.get("sensitivity_min_race_ev")
        if not isinstance(sens, dict):
            continue
        for key, body in sens.items():
            if not isinstance(body, dict):
                continue
            slot = by_level.setdefault(key, {"min_race_ev": body.get("min_race_ev"), "bet_count": 0})
            if body.get("would_bet"):
                slot["bet_count"] = int(slot["bet_count"]) + 1
    for _key, slot in by_level.items():
        slot["bet_rate"] = int(slot["bet_count"]) / max(n, 1)
        slot["n_races"] = n
    return by_level


def _build_recommendation(*, stages: dict[str, Any], eval_sens: dict[str, Any]) -> dict[str, Any]:
    wf = stages.get("wf_default", {})
    ev = stages.get("eval_lomo_platt", {})
    wf_bet = float(wf.get("final_bet_rate") or 0.0) if isinstance(wf, dict) else 0.0
    ev_bet = float(ev.get("final_bet_rate") or 0.0) if isinstance(ev, dict) else 0.0
    sens0 = eval_sens.get("0") if isinstance(eval_sens, dict) else None
    sens0_rate = float(sens0.get("bet_rate") or 0.0) if isinstance(sens0, dict) else 0.0

    if ev_bet > wf_bet + 0.02 and ev_bet >= 0.05:
        action = "consider_reopen_cal_live_2_with_ticket_rebuild"
        rationale = "チケット再計算後、eval_lomo で最終 BET 率が意味のある水準まで上がった。"
    elif sens0_rate >= 0.15 and ev_bet < 0.05:
        action = "defer_eval_lomo_open_ev_threshold_council"
        rationale = (
            "チケット再計算でも本番 min_race_ev では BET が乏しい。"
            "感度上は閾値依存が残るため、閾値緩和ではなく EV 設計の合議が必要。"
        )
    else:
        action = "continue_shadow_ev_lane_deeper"
        rationale = "チケット再計算でも見送りが主。追加調査(券種別 ERI・meta 経路)を継続する。"

    return {
        "production_toml_changed": False,
        "q_f3_2_threshold_only": "reject_maintain",
        "q_f3_3_eval_lomo_prod_alone": "reject_unless_ticket_rebuild_promotes",
        "recommended_action": action,
        "rationale": rationale,
        "wf_final_bet_rate": wf_bet,
        "eval_lomo_final_bet_rate": ev_bet,
        "eval_lomo_bet_rate_at_min_race_ev_0": sens0_rate,
    }


def run_f3_a4_ev_lane_shadow(
    *,
    race_dates: tuple[str, ...] = DEFAULT_RACE_DATES,
    json_path: Path = DEFAULT_OUTPUT,
    max_workers: int = 4,
    sensitivity_levels: tuple[float, ...] | None = None,
) -> dict[str, Any]:
    """EV レーン shadow を実行して JSON を書き出す."""
    from vanguard.services.inference_engine import invalidate_cache

    prior_layer = os.environ.get(ENV_CALIBRATION_LAYER)
    os.environ[ENV_CALIBRATION_LAYER] = SHADOW_LAYER
    invalidate_cache()

    params = _load_portfolio_params()
    production_gap_threshold = float(params.no_bet.min_confidence_gap)
    production_min_race_ev = float(params.no_bet.min_race_ev)
    levels = sensitivity_levels if sensitivity_levels is not None else EV_SENSITIVITY_LEVELS
    # 本番閾値を感度に含める
    level_set = (production_min_race_ev, *levels)

    race_jobs: list[tuple[str, str]] = []
    for race_date in race_dates:
        parsed = dt.date.fromisoformat(race_date)
        for race in get_races_by_date(parsed):
            race_jobs.append((race.race_id, race_date))

    rows: list[dict[str, Any]] = []
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    _analyze_race_ev_lane,
                    race_id=race_id,
                    race_date=race_date,
                    params=params,
                    production_gap_threshold=production_gap_threshold,
                    production_min_race_ev=production_min_race_ev,
                    sensitivity_levels=level_set,
                )
                for race_id, race_date in race_jobs
            ]
            for future in futures:
                rows.append(future.result())
    finally:
        if prior_layer is None:
            os.environ.pop(ENV_CALIBRATION_LAYER, None)
        else:
            os.environ[ENV_CALIBRATION_LAYER] = prior_layer
        invalidate_cache()

    stages = {
        "wf_default": _stage_from_rows(rows, variant="wf_default"),
        "eval_lomo_platt": _stage_from_rows(rows, variant="eval_lomo_platt"),
    }
    sens_eval = _sensitivity_summary(rows, variant="eval_lomo_platt")
    sens_wf = _sensitivity_summary(rows, variant="wf_default")
    recommendation = _build_recommendation(stages=stages, eval_sens=sens_eval)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "race_dates": list(race_dates),
        "n_races_total": len(rows),
        "n_races_ok": sum(1 for r in rows if r.get("status") == "ok"),
        "production_gap_threshold": production_gap_threshold,
        "production_min_race_ev": production_min_race_ev,
        "note": (
            "候補チケットを WF / eval_lomo それぞれの勝率で再計算してからゲート評価する。"
            "本番 TOML は未変更。min_race_ev 感度は in-memory のみ。"
        ),
        "stages_by_variant": stages,
        "sensitivity_min_race_ev": {
            "wf_default": sens_wf,
            "eval_lomo_platt": sens_eval,
        },
        "recommendation": recommendation,
        "race_rows": rows,
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    artifact["output_path"] = str(json_path)
    logger.info(
        "A4-3 EV レーン完了",
        n_ok=artifact["n_races_ok"],
        wf_bet=stages["wf_default"]["final_bet_rate"],
        eval_bet=stages["eval_lomo_platt"]["final_bet_rate"],
        action=recommendation["recommended_action"],
        json_path=str(json_path),
    )
    return artifact
