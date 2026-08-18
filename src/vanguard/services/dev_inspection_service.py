"""Dev UI 向けレース監査・dry-run サービス."""

from __future__ import annotations

import csv
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams, _race_no_bet_reasons
from vanguard.config import settings_api
from vanguard.exceptions import DatabaseError
from vanguard.models.dev_api_contract import DevPredictDryRunResponse
from vanguard.models.dev_inspection import (
    BetRecommendationDecomposition,
    DayDevInvestigationReportResponse,
    DevRaceSummaryItem,
    DevRaceSummaryResponse,
    GateWaterfallItem,
    GateWaterfallSource,
    GateWaterfallStatus,
    InferencePathStep,
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
    RaceDevInspectionResponse,
    SourceDivergenceDebug,
    WeeklyNoBetDrilldownResponse,
    WeeklyNoBetRaceItem,
)
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionTicket,
    is_realtime_ml_inference_failure,
    is_realtime_ml_inference_success,
    is_realtime_ml_ticket_candidates_built,
)
from vanguard.models.race import RaceEntry, RaceSummary
from vanguard.services.feature_quality import (
    compute_race_feature_missing_rate,
    feature_missing_rate_from_frame,
    prepare_race_inference_feature_frame,
)
from vanguard.services.inference_engine import _load_engine, _resolve_models_dir
from vanguard.services.inference_engine import predict_race as ml_predict_race

if TYPE_CHECKING:
    pass

logger = structlog.get_logger()

_MVP_WEEKLY_BASE = Path("artifacts/monitoring/mvp_weekly")

_GATE_LABELS: dict[str, str] = {
    "min_race_ev": "レース最大 EV",
    "min_confidence_gap": "1位2位 pred_proba 差",
    "insufficient_runners": "出走頭数不足",
    "skip_if_odds_drop_gt": "オッズ下落率",
    "skip_if_volatility_gt": "オッズボラティリティ",
    "skip_if_feature_missing_rate_gt": "特徴量欠損率",
    "decision_score_below_threshold": "decision_score 閾値",
    "race_type_skip": "レースタイプ除外",
    "skip_maiden_races": "新馬戦除外",
    "allocation_zero": "配分ゼロ",
    "min_total_expected_profit_jpy": "単体レース期待利益",
    "no_candidate": "候補なし",
    "FALLBACK_CIRCUIT_OPEN": "フォールバック CB",
    "EV_BELOW_THRESHOLD": "EV 閾値未達",
    "STAKING_HALT": "購入停止(ガードレール)",
    "staking_halt": "購入停止(ガードレール)",
}


def _guardrail_gate_detail(params: PortfolioParams) -> str:
    from vanguard.analysis.guardrail_multiplier import build_live_guardrail_snapshot

    snapshot = build_live_guardrail_snapshot(params=params)
    action = snapshot.get("operation_recommendation_action")
    auto_halt = snapshot.get("auto_halt_status")
    parts = [f"staking_mode={params.staking_mode}", f"乗数={params.guardrail_multiplier:.0%}"]
    if action is not None:
        parts.append(f"週次推奨={action}")
    if auto_halt is not None:
        parts.append(f"auto_halt={auto_halt}")
    return " / ".join(parts)


def _prepend_guardrail_gate_items(
    items: list[GateWaterfallItem],
    params: PortfolioParams,
) -> None:
    detail = _guardrail_gate_detail(params)
    if params.staking_mode == "halt":
        items.insert(
            0,
            GateWaterfallItem(
                gate_id="staking_halt",
                label="購入停止(ガードレール)",
                status="fail",
                detail=detail,
                source="live",
            ),
        )
        return
    if params.guardrail_multiplier < 1.0:
        items.insert(
            0,
            GateWaterfallItem(
                gate_id="guardrail_shrink",
                label="購入縮小(ガードレール)",
                status="fail",
                detail=detail,
                source="live",
            ),
        )


def _audit_status_from_missing_rate(
    rate: float | None,
    *,
    threshold: float,
) -> tuple[Literal["ok", "warn", "critical"], str | None]:
    if rate is None:
        return "critical", "特徴量を生成できなかった"
    if rate > threshold:
        return "critical", f"欠損率 {rate:.1%} が閾値 {threshold:.1%} を超過"
    if rate > threshold * 0.7:
        return "warn", f"欠損率 {rate:.1%} が閾値 {threshold:.1%} に接近"
    return "ok", None


def compute_data_quality(
    race_id: str,
    *,
    missing_threshold: float = 0.30,
    include_optional_joins: bool = True,
) -> PredictionDataQualityDebug:
    """1 レースのリアルタイム特徴量品質を監査する."""
    engine = _load_engine()
    feature_columns = list(engine.feature_columns) if engine is not None else []

    feat_df = prepare_race_inference_feature_frame(race_id)
    if feat_df is None:
        status, msg = _audit_status_from_missing_rate(None, threshold=missing_threshold)
        return PredictionDataQualityDebug(
            audit_status=status,
            audit_message=msg or "特徴量フレームを生成できなかった",
        )
    imputed_defaults = [
        col
        for col in (
            "horse_win_rate",
            "horse_show_rate",
            "jockey_career_win_rate",
            "trainer_career_win_rate",
        )
        if col in feat_df.columns
    ]

    if not feature_columns:
        missing_cols: list[str] = []
        rate = feature_missing_rate_from_frame(feat_df, [])
    else:
        missing_cols = [c for c in feature_columns if c not in feat_df.columns]
        rate = feature_missing_rate_from_frame(feat_df, feature_columns)

    status, msg = _audit_status_from_missing_rate(rate, threshold=missing_threshold)

    n_entries = len(feat_df)
    join_stats = _optional_join_rates(race_id, n_entries) if include_optional_joins else {}

    return PredictionDataQualityDebug(
        feature_missing_rate=rate,
        feature_columns_total=len(feature_columns),
        feature_columns_present=len(feature_columns) - len(missing_cols) if feature_columns else len(feat_df.columns),
        feature_columns_missing=missing_cols[:50],
        feature_columns_imputed_defaults=imputed_defaults,
        optional_join_entry_stats_rate=join_stats.get("entry_stats"),
        optional_join_previous_races_rate=join_stats.get("previous_races"),
        optional_join_discourse_rate=join_stats.get("discourse"),
        audit_status=status,
        audit_message=msg,
    )


def _optional_join_rates(race_id: str, n_entries: int) -> dict[str, float | None]:
    if n_entries <= 0:
        return {"entry_stats": None, "previous_races": None, "discourse": None}
    from vanguard.repositories.race_repository import (
        fetch_discourse_eval_single,
        fetch_entry_stats_single,
        fetch_race_feature_data,
    )

    entries = fetch_race_feature_data(race_id)
    horse_cds = {str(row.get("horse_cd")) for row in entries if row.get("horse_cd")}
    race_date = entries[0].get("race_date") if entries else None

    stats_rows = fetch_entry_stats_single(race_id)
    stats_rate = len(stats_rows) / n_entries if stats_rows else 0.0

    prev_rate: float | None = None
    if horse_cds and isinstance(race_date, date):
        from vanguard.repositories.race_repository import fetch_previous_races_single

        prev_rows = fetch_previous_races_single(list(horse_cds), race_date)
        horses_with_prev = {str(r.get("horse_cd")) for r in prev_rows if r.get("horse_cd")}
        prev_rate = len(horses_with_prev) / max(len(horse_cds), 1)

    discourse_rows = fetch_discourse_eval_single(race_id)
    discourse_rate = len(discourse_rows) / n_entries if discourse_rows else 0.0

    return {
        "entry_stats": stats_rate,
        "previous_races": prev_rate,
        "discourse": discourse_rate,
    }


def compute_model_health(race_id: str) -> PredictionModelHealthDebug:
    """推論成果物とパイプライン CSV の可用性."""
    models_dir = _resolve_models_dir()
    stage1_path = models_dir / "stage1_model.joblib"
    meta_path = models_dir / "meta_model.joblib"
    meta_cols_path = models_dir / "meta_feature_columns.json"

    from vanguard.services.prediction_service import (
        _load_pipeline_predictions,
        _pipeline_predictions_cache_path,
        _resolve_ui_prediction_mode,
    )

    dataset = _load_pipeline_predictions()
    pipeline_path = str(_pipeline_predictions_cache_path) if _pipeline_predictions_cache_path else None
    pipeline_race = False
    if dataset is not None and not dataset.empty:
        pipeline_race = not dataset[dataset["race_id"] == str(race_id)].empty

    engine = _load_engine()
    ranking_enabled = engine is not None and engine.ranking_ranker is not None and engine.ranking_aux_weight > 0.01

    return PredictionModelHealthDebug(
        models_dir=str(models_dir),
        ui_prediction_mode=_resolve_ui_prediction_mode(),
        stage1_model_available=stage1_path.is_file(),
        meta_model_live_available=meta_path.is_file() and meta_cols_path.is_file(),
        pipeline_predictions_available=dataset is not None and not dataset.empty,
        pipeline_predictions_path=pipeline_path,
        pipeline_race_row_available=pipeline_race,
        ranking_aux_enabled=ranking_enabled,
    )


def _gate_items_from_tokens(tokens: list[str], *, source: GateWaterfallSource) -> list[GateWaterfallItem]:
    items: list[GateWaterfallItem] = []
    for token in tokens:
        items.append(
            GateWaterfallItem(
                gate_id=token,
                label=_GATE_LABELS.get(token, token),
                status="fail",
                detail=None,
                source=source,
            )
        )
    return items


def candidate_tickets_for_gate_preview(latest: LatestPredictionResponse | None) -> list[PredictionTicket]:
    """ゲートプレビュー用の候補チケット (採用券 → 参考券の順)."""
    if latest is None:
        return []
    if latest.tickets:
        return list(latest.tickets)
    return list(latest.reference_tickets or [])


def build_gate_waterfall(
    latest: LatestPredictionResponse | None,
    params: PortfolioParams,
    *,
    feature_missing_rate: float | None = None,
) -> list[GateWaterfallItem]:
    """ライブ予測結果からゲートウォーターフォールを組み立てる."""
    items: list[GateWaterfallItem] = []
    _prepend_guardrail_gate_items(items, params)

    if latest is None:
        return items

    if latest.decision == "BET":
        items.append(
            GateWaterfallItem(
                gate_id="decision_bet",
                label="最終判定 BET",
                status="pass",
                detail=f"採用 {len(latest.tickets)} 枚",
                source="live",
            )
        )
    else:
        code = latest.no_bet_reason_code or "unknown"
        label = latest.no_bet_reason_label
        if params.staking_mode == "halt" and code == "EV_BELOW_THRESHOLD":
            code = "STAKING_HALT"
            label = "週次の安全装置により購入停止中のため"
        items.append(
            GateWaterfallItem(
                gate_id=str(code),
                label=_GATE_LABELS.get(str(code), str(code)),
                status="fail",
                detail=label,
                source="live",
            )
        )

    if latest.realtime_ml_diagnostics.attempted:
        diag = latest.realtime_ml_diagnostics
        if is_realtime_ml_inference_success(diag):
            items.append(
                GateWaterfallItem(
                    gate_id="realtime_ml",
                    label="リアルタイム ML 推論",
                    status="pass",
                    detail="勝率推論は成功",
                    source="live",
                )
            )
            if not is_realtime_ml_ticket_candidates_built(diag):
                items.append(
                    GateWaterfallItem(
                        gate_id="realtime_ml_ticket_build",
                        label="買い候補構成",
                        status="fail",
                        detail=diag.failure_message or "期待値・購入額の制約により候補0件",
                        source="live",
                    )
                )
        elif is_realtime_ml_inference_failure(diag):
            items.append(
                GateWaterfallItem(
                    gate_id="realtime_ml",
                    label="リアルタイム ML 推論",
                    status="fail",
                    detail=diag.failure_message,
                    source="live",
                )
            )
    else:
        items.append(
            GateWaterfallItem(
                gate_id="realtime_ml",
                label="リアルタイム ML",
                status="skip",
                detail="未試行 (pipeline_first 等)",
                source="live",
            )
        )

    if latest.fallback_used:
        items.append(
            GateWaterfallItem(
                gate_id="fallback_used",
                label="フォールバック採用",
                status="fail",
                detail=latest.strategy_summary.strategy_name,
                source="live",
            )
        )

    win_probs: dict[int, float] | None = None
    if latest.entry_metrics_by_horse:
        extracted = {
            horse_number: float(metrics.win_probability)
            for horse_number, metrics in latest.entry_metrics_by_horse.items()
            if metrics.win_probability is not None
        }
        win_probs = extracted or None

    if win_probs and len(win_probs) >= 2:
        sorted_probs = sorted(win_probs.values(), reverse=True)
        gap = sorted_probs[0] - sorted_probs[1]
        gap_threshold = params.no_bet.min_confidence_gap
        gap_status: GateWaterfallStatus = "fail" if gap < gap_threshold else "pass"
        items.append(
            GateWaterfallItem(
                gate_id="min_confidence_gap",
                label="1位2位 pred_proba 差",
                status=gap_status,
                detail=f"gap {gap:.3f} / 閾値 {gap_threshold:.3f}",
                source="live",
            )
        )
    else:
        items.append(
            GateWaterfallItem(
                gate_id="min_confidence_gap",
                label="1位2位 pred_proba 差",
                status="not_evaluated",
                detail="勝率が 2 頭未満",
                source="live",
            )
        )

    feature_rate = feature_missing_rate
    if feature_rate is None and latest.dev_debug is not None and latest.dev_debug.data_quality is not None:
        feature_rate = latest.dev_debug.data_quality.feature_missing_rate
    if (
        feature_rate is None
        and latest.realtime_ml_diagnostics.attempted
        and is_realtime_ml_inference_success(latest.realtime_ml_diagnostics)
    ):
        feature_rate = compute_race_feature_missing_rate(latest.race_id)
    missing_threshold = params.no_bet.skip_if_feature_missing_rate_gt
    if feature_rate is not None:
        missing_status: GateWaterfallStatus = "fail" if feature_rate > missing_threshold else "pass"
        items.append(
            GateWaterfallItem(
                gate_id="skip_if_feature_missing_rate_gt",
                label="特徴量欠損率",
                status=missing_status,
                detail=f"{feature_rate:.1%} / 閾値 {missing_threshold:.1%}",
                source="live",
            )
        )
    elif latest.realtime_ml_diagnostics.attempted:
        items.append(
            GateWaterfallItem(
                gate_id="skip_if_feature_missing_rate_gt",
                label="特徴量欠損率",
                status="not_evaluated",
                detail="欠損率を算出できない",
                source="live",
            )
        )
    else:
        items.append(
            GateWaterfallItem(
                gate_id="skip_if_feature_missing_rate_gt",
                label="特徴量欠損率",
                status="skip",
                detail=f"未試行 (閾値 {missing_threshold:.1%})",
                source="live",
            )
        )

    _append_maiden_skip_gate_item(
        items,
        race_id=latest.race_id,
        params=params,
    )

    return items


def _append_maiden_skip_gate_item(
    items: list[GateWaterfallItem],
    *,
    race_id: str,
    params: PortfolioParams,
) -> None:
    """新馬戦明示除外ゲートの監査行を追加する."""
    if not params.skip_maiden_races_enabled:
        items.append(
            GateWaterfallItem(
                gate_id="skip_maiden_races",
                label="新馬戦除外",
                status="skip",
                detail="無効 (skip_maiden_races_enabled=false)",
                source="live",
            )
        )
        return
    from vanguard.analysis.maiden_race import resolve_is_maiden_race
    from vanguard.services.race_service import get_race_detail

    try:
        detail = get_race_detail(race_id)
    except DatabaseError:
        items.append(
            GateWaterfallItem(
                gate_id="skip_maiden_races",
                label="新馬戦除外",
                status="not_evaluated",
                detail="レース詳細を取得できない",
                source="live",
            )
        )
        return
    if detail is None:
        items.append(
            GateWaterfallItem(
                gate_id="skip_maiden_races",
                label="新馬戦除外",
                status="not_evaluated",
                detail="レース詳細が存在しない",
                source="live",
            )
        )
        return
    is_maiden = resolve_is_maiden_race(
        race_id=race_id,
        eligibility_codes=detail.eligibility_codes or None,
        condition_line=detail.condition_line,
        race_name=detail.race_name,
    )
    if is_maiden:
        items.append(
            GateWaterfallItem(
                gate_id="skip_maiden_races",
                label="新馬戦除外",
                status="fail",
                detail="新馬戦 (対象外)",
                source="live",
            )
        )
    else:
        items.append(
            GateWaterfallItem(
                gate_id="skip_maiden_races",
                label="新馬戦除外",
                status="pass",
                detail="新馬戦以外",
                source="live",
            )
        )


def preview_batch_sim_gates(
    race_id: str,
    *,
    params: PortfolioParams,
    win_probs: dict[int, float] | None,
    feature_missing_rate: float | None,
    candidate_tickets: list[PredictionTicket] | None = None,
) -> list[GateWaterfallItem]:
    """portfolio_simulator._race_no_bet_reasons 相当の batch ゲートを評価する."""
    if params.staking_mode == "halt":
        return [
            GateWaterfallItem(
                gate_id="staking_halt",
                label="購入停止(ガードレール)",
                status="fail",
                detail=_guardrail_gate_detail(params),
                source="batch_sim",
            )
        ]

    from vanguard.services.race_service import get_race_detail

    try:
        detail = get_race_detail(race_id)
    except DatabaseError as exc:
        logger.warning(
            "batch sim ゲートプレビューをスキップ",
            race_id=race_id,
            error=exc.message,
        )
        return [
            GateWaterfallItem(
                gate_id="batch_sim_unavailable",
                label="バッチ sim プレビュー",
                status="not_evaluated",
                detail="レース詳細を取得できない",
                source="batch_sim",
            )
        ]

    if detail is None or not win_probs:
        return [
            GateWaterfallItem(
                gate_id="batch_sim_unavailable",
                label="バッチ sim プレビュー",
                status="not_evaluated",
                detail="勝率またはレース詳細が無い",
                source="batch_sim",
            )
        ]

    rows: list[dict[str, object]] = []
    for entry in detail.entries:
        hn = int(entry.horse_number)
        rows.append(
            {
                "race_id": race_id,
                "horse_number": hn,
                "pred_proba": float(win_probs.get(hn, 0.0)),
                "odds": float(entry.odds) if entry.odds is not None and entry.odds > 0 else 9999.0,
                "post_final_position": 0,
                "target_win": 0,
                "target_show": 0,
                "popularity": float(entry.popularity) if entry.popularity is not None else 9.0,
                "race_date": detail.race_date,
                "feature_missing_rate": feature_missing_rate if feature_missing_rate is not None else 0.0,
            }
        )
    if not rows:
        return []

    race_df = pd.DataFrame(rows)
    preview_tickets = candidate_tickets or []
    candidate_rows = [
        {"ev_adj": float(ticket.expected_return_index), "bet_type": ticket.bet_type} for ticket in preview_tickets
    ]
    race_candidates = pd.DataFrame(candidate_rows) if candidate_rows else pd.DataFrame()
    reasons = _race_no_bet_reasons(race_df, race_candidates, params)

    all_gates = [
        "min_race_ev",
        "min_confidence_gap",
        "insufficient_runners",
        "skip_if_odds_drop_gt",
        "skip_if_volatility_gt",
        "skip_if_feature_missing_rate_gt",
    ]
    items: list[GateWaterfallItem] = []
    for gate_id in all_gates:
        label = _GATE_LABELS.get(gate_id, gate_id)
        if gate_id in ("skip_if_odds_drop_gt", "skip_if_volatility_gt"):
            items.append(
                GateWaterfallItem(
                    gate_id=gate_id,
                    label=label,
                    status="not_evaluated",
                    detail="odds_drop_rate / odds_volatility 列なし",
                    source="batch_sim",
                )
            )
            continue
        if gate_id == "skip_if_feature_missing_rate_gt":
            if feature_missing_rate is None:
                status = "not_evaluated"
                detail = "feature_missing_rate 未算出"
            elif feature_missing_rate > params.no_bet.skip_if_feature_missing_rate_gt:
                status = "fail"
                detail = f"{feature_missing_rate:.1%} > {params.no_bet.skip_if_feature_missing_rate_gt:.1%}"
            else:
                status = "pass"
                detail = f"{feature_missing_rate:.1%} ≤ {params.no_bet.skip_if_feature_missing_rate_gt:.1%}"
            items.append(
                GateWaterfallItem(
                    gate_id=gate_id,
                    label=label,
                    status=status,  # type: ignore[arg-type]
                    detail=detail,
                    source="batch_sim",
                )
            )
            continue
        if gate_id in reasons:
            items.append(
                GateWaterfallItem(
                    gate_id=gate_id,
                    label=label,
                    status="fail",
                    source="batch_sim",
                )
            )
        else:
            items.append(
                GateWaterfallItem(
                    gate_id=gate_id,
                    label=label,
                    status="pass",
                    source="batch_sim",
                )
            )
    return items


def build_inference_path(
    latest: LatestPredictionResponse | None,
    *,
    params: PortfolioParams | None = None,
) -> list[InferencePathStep]:
    """推論経路ステップを組み立てる."""
    if latest is None:
        return []

    steps: list[InferencePathStep] = []
    mode = os.getenv("VANGUARD_UI_PREDICTION_MODE", "realtime_first")
    steps.append(
        InferencePathStep(
            step_id="mode",
            label=f"予測モード ({mode})",
            status="ok",
        )
    )

    diag = latest.realtime_ml_diagnostics
    staking_halted = params is not None and params.staking_mode == "halt"
    from vanguard.models.prediction import (
        get_no_bet_reason_label,
        is_realtime_ml_inference_failure,
        is_realtime_ml_inference_success,
        is_realtime_ml_ticket_candidates_built,
    )

    if diag.attempted:
        if is_realtime_ml_inference_success(diag):
            detail = None
            if staking_halted and not is_realtime_ml_ticket_candidates_built(diag):
                detail = "ML 推論は成功。週次ガードレールにより候補チケットは構成しない"
            steps.append(
                InferencePathStep(
                    step_id="realtime",
                    label="リアルタイム ML 推論",
                    status="ok",
                    detail=detail,
                )
            )
            if not is_realtime_ml_ticket_candidates_built(diag):
                steps.append(
                    InferencePathStep(
                        step_id="realtime_tickets",
                        label="買い候補構成",
                        status="failed",
                        detail=diag.failure_message or "期待値・購入額の制約により候補0件",
                    )
                )
        elif is_realtime_ml_inference_failure(diag):
            steps.append(
                InferencePathStep(
                    step_id="realtime",
                    label="リアルタイム ML 推論",
                    status="failed",
                    detail=diag.failure_message,
                )
            )
    else:
        steps.append(InferencePathStep(step_id="realtime", label="リアルタイム ML 推論", status="skipped"))

    if params is not None and params.staking_mode == "halt":
        steps.append(
            InferencePathStep(
                step_id="staking_halt",
                label="購入停止(ガードレール)",
                status="failed",
                detail=_guardrail_gate_detail(params),
            )
        )
    elif params is not None and params.guardrail_multiplier < 1.0:
        steps.append(
            InferencePathStep(
                step_id="guardrail_shrink",
                label="購入縮小(ガードレール)",
                status="failed",
                detail=_guardrail_gate_detail(params),
            )
        )

    strategy = latest.strategy_summary.strategy_name
    halt_ml_ok = staking_halted and is_realtime_ml_inference_success(diag)
    if latest.fallback_used:
        steps.append(
            InferencePathStep(
                step_id="adopted",
                label=f"採用ソース: {strategy}",
                status="fallback",
                detail="フォールバック経路",
            )
        )
    elif "pipeline" in strategy or "realtime" in strategy:
        steps.append(InferencePathStep(step_id="adopted", label=f"採用ソース: {strategy}", status="ok"))
    elif "fallback" in strategy or "limited" in strategy:
        if halt_ml_ok:
            steps.append(
                InferencePathStep(
                    step_id="adopted",
                    label="採用ソース: リアルタイム予測 (購入停止のため候補0)",
                    status="ok",
                    detail="週次ガードレールにより購入額0円。strategy_name は古いスナップショットの名残",
                )
            )
        else:
            steps.append(InferencePathStep(step_id="adopted", label=f"採用ソース: {strategy}", status="fallback"))
    else:
        steps.append(InferencePathStep(step_id="adopted", label=f"採用ソース: {strategy}", status="ok"))

    decision_detail = latest.no_bet_reason_label
    if staking_halted and latest.no_bet_reason_code == "EV_BELOW_THRESHOLD":
        decision_detail = get_no_bet_reason_label("STAKING_HALT")

    steps.append(
        InferencePathStep(
            step_id="decision",
            label=f"判定: {latest.decision}",
            status="ok" if latest.decision == "BET" else "failed",
            detail=decision_detail,
        )
    )
    return steps


def compute_bet_rating_decomposition(latest: LatestPredictionResponse) -> BetRecommendationDecomposition | None:
    """bet_recommendation_score の内訳を算出する."""
    tickets: list[PredictionTicket] = list(latest.tickets)
    if not tickets:
        tickets = list(latest.reference_tickets or [])
    if not tickets:
        return None

    import random

    from vanguard.services.prediction_service import (
        _bet_rating_mc_seed,
        _composite_0_1_from_portfolio_metrics,
        _compute_bet_recommendation_rating,
        _normalize_race_win_probabilities,
        _p_any_at_least_one_win_distinct_exclusive,
        _portfolio_is_win_only_distinct_horses,
        _portfolio_metrics_plackett_mc,
        _portfolio_p_at_least_one_hit_indep_approx,
        _portfolio_profit_mean_std_indep_approx,
        _race_win_probs_cover_tickets,
    )

    total_stake = sum(float(t.recommended_bet_unit) for t in tickets)

    win_probs: dict[int, float] = {}
    if latest.entry_metrics_by_horse:
        for hn, metrics in latest.entry_metrics_by_horse.items():
            if metrics.win_probability is not None:
                win_probs[int(hn)] = float(metrics.win_probability)

    norm_probs = _normalize_race_win_probabilities(win_probs) if win_probs else {}
    use_pl = bool(norm_probs) and _race_win_probs_cover_tickets(norm_probs, tickets)

    p_any_override: float | None = None
    if use_pl:
        if _portfolio_is_win_only_distinct_horses(tickets):
            p_any_override = _p_any_at_least_one_win_distinct_exclusive(tickets, norm_probs)
        rng = random.Random(_bet_rating_mc_seed(race_id=latest.race_id, tickets=tickets))
        ev_total, std_total, p_any = _portfolio_metrics_plackett_mc(
            tickets,
            norm_probs,
            p_any_override=p_any_override,
            rng=rng,
            horse_to_bracket=None,
        )
    else:
        ev_total, std_total, _ = _portfolio_profit_mean_std_indep_approx(tickets)
        p_any = _portfolio_p_at_least_one_hit_indep_approx(tickets)

    composite = _composite_0_1_from_portfolio_metrics(
        ev_total_jpy=ev_total,
        std_total_jpy=std_total,
        p_any_hit=p_any,
        total_stake_jpy=total_stake,
    )
    raw = 1.0 + 4.0 * composite
    if latest.fallback_used:
        raw = max(1.0, raw - 1.0)

    rating = _compute_bet_recommendation_rating(
        race_id=latest.race_id,
        tickets=tickets,
        fallback_used=latest.fallback_used,
        race_win_probs=win_probs or None,
    )

    return BetRecommendationDecomposition(
        ev_total_jpy=round(ev_total, 2),
        std_total_jpy=round(std_total, 2),
        p_any_hit=round(p_any, 6),
        total_stake_jpy=total_stake,
        composite_0_1=round(composite, 6),
        raw_scale_1_5=round(raw, 4),
        fallback_penalty_applied=latest.fallback_used,
        plackett_luce_used=use_pl,
        score=rating.score,
        stars=rating.stars,
    )


def compute_source_divergence(race_id: str, *, params: PortfolioParams) -> SourceDivergenceDebug | None:
    """リアルタイム ML とパイプライン CSV の勝率乖離."""
    from vanguard.services.prediction_service import (
        _apply_runtime_snapshot_odds,
        _load_pipeline_predictions,
        _resolve_runtime_adjustments,
        _runtime_minute_correction_profile,
    )
    from vanguard.services.race_service import get_race_detail

    detail = get_race_detail(race_id)
    if detail is None:
        return None

    detail, _, applied_minutes, _observations = _apply_runtime_snapshot_odds(detail)
    profile = _runtime_minute_correction_profile()
    odds_factor, slippage, bucket = _resolve_runtime_adjustments(
        applied_minutes_before=applied_minutes,
        base_slippage_rate=params.odds_slippage_rate,
        profile=profile,
    )
    _ = odds_factor, slippage, bucket

    rt_outcome = ml_predict_race(race_id)
    realtime_success = rt_outcome.predictions is not None and bool(rt_outcome.predictions)

    pipeline_probs: dict[int, float] = {}
    dataset = _load_pipeline_predictions()
    if dataset is not None:
        from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
        from vanguard.services.prediction_service import pipeline_win_probabilities_from_dataset

        prefer_deploy = DEPLOY_PROBA_COLUMN in dataset.columns
        pipeline_probs = pipeline_win_probabilities_from_dataset(
            dataset,
            race_id,
            prefer_deploy=prefer_deploy,
        )

    realtime_probs: dict[int, float] = {}
    if realtime_success and rt_outcome.predictions is not None:
        total = sum(p for _, p in rt_outcome.predictions)
        if total > 0:
            realtime_probs = {hn: p / total for hn, p in rt_outcome.predictions}

    if not pipeline_probs and not realtime_probs:
        return SourceDivergenceDebug(
            pipeline_available=False,
            realtime_attempted=True,
            realtime_success=realtime_success,
        )

    keys = set(pipeline_probs) | set(realtime_probs)
    l1 = float(sum(abs(pipeline_probs.get(k, 0.0) - realtime_probs.get(k, 0.0)) for k in keys)) if keys else None

    def _top(probs: dict[int, float]) -> int | None:
        if not probs:
            return None
        return max(probs.items(), key=lambda x: (x[1], -x[0]))[0]

    p_top = _top(pipeline_probs)
    r_top = _top(realtime_probs)

    return SourceDivergenceDebug(
        pipeline_available=bool(pipeline_probs),
        realtime_attempted=True,
        realtime_success=realtime_success,
        l1_win_prob=l1,
        top_horse_match=(p_top == r_top) if p_top is not None and r_top is not None else None,
        pipeline_top_horse=p_top,
        realtime_top_horse=r_top,
        pipeline_win_probs={k: round(v, 6) for k, v in sorted(pipeline_probs.items())},
        realtime_win_probs={k: round(v, 6) for k, v in sorted(realtime_probs.items())},
    )


def _dev_inspection_env() -> dict[str, object]:
    return {
        "VANGUARD_UI_PREDICTION_MODE": os.getenv("VANGUARD_UI_PREDICTION_MODE"),
        "VANGUARD_DEV_UI_ENABLED": settings_api.dev_ui_enabled,
        "VANGUARD_MODELS_DIR": os.getenv("VANGUARD_MODELS_DIR"),
    }


def _inspection_from_dev_debug(
    *,
    race_id: str,
    dev_debug: object,
    shared_model_health: PredictionModelHealthDebug | None,
) -> RaceDevInspectionResponse | None:
    """保存済み dev_debug から監査レスポンスを復元する (特徴量再計算なし)."""
    from vanguard.models.dev_debug import PredictionDevDebug

    if not isinstance(dev_debug, PredictionDevDebug) or dev_debug.data_quality is None:
        return None
    model_health = shared_model_health or dev_debug.model_health
    if model_health is None:
        model_health = compute_model_health(race_id)
    return RaceDevInspectionResponse(
        race_id=race_id,
        data_quality=dev_debug.data_quality,
        model_health=model_health,
        gate_waterfall=list(dev_debug.gate_waterfall),
        batch_sim_gates=list(dev_debug.batch_sim_gates),
        inference_path=list(dev_debug.inference_path),
        bet_rating_decomposition=dev_debug.bet_rating_decomposition,
        source_divergence=None,
    )


def _assemble_race_inspection(
    *,
    race_id: str,
    latest: LatestPredictionResponse | None,
    params: PortfolioParams,
    include_source_divergence: bool,
    shared_model_health: PredictionModelHealthDebug | None = None,
    day_report_mode: bool = False,
) -> tuple[RaceDevInspectionResponse, LatestPredictionResponse | None]:
    """レース監査のコア (Markdown / JSON バンドルは付与しない)."""
    if latest is not None and latest.dev_debug is not None:
        cached = _inspection_from_dev_debug(
            race_id=race_id,
            dev_debug=latest.dev_debug,
            shared_model_health=shared_model_health,
        )
        if cached is not None:
            return cached, latest

    data_quality = compute_data_quality(
        race_id,
        missing_threshold=params.no_bet.skip_if_feature_missing_rate_gt,
        include_optional_joins=not day_report_mode,
    )
    model_health = shared_model_health or compute_model_health(race_id)

    win_probs: dict[int, float] | None = None
    if latest and latest.entry_metrics_by_horse:
        win_probs = {
            int(hn): float(m.win_probability)
            for hn, m in latest.entry_metrics_by_horse.items()
            if m.win_probability is not None
        }

    gate_waterfall = build_gate_waterfall(
        latest,
        params,
        feature_missing_rate=data_quality.feature_missing_rate,
    )
    batch_sim_gates = preview_batch_sim_gates(
        race_id,
        params=params,
        win_probs=win_probs,
        feature_missing_rate=data_quality.feature_missing_rate,
        candidate_tickets=candidate_tickets_for_gate_preview(latest),
    )
    inference_path = build_inference_path(latest, params=params)
    bet_decomp = compute_bet_rating_decomposition(latest) if latest else None
    source_div = compute_source_divergence(race_id, params=params) if include_source_divergence else None

    latest_enriched = latest
    if latest is not None and latest.dev_debug is None and not day_report_mode:
        from vanguard.services.dev_debug_service import (
            PrecomputedPredictionDevDebugParts,
            attach_prediction_dev_debug,
        )

        latest_enriched = attach_prediction_dev_debug(
            latest,
            precomputed=PrecomputedPredictionDevDebugParts(
                data_quality=data_quality,
                model_health=model_health,
                gate_waterfall=gate_waterfall,
                batch_sim_gates=batch_sim_gates,
                inference_path=inference_path,
                bet_rating_decomposition=bet_decomp,
            ),
        )

    inspection = RaceDevInspectionResponse(
        race_id=race_id,
        data_quality=data_quality,
        model_health=model_health,
        gate_waterfall=gate_waterfall,
        batch_sim_gates=batch_sim_gates,
        inference_path=inference_path,
        bet_rating_decomposition=bet_decomp,
        source_divergence=source_div,
    )
    return inspection, latest_enriched


def build_race_inspection(
    *,
    race_id: str,
    latest: LatestPredictionResponse | None = None,
    include_source_divergence: bool = True,
) -> RaceDevInspectionResponse:
    """レース単位の Dev 監査レスポンスを組み立てる."""
    from vanguard.services.dev_investigation_report import attach_investigation_artifacts
    from vanguard.services.prediction_service import _load_portfolio_params

    params = _load_portfolio_params()
    inspection, latest_enriched = _assemble_race_inspection(
        race_id=race_id,
        latest=latest,
        params=params,
        include_source_divergence=include_source_divergence,
    )
    return attach_investigation_artifacts(
        inspection=inspection,
        latest=latest_enriched,
        params=params,
        env=_dev_inspection_env(),
    )


def _resolve_day_report_entries(
    *,
    race_id: str,
    latest: LatestPredictionResponse | None,
) -> list[RaceEntry]:
    """日次レポート用の出馬表 (予測スナップショット優先、なければ DB)."""
    if latest is not None and latest.entry_snapshot:
        return list(latest.entry_snapshot)
    from vanguard.services.race_service import get_race_detail

    detail = get_race_detail(race_id)
    if detail is None:
        return []
    return list(detail.entries)


def _build_day_investigation_row(
    *,
    user_id: str,
    race: RaceSummary,
    params: PortfolioParams,
    shared_model_health: PredictionModelHealthDebug,
):
    """日次レポート用に1レース分の行を組み立てる."""
    from vanguard.models.prediction import PredictionEvaluationResponse
    from vanguard.services.evaluation_snapshot_store import read_evaluation_snapshot
    from vanguard.services.prediction_evaluation_service import ensure_pro_prediction_evaluations
    from vanguard.services.prediction_service import get_latest_prediction

    latest = get_latest_prediction(user_id=user_id, race_id=race.race_id)
    inspection, latest_enriched = _assemble_race_inspection(
        race_id=race.race_id,
        latest=latest,
        params=params,
        include_source_divergence=False,
        shared_model_health=shared_model_health,
        day_report_mode=True,
    )

    evaluation: PredictionEvaluationResponse | None = None
    if latest_enriched is not None and latest_enriched.decision == "BET":
        ensure_pro_prediction_evaluations(user_id=user_id, race_id=race.race_id)
        evaluation = read_evaluation_snapshot(
            user_id=user_id,
            race_id=race.race_id,
            prediction_version=latest_enriched.prediction_version,
        )

    entries = _resolve_day_report_entries(race_id=race.race_id, latest=latest_enriched)
    return (race.race_id, race, entries, latest_enriched, inspection, evaluation)


def build_day_investigation_report(*, user_id: str, race_date: str) -> DayDevInvestigationReportResponse:
    """指定日の全レースをコンパクト Markdown にまとめる."""
    import datetime as dt

    from vanguard.services.dev_investigation_report import render_day_investigation_markdown
    from vanguard.services.prediction_service import _load_portfolio_params
    from vanguard.services.race_service import get_races_by_date

    parsed = dt.date.fromisoformat(race_date)
    races = get_races_by_date(parsed)
    params = _load_portfolio_params()
    env = _dev_inspection_env()

    if not races:
        markdown = render_day_investigation_markdown(
            race_date=race_date,
            rows=[],
            params=params,
            env=env,
            model_health=None,
        )
        return DayDevInvestigationReportResponse(
            race_date=race_date,
            race_count=0,
            investigation_markdown=markdown,
        )

    shared_model_health = compute_model_health(races[0].race_id)
    max_workers = min(4, len(races))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        rows = list(
            executor.map(
                lambda race: _build_day_investigation_row(
                    user_id=user_id,
                    race=race,
                    params=params,
                    shared_model_health=shared_model_health,
                ),
                races,
            )
        )

    markdown = render_day_investigation_markdown(
        race_date=race_date,
        rows=rows,
        params=params,
        env=env,
        model_health=shared_model_health,
    )
    return DayDevInvestigationReportResponse(
        race_date=race_date,
        race_count=len(rows),
        investigation_markdown=markdown,
    )


def run_dev_dry_run_prediction(
    *,
    race_id: str,
    ui_prediction_mode: str | None = None,
    pro_race_tactic: str | None = None,
    allow_fallback: bool = True,
) -> DevPredictDryRunResponse:
    """スナップショット保存なしの dry-run 予測."""
    from vanguard.models.prediction import ProRaceTactic, StrategyMode
    from vanguard.services.dev_debug_service import attach_prediction_dev_debug
    from vanguard.services.prediction_service import (
        _build_data_version,
        _build_prediction_payload,
        _now_iso,
        _payload_to_latest_response,
    )
    from vanguard.services.preset_trial_runtime import assert_trial_preset_allowed
    from vanguard.services.race_service import get_race_detail
    from vanguard.services.tactic_profile import assert_pro_race_tactic_not_sealed

    detail = get_race_detail(race_id)
    if detail is None:
        msg = f"レースが見つからない: {race_id}"
        raise ValueError(msg)

    started_at = _now_iso()
    data_version = _build_data_version(race_id=race_id, snapshot_at=started_at)
    tactic: ProRaceTactic | None = None
    if pro_race_tactic and pro_race_tactic not in ("standard", ""):
        sealed_check_tactic = cast(ProRaceTactic, pro_race_tactic)
        assert_pro_race_tactic_not_sealed(sealed_check_tactic)
        assert_trial_preset_allowed(sealed_check_tactic)
        tactic = sealed_check_tactic

    strategy_mode: StrategyMode = "single_race_opt" if tactic is not None else "long_horizon"
    payload = _build_prediction_payload(
        detail=detail,
        data_version=data_version,
        snapshot_at=started_at,
        allow_fallback=allow_fallback,
        strategy_mode=strategy_mode,
        pro_race_tactic=tactic,
        ui_prediction_mode_override=ui_prediction_mode,
    )
    latest = attach_prediction_dev_debug(_payload_to_latest_response(payload))
    inspection = build_race_inspection(
        race_id=race_id,
        latest=latest,
        include_source_divergence=True,
    )
    return DevPredictDryRunResponse(prediction=latest, inspection=inspection)


def build_dev_race_summaries(*, user_id: str, race_date: str) -> DevRaceSummaryResponse:
    """指定日の Dev レース一覧フィルタ用サマリー."""
    import datetime as dt

    from vanguard.services.prediction_service import get_latest_prediction
    from vanguard.services.race_service import get_races_by_date

    parsed = dt.date.fromisoformat(race_date)
    races = get_races_by_date(parsed)
    items: list[DevRaceSummaryItem] = []

    for race in races:
        latest = get_latest_prediction(user_id=user_id, race_id=race.race_id)
        if latest is None:
            items.append(DevRaceSummaryItem(race_id=race.race_id, has_prediction=False))
            continue
        items.append(
            DevRaceSummaryItem(
                race_id=race.race_id,
                has_prediction=True,
                decision=latest.decision,
                fallback_used=latest.fallback_used,
                strategy_name=latest.strategy_summary.strategy_name,
                no_bet_reason_code=latest.no_bet_reason_code,
                prediction_source=latest.prediction_source,
                computed_minutes_before=latest.computed_minutes_before,
                realtime_ml_failure_code=(
                    latest.realtime_ml_diagnostics.failure_code
                    if is_realtime_ml_inference_failure(latest.realtime_ml_diagnostics)
                    else None
                ),
            )
        )

    return DevRaceSummaryResponse(race_date=race_date, items=items)


def load_weekly_no_bet_drilldown(*, week_label: str) -> WeeklyNoBetDrilldownResponse:
    """週次 race_decision.csv から NO_BET レース一覧."""
    meta_dirs = sorted(Path("artifacts/meta_model").glob(f"*/{week_label}"), reverse=True)
    csv_path: Path | None = None
    for d in meta_dirs:
        candidate = d / "race_decision.csv"
        if candidate.is_file():
            csv_path = candidate
            break
    if csv_path is None:
        weekly_runs = sorted(_MVP_WEEKLY_BASE.glob(f"runs/*{week_label}*"), reverse=True)
        for d in weekly_runs:
            candidate = d / "race_decision.csv"
            if candidate.is_file():
                csv_path = candidate
                break

    if csv_path is None:
        return WeeklyNoBetDrilldownResponse(week_label=week_label, race_decision_path=None, items=[])

    items: list[WeeklyNoBetRaceItem] = []
    with csv_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not isinstance(row, dict):
                continue
            decision = str(row.get("decision", "")).strip().upper()
            if decision != "NO_BET":
                continue
            items.append(
                WeeklyNoBetRaceItem(
                    race_id=str(row.get("race_id", "")),
                    race_date=str(row.get("race_date", "")),
                    decision=decision,
                    no_bet_reason=str(row.get("no_bet_reason", "")),
                    grade_cd=str(row.get("grade_cd", "")).strip() or None,
                )
            )

    return WeeklyNoBetDrilldownResponse(
        week_label=week_label,
        race_decision_path=str(csv_path),
        items=items,
    )
