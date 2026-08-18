"""予測実行 API 向けのアプリケーションサービス."""

from __future__ import annotations

import hashlib
import math
import os
import random
import tomllib
import uuid
from collections import deque
from collections.abc import Sequence
from datetime import UTC, date, datetime, time
from itertools import combinations, groupby, permutations
from pathlib import Path
from threading import Lock
from typing import Literal, NamedTuple
from zoneinfo import ZoneInfo

import pandas as pd
import structlog

from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights
from vanguard.analysis.bet_type_calibrator import (
    get_wide_cooccurrence,
    predict_exacta_odds,
    predict_exacta_probability,
    predict_quinella_odds,
    predict_quinella_probability,
    predict_show_odds,
    predict_show_probability,
    predict_trifecta_odds,
    predict_trifecta_probability,
    predict_trio_odds,
    predict_trio_probability,
)
from vanguard.analysis.bet_type_spec import apply_bet_type_spec_if_enabled
from vanguard.analysis.live_portfolio_gates import (
    evaluate_live_race_portfolio_no_bet_gates,
    filter_live_tickets_for_confidence_gap_scope,
)
from vanguard.analysis.milp_selector import select_tickets_milp_api
from vanguard.analysis.pipeline_deploy_rescore import (
    DEPLOY_PROBA_COLUMN,
    attach_deploy_column_from_sibling,
    pipeline_stage1_scores_for_race_rows,
    weekly_use_deploy_proba_enabled,
)
from vanguard.analysis.plackett_luce import sample_plackett_luce_ranking
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.single_race_optimizer import (
    append_single_race_cover_pass,
    optimize_single_race_tickets,
    optimize_single_race_tickets_milp,
    resolve_single_race_budget,
    scale_single_race_selected_stakes,
)
from vanguard.analysis.tactic_stake_policy import apply_tactic_stake_policy
from vanguard.app_db.user_daily_spend import record_user_daily_spend
from vanguard.app_db.user_race_manual_lock import upsert_manual_prediction_lock
from vanguard.config import settings_api
from vanguard.models.dev_debug import EntryHorseDevMetrics, EntryProbabilitySource
from vanguard.models.odds_observation import OddsObservation
from vanguard.models.portfolio_no_bet_reason import (
    is_unanalyzable_no_bet_reason,
    resolve_no_bet_reason_code,
)
from vanguard.models.prediction import (
    ALL_BET_TYPES,
    EMPTY_TICKET_CANDIDATES_MESSAGE,
    ApiErrorDetail,
    BetType,
    EntryMarkKind,
    JobStatusResponse,
    LatestPredictionResponse,
    MarkBasis,
    NoBetReasonCode,
    NoBetStatus,
    PredictionDecision,
    PredictionResultPayload,
    PredictionSnapshotListItem,
    PredictionSource,
    PredictionStrategySummary,
    PredictionTicket,
    PredictRaceAccepted,
    PredictRaceRequest,
    ProAdoptedPredictionResponse,
    ProRaceTactic,
    RealtimeMlDiagnostics,
    RefreshRaceResponse,
    SingleRaceOptionPreset,
    SingleRacePresetKey,
    StrategyMode,
    build_no_bet_reason_maps,
    get_no_bet_next_action,
    get_no_bet_reason_label,
    is_realtime_ml_inference_success,
    normalize_realtime_ml_diagnostics,
    realtime_ml_diagnostics_inference_failed,
    realtime_ml_diagnostics_inference_ok,
)
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.models.race_inference_cache import RaceInferenceCache
from vanguard.services.feature_quality import compute_race_feature_missing_rate
from vanguard.services.inference_engine import get_bet_type_calibrators
from vanguard.services.inference_engine import predict_race as ml_predict_race
from vanguard.services.meta_inference_engine import (
    apply_meta_to_stage1_predictions,
    resolve_meta_ev_separation,
)
from vanguard.services.odds_observation import build_odds_observations, odds_by_horse_number
from vanguard.services.prediction_confidence import compute_prediction_confidence
from vanguard.services.prediction_race_inference import (
    apply_execution_for_user,
    ensure_race_inference_cache,
    resolve_daily_spent_jpy,
)
from vanguard.services.prediction_snapshot_store import (
    clear_pro_adopted_prediction,
    delete_all_prediction_snapshots,
    delete_prediction_snapshot,
    list_prediction_snapshots,
    load_latest_prediction_snapshot_from_disk,
    read_prediction_snapshot,
    read_pro_adopted_prediction,
    snapshot_list_item_from_latest,
    write_prediction_snapshot,
    write_pro_adopted_prediction,
)
from vanguard.services.race_service import (
    get_race_detail,
    get_race_pre_race_win_odds_for_prediction,
    get_race_snapshot_odds_by_minute,
)
from vanguard.services.tactic_profile import (
    PRO_TACTIC_KEYS,
    apply_tactic_profile_to_portfolio_params,
    build_tactic_profile_snapshot,
    get_tactic_profile,
    is_pro_tactic_profile_key,
    resolve_budget,
)
from vanguard.services.user_budget_service import get_user_budget_profile

logger = structlog.get_logger()

_jobs: dict[str, JobStatusResponse] = {}
_job_owners: dict[str, str] = {}
_latest_predictions: dict[str, LatestPredictionResponse] = {}
_predictions_by_race: dict[str, dict[str, LatestPredictionResponse]] = {}
_store_lock = Lock()
_PIPELINE_REQUIRED_COLUMNS = ("race_id", "horse_number", "pred_proba", "odds_t30")
_PIPELINE_USE_DEPLOY_PROBA_ENV_KEY = "VANGUARD_PIPELINE_USE_DEPLOY_PROBA"
_pipeline_predictions_cache: pd.DataFrame | None = None
_pipeline_predictions_cache_path: Path | None = None
_pipeline_predictions_cache_mtime_ns: int | None = None
_daily_budget_usage_jpy: dict[str, int] = {}
_grade_special_daily_budget_usage_jpy: dict[str, int] = {}
_portfolio_params_cache: PortfolioParams | None = None
_portfolio_params_cache_key: tuple[str, int, int, int, int, str] | None = None
_fallback_events: deque[bool] = deque(maxlen=200)
_fallback_consecutive_count = 0
_fallback_circuit_open = False
_PORTFOLIO_CONFIG_ENV_KEY = "VANGUARD_PORTFOLIO_CONFIG_PATH"
_PORTFOLIO_CONFIG_DEFAULT_PATH = "artifacts/portfolio_opt/best_portfolio_config.toml"
_UI_PREDICTION_MODE_ENV_KEY = "VANGUARD_UI_PREDICTION_MODE"
_SINGLE_RACE_SELECTOR_MODE_ENV_KEY = "VANGUARD_SINGLE_RACE_SELECTOR_MODE"
_RUNTIME_MINUTE_CORRECTION_PROFILE_ENV_KEY = "VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE"
_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY = "VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH"
_FALLBACK_CIRCUIT_ENABLED_ENV_KEY = "VANGUARD_FALLBACK_CIRCUIT_ENABLED"
_FALLBACK_CIRCUIT_WINDOW_ENV_KEY = "VANGUARD_FALLBACK_CIRCUIT_WINDOW"
_FALLBACK_CIRCUIT_MAX_EVENTS_ENV_KEY = "VANGUARD_FALLBACK_CIRCUIT_MAX_EVENTS"
_FALLBACK_CIRCUIT_MAX_CONSECUTIVE_ENV_KEY = "VANGUARD_FALLBACK_CIRCUIT_MAX_CONSECUTIVE"
_BET_UNIT_JPY = 100
_GRADE_NAME_TO_CODE: dict[str, str] = {
    "G1": "A",
    "G2": "B",
    "G3": "C",
    "重賞": "D",
}
_JST = ZoneInfo("Asia/Tokyo")


def _resolve_objective_name(*, strategy_mode: StrategyMode) -> str:
    if strategy_mode == "single_race_opt":
        return "single_race_ev_max"
    return "long_horizon_survivability"


def get_pro_race_tactic_budget_caps(*, params: PortfolioParams | None = None) -> dict[str, int]:
    """v3 PRO 戦術ごとの 1 レース予算上限 (設定上限を絶対天井とする)."""
    loaded = params or _load_portfolio_params()
    pro_ceiling = max(loaded.max_bet_per_race, 0)
    caps: dict[str, int] = {"standard": pro_ceiling, "defensive": pro_ceiling}
    for tactic in PRO_TACTIC_KEYS:
        profile = get_tactic_profile(tactic)
        assert profile is not None
        caps[tactic] = min(
            resolve_budget(b_0=pro_ceiling, budget_ratio=profile.budget_ratio),
            pro_ceiling,
        )
    caps["focus"] = caps["gamble"]
    return caps


def _apply_pro_race_tactic_preset(*, params: PortfolioParams, pro_race_tactic: ProRaceTactic) -> PortfolioParams:
    """v3 戦術プリセット: TacticDelta を PortfolioParams に写す. standard は PRO 予算を single_race 正本へ写す."""
    from vanguard.services.preset_trial_runtime import is_trial_preset_key, resolve_trial_preset_portfolio_params
    from vanguard.services.tactic_profile import (
        apply_defensive_s2_u4,
        resolve_defensive_base_params,
        resolve_standard_pro_race_params,
    )

    if is_trial_preset_key(pro_race_tactic):
        return resolve_trial_preset_portfolio_params(params, pro_race_tactic)
    if pro_race_tactic == "defensive":
        return apply_defensive_s2_u4(resolve_defensive_base_params(params))
    if get_tactic_profile(pro_race_tactic) is not None:
        return apply_tactic_profile_to_portfolio_params(params=params, pro_race_tactic=pro_race_tactic)
    if pro_race_tactic == "standard":
        return resolve_standard_pro_race_params(params)
    return params


def _resolve_ev_below_threshold_reason_text(
    *,
    strategy_mode: StrategyMode,
    objective_score: float | None,
    params: PortfolioParams,
    gate_reasons: tuple[str, ...] = (),
) -> str:
    if strategy_mode != "single_race_opt":
        return "期待値しきい値未達のため見送り"
    if gate_reasons:
        if (
            len(gate_reasons) == 1
            and gate_reasons[0] == "min_total_expected_profit_jpy"
            and objective_score is not None
            and int(params.single_race_min_total_expected_profit_jpy) > 0
        ):
            minimum_profit = int(params.single_race_min_total_expected_profit_jpy)
            return (
                "単体レース最適化の期待利益しきい値未達のため見送り"
                f"(expected_profit={objective_score:.0f}円 < min={minimum_profit}円)"
            )
        return f"単体レース最適化のゲート未達のため見送り({','.join(gate_reasons)})"
    minimum_profit = int(params.single_race_min_total_expected_profit_jpy)
    if objective_score is None or minimum_profit <= 0:
        return "単体レース最適化の条件を満たさないため見送り"
    return (
        "単体レース最適化の期待利益しきい値未達のため見送り"
        f"(expected_profit={objective_score:.0f}円 < min={minimum_profit}円)"
    )


def _effective_single_race_budget_cap(*, params: PortfolioParams, budget_override: int | None) -> int:
    cap = resolve_single_race_budget(params=params)
    if budget_override is not None:
        cap = min(cap, max(budget_override, 0))
    return cap


def _uses_tactic_profile_pro_race_tactic(pro_race_tactic: ProRaceTactic | None) -> bool:
    return pro_race_tactic is not None and pro_race_tactic in PRO_TACTIC_KEYS


_uses_v2_pro_race_tactic = _uses_tactic_profile_pro_race_tactic


def _resolve_finalize_budget_per_race(
    *,
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    budget_per_race: int,
    budget_override: int | None,
    pro_race_tactic: ProRaceTactic | None,
) -> int:
    """finalize [8] の基準予算。v2 PRO 戦術は B_disp のみ (カバー上乗せなし)."""
    if strategy_mode == "single_race_opt" and _uses_v2_pro_race_tactic(pro_race_tactic):
        cap = resolve_single_race_budget(params=params)
        if budget_override is not None:
            cap = min(cap, max(budget_override, 0))
        return max(cap, 0)
    return budget_per_race


def _effective_single_race_stake_scaling_budget_cap(*, params: PortfolioParams, budget_override: int | None) -> int:
    """単体レースの stake scaling 上限(第1段予算 + カバー通過 ON 時の上乗せ枠)."""
    cap = _effective_single_race_budget_cap(params=params, budget_override=budget_override)
    if params.single_race_cover_pass_enabled:
        cap += max(0, int(params.single_race_cover_pass_extra_budget_jpy))
    return cap


def _apply_single_race_stake_scaling(
    tickets: list[PredictionTicket],
    *,
    strategy_mode: StrategyMode,
    params: PortfolioParams,
    budget_override: int | None,
    pro_race_tactic: ProRaceTactic | None = None,
    race_id: str | None = None,
) -> list[PredictionTicket]:
    if strategy_mode != "single_race_opt" or not tickets:
        return tickets
    if _uses_v2_pro_race_tactic(pro_race_tactic):
        profile = get_tactic_profile(pro_race_tactic) if pro_race_tactic is not None else None
        result = apply_tactic_stake_policy(
            tickets=tickets,
            params=params,
            profile=profile,
            budget_override=budget_override,
        )
        snapshot = (
            build_tactic_profile_snapshot(profile=profile, b_0=max(params.max_bet_per_race, 0))
            if profile is not None
            else None
        )
        logger.info(
            "tactic_stake_policy",
            race_id=race_id,
            pro_race_tactic=pro_race_tactic,
            b_disp=result.b_disp,
            per_ticket_cap_jpy=result.per_ticket_cap_jpy,
            stake_scaling_mode=params.single_race_stake_scaling_mode,
            stake_scaling_applied=result.stake_scaling_applied,
            ticket_count=len(result.tickets),
            total_stake=sum(ticket.recommended_bet_unit for ticket in result.tickets),
            tactic_profile_snapshot=snapshot,
        )
        return result.tickets
    budget_cap = _effective_single_race_stake_scaling_budget_cap(params=params, budget_override=budget_override)
    return scale_single_race_selected_stakes(tickets, params=params, budget_cap=budget_cap)


def _apply_single_race_overrides(
    *,
    params: PortfolioParams,
    overrides: PredictRaceRequest.SingleRaceOverrides | None,
) -> PortfolioParams:
    if overrides is None:
        return params
    update_fields: dict[str, int | float | bool] = {}
    if overrides.max_bet_per_race is not None:
        update_fields["single_race_max_bet_per_race"] = int(overrides.max_bet_per_race)
    if overrides.max_tickets_total is not None:
        update_fields["single_race_max_tickets_total"] = int(overrides.max_tickets_total)
    if overrides.max_tickets_per_bet_type is not None:
        update_fields["single_race_max_tickets_per_bet_type"] = int(overrides.max_tickets_per_bet_type)
    if overrides.min_expected_return_index is not None:
        update_fields["single_race_min_expected_return_index"] = float(overrides.min_expected_return_index)
    if overrides.max_share_per_bet_type is not None:
        update_fields["single_race_max_share_per_bet_type"] = float(overrides.max_share_per_bet_type)
    if overrides.min_total_expected_profit_jpy is not None:
        update_fields["single_race_min_total_expected_profit_jpy"] = int(overrides.min_total_expected_profit_jpy)
    if overrides.cover_pass_enabled is not None:
        update_fields["single_race_cover_pass_enabled"] = bool(overrides.cover_pass_enabled)
    if overrides.cover_pass_extra_budget_jpy is not None:
        update_fields["single_race_cover_pass_extra_budget_jpy"] = int(overrides.cover_pass_extra_budget_jpy)
    if overrides.objective_or_hit_weight is not None:
        update_fields["single_race_objective_or_hit_weight"] = float(overrides.objective_or_hit_weight)
    if not update_fields:
        return params
    return params.model_copy(update=update_fields)


def _single_race_applied_options_from_params(*, params: PortfolioParams) -> SingleRaceOptionPreset:
    """単体レース最適化に用いた ``PortfolioParams`` から、実際に適用した制約を API 向けに組み立てる."""
    return SingleRaceOptionPreset(
        max_bet_per_race=max(100, int(params.single_race_max_bet_per_race)),
        max_tickets_total=max(1, int(params.single_race_max_tickets_total)),
        max_tickets_per_bet_type=max(1, int(params.single_race_max_tickets_per_bet_type)),
        min_expected_return_index=max(0.0, float(params.single_race_min_expected_return_index)),
        max_share_per_bet_type=min(max(0.0, float(params.single_race_max_share_per_bet_type)), 1.0),
        min_total_expected_profit_jpy=max(0, int(params.single_race_min_total_expected_profit_jpy)),
        cover_pass_enabled=bool(params.single_race_cover_pass_enabled),
        cover_pass_extra_budget_jpy=max(0, int(params.single_race_cover_pass_extra_budget_jpy)),
        objective_or_hit_weight=max(0.0, float(params.single_race_objective_or_hit_weight)),
    )


def invalidate_portfolio_params_cache() -> None:
    """PRO 設定 commit 後など、ポートフォリオパラメータの再読込を促す."""
    global _portfolio_params_cache
    global _portfolio_params_cache_key
    _portfolio_params_cache = None
    _portfolio_params_cache_key = None


def clear_prediction_cache() -> None:
    """メモリ上の PRO 予測キャッシュを全消去する (テスト間の状態共有を防ぐ)."""
    with _store_lock:
        _predictions_by_race.clear()
        _latest_predictions.clear()


def reset_module_state_for_tests() -> None:
    """pytest autouse 専用: モジュール級 mutable 状態を初期化する.

    並列実行 (-n auto) でも同一 worker 内のテスト順序に依存しないよう、
    予測 API・フォールバック回路・パイプライン CSV キャッシュ等を毎テスト前後でクリアする。
    """
    global _pipeline_predictions_cache
    global _pipeline_predictions_cache_mtime_ns
    global _pipeline_predictions_cache_path
    global _fallback_consecutive_count
    global _fallback_circuit_open

    clear_prediction_cache()
    invalidate_portfolio_params_cache()
    with _store_lock:
        _jobs.clear()
        _job_owners.clear()
    _daily_budget_usage_jpy.clear()
    _grade_special_daily_budget_usage_jpy.clear()
    _pipeline_predictions_cache = None
    _pipeline_predictions_cache_path = None
    _pipeline_predictions_cache_mtime_ns = None
    _fallback_events.clear()
    _fallback_consecutive_count = 0
    _fallback_circuit_open = False


def evict_prediction_cache_for_user(user_id: str) -> None:
    """メモリ上の PRO 予測キャッシュから指定ユーザーのエントリを除去する."""
    prefix = f"{user_id}:"
    with _store_lock:
        keys = [key for key in _latest_predictions if key.startswith(prefix)]
        for key in keys:
            _latest_predictions.pop(key, None)
            _predictions_by_race.pop(key, None)


def _portfolio_params_cache_mtime_key() -> tuple[str, int, int, int, int, str]:
    from vanguard.analysis.portfolio_toml import budget_profile_toml_path, resolve_runtime_path

    config_path = Path(os.getenv(_PORTFOLIO_CONFIG_ENV_KEY, _PORTFOLIO_CONFIG_DEFAULT_PATH))
    override_path = resolve_runtime_path(settings_api.portfolio_runtime_override_path)
    budget_path = budget_profile_toml_path()

    def _stat_key(path: Path) -> tuple[int, int]:
        if not path.is_file():
            return (0, 0)
        stat = path.stat()
        return (stat.st_mtime_ns, stat.st_size)

    override_digest = ""
    if override_path.is_file():
        override_digest = hashlib.sha256(override_path.read_bytes()).hexdigest()

    exp_key = _stat_key(config_path)
    budget_key = _stat_key(budget_path)
    return (
        str(config_path.resolve()),
        exp_key[0],
        exp_key[1],
        budget_key[0],
        budget_key[1],
        override_digest,
    )


def _load_portfolio_params() -> PortfolioParams:
    """最適化済みポートフォリオパラメータをロードする (予算正本 + runtime override をマージ)."""
    global _portfolio_params_cache
    global _portfolio_params_cache_key
    mtime_key = _portfolio_params_cache_mtime_key()
    if _portfolio_params_cache is not None and (
        _portfolio_params_cache_key is None or _portfolio_params_cache_key == mtime_key
    ):
        return _portfolio_params_cache
    config_path = Path(os.getenv(_PORTFOLIO_CONFIG_ENV_KEY, _PORTFOLIO_CONFIG_DEFAULT_PATH))
    from vanguard.analysis.portfolio_toml import overlay_effective_budget_on_params, resolve_runtime_path

    override_path = resolve_runtime_path(settings_api.portfolio_runtime_override_path)
    if config_path.exists():
        _portfolio_params_cache = load_params_from_toml(
            config_path,
            use_default_budget_profile=True,
            runtime_override_path=override_path,
        )
    else:
        from vanguard.analysis.portfolio_toml import load_effective_budget_dict

        effective = load_effective_budget_dict(override_path=override_path)
        if effective:
            filtered = {k: v for k, v in effective.items() if k in PortfolioParams.model_fields}
            _portfolio_params_cache = PortfolioParams.model_validate(filtered)
        else:
            _portfolio_params_cache = PortfolioParams()
            logger.warning("ポートフォリオ設定が未検出のためデフォルト値を使用", path=str(config_path))
    _portfolio_params_cache = overlay_effective_budget_on_params(
        _portfolio_params_cache,
        override_path=override_path,
    )
    from vanguard.analysis.guardrail_multiplier import (
        apply_runtime_bet_size_override,
    )
    from vanguard.analysis.portfolio_toml import load_effective_budget_dict

    runtime_effective = load_effective_budget_dict(override_path=override_path) if override_path.is_file() else None
    _portfolio_params_cache = apply_runtime_bet_size_override(
        _portfolio_params_cache,
        runtime_effective=runtime_effective,
    )
    _portfolio_params_cache_key = mtime_key
    override_max_bet = None
    if override_path.is_file():
        from vanguard.analysis.portfolio_toml import load_runtime_override_dict

        override_max_bet = load_runtime_override_dict(override_path).get("max_bet_per_race")
    logger.info(
        "ポートフォリオ予算を解決",
        max_bet_per_race=_portfolio_params_cache.max_bet_per_race,
        max_bet_per_day=_portfolio_params_cache.max_bet_per_day,
        staking_mode=_portfolio_params_cache.staking_mode,
        runtime_override_path=str(override_path) if override_path.is_file() else None,
        runtime_override_max_bet_per_race=override_max_bet,
    )
    return _portfolio_params_cache


def _parse_portfolio_config(config_path: Path) -> dict[str, object]:
    """portfolio_optimizer が出力する設定ファイルを読み込む.

    標準 TOML としてパースを試み、失敗した場合は JSON 値を含む
    ``key = value`` 形式の行単位パーサーにフォールバックする。
    """
    import json

    try:
        with config_path.open("rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError:
        pass
    raw: dict[str, object] = {}
    for line in config_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        try:
            raw[key] = json.loads(value)
        except json.JSONDecodeError:
            raw[key] = value
    return raw


def _ev_threshold_eri(params: PortfolioParams) -> dict[BetType, float]:
    """EV閾値をERI形式(ev_adj + 1.0)に変換する."""
    return {
        "win": params.ev_threshold_win + 1.0,
        "show": params.ev_threshold_show + 1.0,
        "wide": params.ev_threshold_wide + 1.0,
        "frame_quinella": params.ev_threshold_frame_quinella + 1.0,
        "quinella": params.ev_threshold_quinella + 1.0,
        "exacta": params.ev_threshold_exacta + 1.0,
        "trio": params.ev_threshold_trio + 1.0,
        "trifecta": params.ev_threshold_trifecta + 1.0,
    }


def _cooccurrence_factor(pop_i: float, pop_j: float, params: PortfolioParams) -> float:
    """ワイドペア共起係数(portfolio_simulator と同一)."""
    p1 = int(max(1, min(pop_i, 18)))
    p2 = int(max(1, min(pop_j, 18)))
    bucket = max(p1, p2)
    if bucket <= 3:
        return params.cooccurrence_top3
    if bucket <= 8:
        return params.cooccurrence_mid
    return params.cooccurrence_low


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _build_data_version(*, race_id: str, snapshot_at: str) -> str:
    return f"{snapshot_at}#{race_id}"


def _compute_minutes_before_start(detail: RaceDetail) -> int | None:
    start_time_text = (detail.start_time or "").strip()
    parts = start_time_text.split(":")
    if len(parts) != 2:
        return None
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    start_at = datetime.combine(detail.race_date, time(hour=hour, minute=minute), tzinfo=_JST)
    now = datetime.now(_JST)
    return int((start_at - now).total_seconds() // 60)


def _resolve_target_snapshot_minute(
    *,
    computed_minutes_before: int | None,
    odds_by_horse_and_minute: dict[int, dict[int, float]],
) -> int | None:
    """適用する分前スナップショットを決定する.

    優先順位:
    1. 計算nとの差分が最小
    2. 利用可能頭数が多い分前
    3. それでも同点なら、発走に近い分前(小さい値)
    """
    minute_counts: dict[int, int] = {}
    for odds_by_minute in odds_by_horse_and_minute.values():
        for minute in odds_by_minute:
            minute_counts[minute] = minute_counts.get(minute, 0) + 1
    if not minute_counts:
        return None
    available_minutes = sorted(minute_counts.keys())
    if computed_minutes_before is not None and computed_minutes_before <= 0:
        # 発走後予測: 利用可能な pre-race スナップショットのうち発走に最も近い時点を採用する。
        return min(
            available_minutes,
            key=lambda minute: (-minute_counts[minute], minute),
        )
    if computed_minutes_before is None:
        # n算出不能時は、カバレッジ優先で既定30分に近い時点を採用する。
        return max(available_minutes, key=lambda minute: (minute_counts[minute], -abs(minute - 30), minute))
    return min(
        available_minutes,
        key=lambda minute: (
            abs(minute - computed_minutes_before),
            -minute_counts[minute],
            minute,
        ),
    )


def capture_entry_snapshot(detail: RaceDetail) -> list[RaceEntry]:
    """推論確定時点の出馬表行を deep copy で返す (§9.10.4 / api §4.7.1)."""
    return [entry.model_copy(deep=True) for entry in detail.entries]


def _derive_popularity_from_win_odds(entries: list[RaceEntry]) -> list[RaceEntry]:
    """有効な単勝オッズから人気順 (1=最人気) を付与する。同オッズは同一人気 (JRA 慣行)."""
    result = [entry.model_copy(deep=True) for entry in entries]
    ranked: list[tuple[int, float]] = [
        (index, float(entry.odds)) for index, entry in enumerate(result) if entry.odds is not None and entry.odds > 0
    ]
    if not ranked:
        return result
    ranked.sort(key=lambda item: item[1])
    next_rank = 1
    for _odds_value, group in groupby(ranked, key=lambda item: item[1]):
        tied = list(group)
        for index, _ in tied:
            result[index] = result[index].model_copy(update={"popularity": next_rank})
        next_rank += len(tied)
    return result


def _apply_runtime_snapshot_odds(
    detail: RaceDetail,
) -> tuple[RaceDetail, int | None, int | None, list[OddsObservation]]:
    computed_minutes_before = _compute_minutes_before_start(detail)
    odds_by_horse, applied_minutes_before, history_rows = get_race_pre_race_win_odds_for_prediction(detail.race_id)
    if odds_by_horse:
        updated_detail = detail.model_copy(deep=True)
        for entry in updated_detail.entries:
            applied_odds = odds_by_horse.get(entry.horse_number)
            if applied_odds is None or applied_odds <= 0:
                continue
            entry.odds = float(applied_odds)
        updated_detail.entries = _derive_popularity_from_win_odds(updated_detail.entries)
        observations = build_odds_observations(
            updated_detail,
            source="history",
            applied_minutes_before=applied_minutes_before,
            history_rows=history_rows,
        )
        return updated_detail, computed_minutes_before, applied_minutes_before, observations

    odds_by_horse_and_minute = get_race_snapshot_odds_by_minute(detail.race_id)
    applied_minutes_before = _resolve_target_snapshot_minute(
        computed_minutes_before=computed_minutes_before,
        odds_by_horse_and_minute=odds_by_horse_and_minute,
    )
    if applied_minutes_before is None:
        return detail, computed_minutes_before, None, []
    updated_detail = detail.model_copy(deep=True)
    for entry in updated_detail.entries:
        odds_by_minute = odds_by_horse_and_minute.get(entry.horse_number)
        if not odds_by_minute:
            continue
        applied_odds = odds_by_minute.get(applied_minutes_before)
        if applied_odds is None or applied_odds <= 0:
            continue
        entry.odds = float(applied_odds)
    updated_detail.entries = _derive_popularity_from_win_odds(updated_detail.entries)
    observations = build_odds_observations(
        updated_detail,
        source="anomaly_snapshot",
        applied_minutes_before=applied_minutes_before,
    )
    return updated_detail, computed_minutes_before, applied_minutes_before, observations


def _clip(value: float, *, low: float, high: float) -> float:
    return max(low, min(high, value))


def _estimate_show_probability(win_probability: float, *, params: PortfolioParams) -> float:
    """校正モデルがあればそちらを使い、なければ線形近似にフォールバックする."""
    calibrators = get_bet_type_calibrators()
    result = predict_show_probability(
        calibrators,
        win_probability,
        fallback_multiplier=params.show_prob_multiplier,
        fallback_cap=params.show_prob_cap,
    )
    return float(result[0])


def _estimate_show_odds(win_odds: float, *, params: PortfolioParams) -> float:
    """校正モデルがあればそちらを使い、なければ線形近似にフォールバックする."""
    calibrators = get_bet_type_calibrators()
    result = predict_show_odds(
        calibrators,
        win_odds,
        fallback_slope=params.show_odds_slope,
        fallback_intercept=params.show_odds_intercept,
    )
    return float(result[0])


def _estimate_wide_pair_probability(
    show_p_1: float,
    show_p_2: float,
    *,
    params: PortfolioParams,
    popularity_1: float | None = None,
    popularity_2: float | None = None,
) -> float:
    """校正モデルがあればそちらを使い、なければ線形近似にフォールバックする."""
    pop_1 = popularity_1 if popularity_1 is not None else 9.0
    pop_2 = popularity_2 if popularity_2 is not None else 9.0
    calibrators = get_bet_type_calibrators()
    corr = get_wide_cooccurrence(
        calibrators,
        pop_1,
        pop_2,
        fallback_top3=params.cooccurrence_top3,
        fallback_mid=params.cooccurrence_mid,
        fallback_low=params.cooccurrence_low,
    )
    return min(0.999, show_p_1 * show_p_2 * corr)


def _wide_odds_raw_estimate(win_odds_1: float, win_odds_2: float, *, params: PortfolioParams) -> float:
    """ワイド raw 推定オッズ (下限フロア前)."""
    return min(win_odds_1, win_odds_2) * params.wide_odds_multiplier


def _estimate_wide_odds(win_odds_1: float, win_odds_2: float, *, params: PortfolioParams) -> float:
    """ワイドオッズを近似する(portfolio_simulator と同一式)."""
    return max(params.min_odds_wide, _wide_odds_raw_estimate(win_odds_1, win_odds_2, params=params))


def _apply_wide_conservative_ev_penalties(
    wide_eri: float,
    *,
    params: PortfolioParams,
    wide_odds_raw: float,
    popularity_1: float | None,
    popularity_2: float | None,
) -> float:
    """保守プリセット再設計 ablation 用のワイド EV 補正."""
    adjusted = wide_eri
    if params.favorite_included_wide_ev_penalty < 1.0:
        pop_a = int(popularity_1) if popularity_1 is not None else 99
        pop_b = int(popularity_2) if popularity_2 is not None else 99
        if pop_a == 1 or pop_b == 1:
            adjusted *= params.favorite_included_wide_ev_penalty
    if params.low_odds_wide_ev_penalty < 1.0 and wide_odds_raw <= params.low_odds_wide_ev_penalty_max_odds:
        adjusted *= params.low_odds_wide_ev_penalty
    return adjusted


def _estimate_quinella_pair_probability(win_p_1: float, win_p_2: float, *, params: PortfolioParams) -> float:
    """馬連の同時入線確率を推定する."""
    calibrators = get_bet_type_calibrators()
    raw = win_p_1 * win_p_2
    result = predict_quinella_probability(
        calibrators,
        raw,
        fallback_multiplier=params.quinella_prob_multiplier,
        fallback_cap=0.999,
    )
    return float(result[0])


def _estimate_quinella_odds(win_odds_1: float, win_odds_2: float, *, params: PortfolioParams) -> float:
    """馬連オッズを推定する."""
    calibrators = get_bet_type_calibrators()
    base = min(win_odds_1, win_odds_2)
    result = predict_quinella_odds(
        calibrators,
        base,
        fallback_multiplier=params.quinella_odds_multiplier,
    )
    return max(params.min_odds_quinella, float(result[0]))


def _estimate_exacta_pair_probability(win_p_1: float, win_p_2: float, *, params: PortfolioParams) -> float:
    """馬単の順序付き同時入線確率を推定する."""
    calibrators = get_bet_type_calibrators()
    raw = win_p_1 * win_p_2
    result = predict_exacta_probability(
        calibrators,
        raw,
        fallback_multiplier=params.exacta_prob_multiplier,
        fallback_cap=0.999,
    )
    return float(result[0])


def _estimate_exacta_odds(win_odds_1: float, win_odds_2: float, *, params: PortfolioParams) -> float:
    """馬単オッズを推定する."""
    calibrators = get_bet_type_calibrators()
    base = max(win_odds_1, win_odds_2)
    result = predict_exacta_odds(
        calibrators,
        base,
        fallback_multiplier=params.exacta_odds_multiplier,
    )
    return max(params.min_odds_exacta, float(result[0]))


def _estimate_trio_probability(win_p_1: float, win_p_2: float, win_p_3: float, *, params: PortfolioParams) -> float:
    """三連複の同時入線確率を推定する."""
    calibrators = get_bet_type_calibrators()
    raw = win_p_1 * win_p_2 * win_p_3
    result = predict_trio_probability(
        calibrators,
        raw,
        fallback_multiplier=params.trio_prob_multiplier,
        fallback_cap=0.999,
    )
    return float(result[0])


def _estimate_trio_odds(win_odds_1: float, win_odds_2: float, win_odds_3: float, *, params: PortfolioParams) -> float:
    """三連複オッズを推定する."""
    calibrators = get_bet_type_calibrators()
    base = min(win_odds_1, win_odds_2, win_odds_3)
    result = predict_trio_odds(
        calibrators,
        base,
        fallback_multiplier=params.trio_odds_multiplier,
    )
    return max(params.min_odds_trio, float(result[0]))


def _estimate_trifecta_probability(
    win_p_1: float,
    win_p_2: float,
    win_p_3: float,
    *,
    params: PortfolioParams,
) -> float:
    """三連単の順序付き同時入線確率を推定する."""
    calibrators = get_bet_type_calibrators()
    raw = win_p_1 * win_p_2 * win_p_3
    result = predict_trifecta_probability(
        calibrators,
        raw,
        fallback_multiplier=params.trifecta_prob_multiplier,
        fallback_cap=0.999,
    )
    return float(result[0])


def _estimate_trifecta_odds(
    win_odds_1: float,
    win_odds_2: float,
    win_odds_3: float,
    *,
    params: PortfolioParams,
) -> float:
    """三連単オッズを推定する."""
    calibrators = get_bet_type_calibrators()
    base = max(win_odds_1, win_odds_2, win_odds_3)
    result = predict_trifecta_odds(
        calibrators,
        base,
        fallback_multiplier=params.trifecta_odds_multiplier,
    )
    return max(params.min_odds_trifecta, float(result[0]))


def _compute_kelly_bet_amount(p_hit: float, odds_adj: float, *, params: PortfolioParams) -> int:
    """分数 Kelly でベット額を算出する (100円単位丸め, portfolio_simulator と同一)."""
    b = odds_adj - 1.0
    if b <= 0:
        return 0
    f_star = (p_hit * b - (1.0 - p_hit)) / b
    f_exec = max(0.0, f_star) * params.kelly_fraction
    raw = params.kelly_bankroll * f_exec
    amount = int(raw // 100) * 100
    return min(max(amount, 0), params.kelly_max_bet_per_ticket)


def _compute_bet_amount(
    odds_adj: float,
    *,
    params: PortfolioParams,
    p_hit: float | None = None,
    bet_type: BetType | None = None,
) -> int:
    """購入額を算出する(portfolio_simulator と同一ロジック, 100円単位に丸め)."""
    if params.staking_mode == "halt":
        return 0
    if params.staking_mode == "fractional_kelly" and p_hit is not None:
        base = _compute_kelly_bet_amount(p_hit, odds_adj, params=params)
    else:
        base = params.fixed_bet_amount
        if odds_adj >= params.high_odds_threshold:
            base = int(base * params.high_odds_decay)
        base = max(100, (base // 100) * 100)
    amount = apply_bet_type_spec_if_enabled(
        base,
        bet_type,
        max_cap_jpy=params.kelly_max_bet_per_ticket,
    )
    return _apply_live_guardrail_multiplier(amount, params=params)


def _apply_live_guardrail_multiplier(amount: int, *, params: PortfolioParams) -> int:
    """live 推奨額に guardrail_multiplier を適用する (M-14)."""
    if amount <= 0 or params.guardrail_multiplier >= 1.0:
        return amount
    scaled = int(amount * params.guardrail_multiplier)
    return (scaled // _BET_UNIT_JPY * _BET_UNIT_JPY) if scaled >= _BET_UNIT_JPY else 0


def _resolve_recommended_bet_unit(
    odds_adj: float,
    *,
    params: PortfolioParams,
    p_hit: float | None = None,
    bet_type: BetType | None = None,
) -> int | None:
    """執行可能な購入額を返す. 100 円未満は None (portfolio_simulator の bet_amount>0 除外に相当)."""
    amount = _compute_bet_amount(odds_adj, params=params, p_hit=p_hit, bet_type=bet_type)
    if amount < _BET_UNIT_JPY:
        return None
    return amount


def _parse_bool_env(name: str, *, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int_env(name: str, *, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("数値環境変数の解析に失敗したためデフォルトを利用", name=name, raw=raw, default=default)
        return default


def _parse_csv_env(name: str) -> set[str]:
    raw = os.getenv(name, "")
    return {x.strip() for x in raw.split(",") if x.strip()}


def _fallback_circuit_config() -> tuple[bool, int, int, int]:
    # M-20: live 主レーンの fallback 異常検知は既定 ON (明示 0/false でのみ無効化)
    enabled = _parse_bool_env(_FALLBACK_CIRCUIT_ENABLED_ENV_KEY, default=True)
    window = max(_parse_int_env(_FALLBACK_CIRCUIT_WINDOW_ENV_KEY, default=10), 1)
    max_events = max(_parse_int_env(_FALLBACK_CIRCUIT_MAX_EVENTS_ENV_KEY, default=3), 1)
    max_consecutive = max(_parse_int_env(_FALLBACK_CIRCUIT_MAX_CONSECUTIVE_ENV_KEY, default=2), 1)
    return enabled, window, max_events, max_consecutive


def _register_fallback_event(*, fallback_used: bool) -> tuple[bool, dict[str, int]]:
    global _fallback_consecutive_count
    global _fallback_circuit_open

    enabled, window, max_events, max_consecutive = _fallback_circuit_config()
    with _store_lock:
        _fallback_events.append(fallback_used)
        _fallback_consecutive_count = _fallback_consecutive_count + 1 if fallback_used else 0
        recent = list(_fallback_events)[-window:]
        recent_fallback_count = sum(1 for x in recent if x)
        should_open = enabled and (
            (len(recent) >= window and recent_fallback_count >= max_events)
            or _fallback_consecutive_count >= max_consecutive
        )
        if should_open:
            _fallback_circuit_open = True
        circuit_open = _fallback_circuit_open

    telemetry = {
        "window": window,
        "max_events": max_events,
        "max_consecutive": max_consecutive,
        "recent_sample_size": len(recent),
        "recent_fallback_count": recent_fallback_count,
        "consecutive_fallback_count": _fallback_consecutive_count,
    }
    return circuit_open, telemetry


def _resolve_liquidity_cap_for_bet_type(*, bet_type: BetType, params: PortfolioParams) -> int:
    pool_size = int(params.liquidity_default_pool_size_by_bet_type.get(bet_type, 0))
    if pool_size <= 0:
        return 0
    max_share = _clip(float(params.liquidity_max_pool_share_per_ticket), low=0.0, high=1.0)
    raw_cap = int(pool_size * max_share)
    return max(0, (raw_cap // _BET_UNIT_JPY) * _BET_UNIT_JPY)


def _apply_liquidity_hard_cap(*, candidates: list[PredictionTicket], params: PortfolioParams) -> list[PredictionTicket]:
    if not candidates or not params.liquidity_cap_enabled:
        return candidates

    min_ticket = max(int(params.liquidity_min_ticket_jpy), _BET_UNIT_JPY)
    adjusted: list[PredictionTicket] = []
    scaled_count = 0
    dropped_count = 0
    for ticket in candidates:
        cap = _resolve_liquidity_cap_for_bet_type(bet_type=ticket.bet_type, params=params)
        if cap <= 0:
            adjusted.append(ticket)
            continue
        next_amount = min(ticket.recommended_bet_unit, cap)
        next_amount = (next_amount // _BET_UNIT_JPY) * _BET_UNIT_JPY
        if next_amount < min_ticket:
            dropped_count += 1
            continue
        if next_amount != ticket.recommended_bet_unit:
            scaled_count += 1
            adjusted.append(ticket.model_copy(update={"recommended_bet_unit": next_amount}))
            continue
        adjusted.append(ticket)

    if scaled_count > 0 or dropped_count > 0:
        logger.info(
            "流動性ハードキャップを適用",
            total_candidates=len(candidates),
            scaled_count=scaled_count,
            dropped_count=dropped_count,
        )
    return adjusted


def _is_limited_release_mode() -> bool:
    return _parse_bool_env("VANGUARD_LIMITED_RELEASE_MODE", default=False)


def _is_show_wide_enabled_for_race(*, race_id: str) -> bool:
    if not _is_limited_release_mode():
        return True
    allowed_race_ids = _parse_csv_env("VANGUARD_LIMITED_RELEASE_ALLOWED_RACE_IDS")
    return race_id in allowed_race_ids


def _limited_release_total_budget() -> int:
    return _parse_int_env("VANGUARD_LIMITED_RELEASE_TOTAL_BUDGET", default=400)


def _limited_release_per_race_budget() -> int:
    return _parse_int_env("VANGUARD_LIMITED_RELEASE_PER_RACE_BUDGET", default=300)


def _limited_release_per_day_budget() -> int:
    return _parse_int_env("VANGUARD_LIMITED_RELEASE_PER_DAY_BUDGET", default=600)


def _limited_release_max_tickets_by_type() -> dict[BetType, int]:
    return {
        "win": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_WIN_TICKETS", default=1),
        "show": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_SHOW_TICKETS", default=1),
        "wide": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_WIDE_TICKETS", default=1),
        "frame_quinella": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_FRAME_QUINELLA_TICKETS", default=1),
        "quinella": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_QUINELLA_TICKETS", default=0),
        "exacta": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_EXACTA_TICKETS", default=0),
        "trio": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_TRIO_TICKETS", default=0),
        "trifecta": _parse_int_env("VANGUARD_LIMITED_RELEASE_MAX_TRIFECTA_TICKETS", default=0),
    }


def _effective_budget_limits(*, params: PortfolioParams, limited_release_mode: bool) -> tuple[int, int]:
    if not limited_release_mode:
        return max(params.max_bet_per_race, 0), max(params.max_bet_per_day, 0)
    race_budget = min(_limited_release_total_budget(), _limited_release_per_race_budget())
    day_budget = _limited_release_per_day_budget()
    return max(race_budget, 0), max(day_budget, 0)


def _resolve_ui_prediction_mode() -> str:
    raw = os.getenv(_UI_PREDICTION_MODE_ENV_KEY, "realtime_first").strip().lower()
    if raw in {"realtime_first", "pipeline_first"}:
        return raw
    logger.warning(
        "不正な UI 予測モード指定のため realtime_first を使用",
        env_key=_UI_PREDICTION_MODE_ENV_KEY,
        received=raw,
    )
    return "realtime_first"


def _runtime_minute_correction_profile() -> dict[str, float]:
    profile: dict[str, float] = {
        "t30_max_minutes": 45.0,
        "t60_max_minutes": 75.0,
        "default_odds_factor": 1.0,
        "default_slippage_scale": 1.0,
        "t30_odds_factor": 1.0,
        "t30_slippage_scale": 1.0,
        "t60_odds_factor": 1.0,
        "t60_slippage_scale": 1.0,
    }
    parsed: dict[str, object] | None = None
    profile_path_raw = os.getenv(_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY, "").strip()
    if profile_path_raw:
        profile_path = Path(profile_path_raw)
        if profile_path.exists():
            try:
                parsed = tomllib.loads(profile_path.read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError):
                logger.warning(
                    "runtime minute 補正係数ファイルの読込に失敗したため既定値を使用",
                    env_key=_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY,
                    path=str(profile_path),
                )
                return profile
        else:
            logger.warning(
                "runtime minute 補正係数ファイルが存在しないため既定値を使用",
                env_key=_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH_ENV_KEY,
                path=str(profile_path),
            )
            return profile
    if parsed is None:
        raw = os.getenv(_RUNTIME_MINUTE_CORRECTION_PROFILE_ENV_KEY)
        if not raw:
            return profile
        try:
            parsed = tomllib.loads(raw)
        except tomllib.TOMLDecodeError:
            logger.warning(
                "runtime minute 補正係数の TOML 解析に失敗したため既定値を使用",
                env_key=_RUNTIME_MINUTE_CORRECTION_PROFILE_ENV_KEY,
            )
            return profile
    for key, value in parsed.items():
        if not isinstance(key, str):
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            profile[key] = float(value)
    return profile


def _resolve_runtime_adjustments(
    *,
    applied_minutes_before: int | None,
    base_slippage_rate: float,
    profile: dict[str, float] | None = None,
) -> tuple[float, float, str]:
    if profile is None:
        profile = _runtime_minute_correction_profile()
    minute_bucket = "default"
    odds_factor = float(profile["default_odds_factor"])
    slippage_scale = float(profile["default_slippage_scale"])
    if applied_minutes_before is not None:
        t30_max = int(profile["t30_max_minutes"])
        t60_max = int(profile["t60_max_minutes"])
        if applied_minutes_before <= t30_max:
            minute_bucket = "t30"
            odds_factor = float(profile["t30_odds_factor"])
            slippage_scale = float(profile["t30_slippage_scale"])
        elif applied_minutes_before <= t60_max:
            minute_bucket = "t60"
            odds_factor = float(profile["t60_odds_factor"])
            slippage_scale = float(profile["t60_slippage_scale"])
    resolved_odds_factor = max(odds_factor, 0.01)
    resolved_slippage = _clip(base_slippage_rate * slippage_scale, low=0.0, high=0.99)
    return resolved_odds_factor, resolved_slippage, minute_bucket


def _resolve_odds_band(odds: float) -> str:
    if odds < 3.5:
        return "lt3_5"
    if odds < 10.0:
        return "3_5_10"
    if odds < 30.0:
        return "10_30"
    return "30_plus"


def _resolve_runtime_adjustments_for_odds(
    *,
    minute_bucket: str,
    odds: float,
    base_slippage_rate: float,
    profile: dict[str, float],
) -> tuple[float, float, str]:
    odds_band = _resolve_odds_band(max(float(odds), 0.0))
    odds_factor = float(
        profile.get(
            f"{minute_bucket}_odds_factor_band_{odds_band}",
            profile.get(f"{minute_bucket}_odds_factor", profile["default_odds_factor"]),
        )
    )
    slippage_scale = float(
        profile.get(
            f"{minute_bucket}_slippage_scale_band_{odds_band}",
            profile.get(f"{minute_bucket}_slippage_scale", profile["default_slippage_scale"]),
        )
    )
    resolved_odds_factor = max(odds_factor, 0.01)
    resolved_slippage = _clip(base_slippage_rate * slippage_scale, low=0.0, high=0.99)
    return resolved_odds_factor, resolved_slippage, odds_band


def _apply_daily_budget_limit(*, race_date: date | None, tickets: list[PredictionTicket]) -> list[PredictionTicket]:
    if not _is_limited_release_mode():
        return tickets
    if race_date is None:
        return tickets
    daily_budget_limit = max(_limited_release_per_day_budget(), 0)
    race_day = race_date.isoformat()
    with _store_lock:
        used = _daily_budget_usage_jpy.get(race_day, 0)
        remaining = max(daily_budget_limit - used, 0)
        if remaining <= 0:
            return []
        accepted: list[PredictionTicket] = []
        spending = 0
        for ticket in tickets:
            if spending + ticket.recommended_bet_unit > remaining:
                continue
            accepted.append(ticket)
            spending += ticket.recommended_bet_unit
        _daily_budget_usage_jpy[race_day] = used + spending
    return accepted


def _resolve_race_grade_code(*, detail: RaceDetail) -> str:
    grade_raw = (detail.grade or "").strip()
    if not grade_raw:
        return ""
    grade_upper = grade_raw.upper()
    if grade_upper in {"A", "B", "C", "D", "E", "F"}:
        return grade_upper
    return _GRADE_NAME_TO_CODE.get(grade_upper, _GRADE_NAME_TO_CODE.get(grade_raw, ""))


def _is_grade_special_target_for_race(*, detail: RaceDetail, params: PortfolioParams) -> bool:
    if not params.grade_special.enabled:
        return False
    targets = {x.strip().upper() for x in params.grade_special.target_grade_cds if x.strip()}
    if not targets:
        return False
    grade_code = _resolve_race_grade_code(detail=detail)
    grade_name = (detail.grade or "").strip().upper()
    return (grade_code in targets) or (grade_name in targets)


def _uses_v2_simple_budget() -> bool:
    """v2 Web UI では PRO 有効予算のみを使い重賞特例を適用しない。"""
    return True


def _should_apply_grade_special(*, strategy_mode: StrategyMode) -> bool:
    """重賞特例を予測レスポンスへ反映するか.

    単体レース最適化では ``single_race_max_bet_per_race`` と stake scaling を正とするため、
    重賞特例の倍率・cap・重賞日次枠は適用しない(対象レースかどうかの ``grade_special_target`` は従来どおり)。
    """
    return strategy_mode != "single_race_opt"


def _scale_prediction_tickets_to_cap(*, tickets: list[PredictionTicket], cap: int) -> list[PredictionTicket]:
    if not tickets:
        return []
    if cap <= 0:
        return []
    total = sum(ticket.recommended_bet_unit for ticket in tickets)
    if total <= cap:
        return tickets
    scale = cap / max(total, 1)
    scaled: list[PredictionTicket] = []
    for ticket in tickets:
        adjusted = int(ticket.recommended_bet_unit * scale)
        adjusted = int(adjusted // _BET_UNIT_JPY) * _BET_UNIT_JPY
        if adjusted < _BET_UNIT_JPY:
            continue
        scaled.append(ticket.model_copy(update={"recommended_bet_unit": adjusted}))
    return scaled


def _finalize_selected_tickets_budget(
    *,
    tickets: list[PredictionTicket],
    budget_per_race: int,
    race_id: str,
) -> list[PredictionTicket]:
    """重賞倍率等の後処理後も、1 レース予算上限を超えないよう推奨額を調整する."""
    if not tickets or budget_per_race <= 0:
        return tickets
    total = sum(ticket.recommended_bet_unit for ticket in tickets)
    if total <= budget_per_race:
        return tickets
    scaled = _scale_prediction_tickets_to_cap(tickets=tickets, cap=budget_per_race)
    logger.info(
        "レース予算上限で推奨額を調整",
        race_id=race_id,
        budget_per_race=budget_per_race,
        total_before=total,
        total_after=sum(ticket.recommended_bet_unit for ticket in scaled),
    )
    return scaled


def _build_reference_tickets(
    *,
    candidates: list[PredictionTicket],
    budget_per_race: int,
    race_id: str,
) -> list[PredictionTicket] | None:
    """EV 未達参考候補を ERI 降順で整理し、レース予算上限内に収める."""
    if not candidates:
        return None
    sorted_candidates = sorted(
        candidates,
        key=lambda x: (-x.expected_return_index, -x.confidence, x.horse_number),
    )
    if budget_per_race <= 0:
        return sorted_candidates
    selected: list[PredictionTicket] = []
    total = 0
    for ticket in sorted_candidates:
        unit = ticket.recommended_bet_unit
        if unit < _BET_UNIT_JPY:
            continue
        if total + unit > budget_per_race:
            continue
        selected.append(ticket)
        total += unit
    if not selected:
        selected = _finalize_selected_tickets_budget(
            tickets=sorted_candidates,
            budget_per_race=budget_per_race,
            race_id=race_id,
        )
    return selected or None


def _scaled_grade_special_race_cap(*, params: PortfolioParams) -> int | None:
    """PRO 有効 max_bet_per_race に合わせて重賞レース cap をスケールする."""
    from vanguard.analysis.portfolio_toml import budget_profile_base_max_bet_per_race, scale_budget_profile_cap

    max_race_grade = int(params.grade_special.max_bet_per_race_grade)
    if max_race_grade <= 0:
        return None
    return scale_budget_profile_cap(
        cap=max_race_grade,
        base_total=budget_profile_base_max_bet_per_race(),
        effective_total=max(params.max_bet_per_race, 0),
    )


def _scaled_grade_special_ticket_cap(*, params: PortfolioParams) -> int | None:
    """PRO 有効 max_bet_per_race に合わせて重賞 1 点 cap をスケールする."""
    from vanguard.analysis.portfolio_toml import budget_profile_base_max_bet_per_race, scale_budget_profile_cap

    max_ticket_grade = int(params.grade_special.max_bet_per_ticket_grade)
    if max_ticket_grade <= 0:
        return None
    return scale_budget_profile_cap(
        cap=max_ticket_grade,
        base_total=budget_profile_base_max_bet_per_race(),
        effective_total=max(params.max_bet_per_race, 0),
    )


def _resolve_live_race_budget_cap(
    *,
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    grade_special_target: bool,
    budget_override: int | None,
    single_race_budget_override: int | None = None,
    pro_race_ceiling: int | None = None,
) -> int:
    """予測で実際に使う 1 レース予算上限を解決する."""
    if strategy_mode == "single_race_opt":
        cap = resolve_single_race_budget(params=params)
    else:
        cap = max(params.max_bet_per_race, 0)
    if budget_override is not None:
        cap = min(cap, budget_override)
    if single_race_budget_override is not None and strategy_mode == "single_race_opt":
        cap = min(cap, single_race_budget_override)
    if strategy_mode == "single_race_opt" and params.single_race_cover_pass_enabled:
        cap += max(0, int(params.single_race_cover_pass_extra_budget_jpy))
    if grade_special_target and _should_apply_grade_special(strategy_mode=strategy_mode):
        scaled_grade_cap = _scaled_grade_special_race_cap(params=params)
        if scaled_grade_cap is not None:
            cap = min(cap, scaled_grade_cap)
    if pro_race_ceiling is not None:
        cap = min(cap, max(pro_race_ceiling, 0))
    return max(cap, 0)


def _apply_grade_special_bet_sizing(
    *, tickets: list[PredictionTicket], params: PortfolioParams
) -> list[PredictionTicket]:
    if not tickets:
        return []
    out = tickets
    multiplier = max(float(params.grade_special.bet_amount_multiplier), 0.0)
    if multiplier != 1.0:
        adjusted_by_multiplier: list[PredictionTicket] = []
        for ticket in out:
            adjusted = int(ticket.recommended_bet_unit * multiplier)
            adjusted = int(adjusted // _BET_UNIT_JPY) * _BET_UNIT_JPY
            if adjusted < _BET_UNIT_JPY:
                continue
            adjusted_by_multiplier.append(ticket.model_copy(update={"recommended_bet_unit": adjusted}))
        out = adjusted_by_multiplier
    if not out:
        return []

    max_ticket = _scaled_grade_special_ticket_cap(params=params)
    if max_ticket is not None and max_ticket > 0:
        capped_by_ticket: list[PredictionTicket] = []
        for ticket in out:
            adjusted = min(ticket.recommended_bet_unit, max_ticket)
            adjusted = int(adjusted // _BET_UNIT_JPY) * _BET_UNIT_JPY
            if adjusted < _BET_UNIT_JPY:
                continue
            capped_by_ticket.append(ticket.model_copy(update={"recommended_bet_unit": adjusted}))
        out = capped_by_ticket
    if not out:
        return []

    max_race = _scaled_grade_special_race_cap(params=params)
    if max_race is not None and max_race > 0:
        out = _scale_prediction_tickets_to_cap(tickets=out, cap=max_race)
    return out


def _resolve_grade_day_budget_cap(*, params: PortfolioParams) -> int:
    from vanguard.analysis.portfolio_toml import budget_profile_base_max_bet_per_day, scale_budget_profile_cap

    caps: list[int] = []
    raw_cap = int(params.grade_special.max_bet_per_day_grade)
    if raw_cap > 0:
        caps.append(
            scale_budget_profile_cap(
                cap=raw_cap,
                base_total=budget_profile_base_max_bet_per_day(),
                effective_total=max(params.max_bet_per_day, 0),
            )
        )
    ratio = float(params.grade_special.grade_budget_ratio_per_day)
    if ratio > 0:
        caps.append(max(0, int(params.max_bet_per_day * ratio)))
    if not caps:
        return 0
    return min(caps)


def _apply_grade_special_day_budget_limit(
    *,
    race_date: date | None,
    tickets: list[PredictionTicket],
    params: PortfolioParams,
) -> list[PredictionTicket]:
    if race_date is None or not tickets:
        return tickets
    day_cap = _resolve_grade_day_budget_cap(params=params)
    if day_cap <= 0:
        return tickets
    race_day = race_date.isoformat()
    with _store_lock:
        used = _grade_special_daily_budget_usage_jpy.get(race_day, 0)
        remaining = max(day_cap - used, 0)
        if remaining <= 0:
            return []
        accepted = _scale_prediction_tickets_to_cap(tickets=tickets, cap=remaining)
        spending = sum(ticket.recommended_bet_unit for ticket in accepted)
        _grade_special_daily_budget_usage_jpy[race_day] = used + spending
    return accepted


def _select_tickets_with_risk_control(
    candidates: list[PredictionTicket],
    *,
    params: PortfolioParams,
    total_budget_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
) -> list[PredictionTicket]:
    """券種重み・上限・予算で候補を選抜する(portfolio_simulator 準拠)."""
    if not candidates:
        return []
    weights = normalize_portfolio_weights(params)
    budget = params.max_bet_per_race if total_budget_override is None else total_budget_override
    max_per_type = params.max_tickets_per_race_per_type
    selected: list[PredictionTicket] = []
    for bet_type in ALL_BET_TYPES:
        type_candidates = [c for c in candidates if c.bet_type == bet_type]
        if not type_candidates:
            continue
        w = weights.get(bet_type, 0.0)
        type_cap = int(budget * w)
        if type_cap <= 0:
            continue
        effective_max = max_per_type
        if max_tickets_by_type_override:
            effective_max = min(max_per_type, max_tickets_by_type_override.get(bet_type, max_per_type))
        type_candidates.sort(key=lambda x: x.expected_return_index, reverse=True)
        spending = 0
        count = 0
        for c in type_candidates:
            if count >= effective_max:
                break
            if c.recommended_bet_unit < _BET_UNIT_JPY:
                continue
            if spending + c.recommended_bet_unit > type_cap:
                continue
            selected.append(c)
            spending += c.recommended_bet_unit
            count += 1
    return selected


def _resolve_single_race_selector_mode(
    *,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic | None = None,
) -> str:
    if pro_race_tactic in PRO_TACTIC_KEYS:
        return str(params.single_race_selector_mode)
    raw = os.getenv(_SINGLE_RACE_SELECTOR_MODE_ENV_KEY)
    if raw:
        mode = raw.strip().lower()
        if mode in {"greedy", "milp"}:
            return mode
    return str(params.single_race_selector_mode)


def _select_tickets_by_strategy_mode(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    total_budget_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
) -> tuple[list[PredictionTicket], float | None, tuple[str, ...] | None, list[PredictionTicket]]:
    if strategy_mode == "single_race_opt":
        selector_mode = _resolve_single_race_selector_mode(params=params, pro_race_tactic=pro_race_tactic)
        if pro_race_tactic in PRO_TACTIC_KEYS:
            from vanguard.analysis.bet_type_budget_caps import compute_effective_bet_type_caps_from_params
            from vanguard.analysis.tactic_race_selector import select_tactic_race_tickets

            budget_exec = resolve_single_race_budget(params=params)
            if total_budget_override is not None:
                budget_exec = min(budget_exec, max(total_budget_override, 0))
            effective_caps = compute_effective_bet_type_caps_from_params(
                params=params,
                budget_exec=budget_exec,
            )
            result = select_tactic_race_tickets(
                candidates=candidates,
                params=params,
                budget_cap_override=total_budget_override,
                max_tickets_by_type_override=max_tickets_by_type_override,
                pro_race_tactic=pro_race_tactic,
            )
            logger.info(
                "single_race_opt 監査ログ",
                tactic_profile_version="v3",
                selector_mode=selector_mode,
                bet_type_effective_caps=effective_caps,
                ticket_count=result.ticket_count,
                objective_score=result.objective_score,
                expected_profit_sum=result.expected_profit_sum,
                expected_profit_median=result.expected_profit_median,
                expected_profit_p10=result.expected_profit_p10,
                concentration_share=result.concentration_share,
                estimated_or_hit_probability=result.estimated_or_hit_probability,
                gate_passed=result.gate_passed,
                gate_reasons=list(result.gate_reasons),
                constraints={
                    "max_bet_per_race": params.single_race_max_bet_per_race,
                    "max_tickets_total": params.single_race_max_tickets_total,
                    "max_tickets_per_bet_type": params.single_race_max_tickets_per_bet_type,
                    "min_expected_return_index": params.single_race_min_expected_return_index,
                    "max_share_per_bet_type": params.single_race_max_share_per_bet_type,
                    "max_share_per_horse": params.single_race_max_share_per_horse,
                    "min_distinct_horses": params.single_race_min_distinct_horses,
                    "max_distinct_horses": params.single_race_max_distinct_horses,
                    "min_total_expected_profit_jpy": params.single_race_min_total_expected_profit_jpy,
                    "gate_min_ticket_count": params.single_race_gate_min_ticket_count,
                    "gate_min_profit_p10_jpy": params.single_race_gate_min_profit_p10_jpy,
                    "gate_max_concentration_share": params.single_race_gate_max_concentration_share,
                    "cover_pass_enabled": params.single_race_cover_pass_enabled,
                    "objective_or_hit_weight": params.single_race_objective_or_hit_weight,
                    "objective_ticket_count_weight": params.single_race_objective_ticket_count_weight,
                },
            )
            return result.tickets, result.objective_score, result.gate_reasons, result.provisional_tickets
        if selector_mode == "milp":
            result = optimize_single_race_tickets_milp(
                candidates=candidates,
                params=params,
                budget_cap_override=total_budget_override,
                max_tickets_by_type_override=max_tickets_by_type_override,
            )
        else:
            result = optimize_single_race_tickets(
                candidates=candidates,
                params=params,
                budget_cap_override=total_budget_override,
                max_tickets_by_type_override=max_tickets_by_type_override,
            )
        logger.info(
            "single_race_opt 監査ログ",
            selector_mode=selector_mode,
            ticket_count=result.ticket_count,
            objective_score=result.objective_score,
            expected_profit_sum=result.expected_profit_sum,
            expected_profit_median=result.expected_profit_median,
            expected_profit_p10=result.expected_profit_p10,
            concentration_share=result.concentration_share,
            estimated_or_hit_probability=result.estimated_or_hit_probability,
            gate_passed=result.gate_passed,
            gate_reasons=list(result.gate_reasons),
            constraints={
                "max_bet_per_race": params.single_race_max_bet_per_race,
                "max_tickets_total": params.single_race_max_tickets_total,
                "max_tickets_per_bet_type": params.single_race_max_tickets_per_bet_type,
                "min_expected_return_index": params.single_race_min_expected_return_index,
                "max_share_per_bet_type": params.single_race_max_share_per_bet_type,
                "max_share_per_horse": params.single_race_max_share_per_horse,
                "min_total_expected_profit_jpy": params.single_race_min_total_expected_profit_jpy,
                "gate_min_ticket_count": params.single_race_gate_min_ticket_count,
                "gate_min_profit_p10_jpy": params.single_race_gate_min_profit_p10_jpy,
                "gate_max_concentration_share": params.single_race_gate_max_concentration_share,
                "cover_pass_enabled": params.single_race_cover_pass_enabled,
                "cover_pass_extra_budget_jpy": params.single_race_cover_pass_extra_budget_jpy,
                "cover_eri_discount": params.single_race_cover_eri_discount,
                "cover_exacta_same_second_min_eri": params.single_race_cover_exacta_same_second_min_eri,
                "cover_exacta_same_second_min_expected_profit_jpy": (
                    params.single_race_cover_exacta_same_second_min_expected_profit_jpy
                ),
                "cover_exacta_same_second_max_extra_per_second": (
                    params.single_race_cover_exacta_same_second_max_extra_per_second
                ),
                "objective_or_hit_weight": params.single_race_objective_or_hit_weight,
            },
        )
        return result.tickets, result.objective_score, result.gate_reasons, result.provisional_tickets
    selected = select_tickets_milp_api(
        candidates,
        params=params,
        total_budget_override=total_budget_override,
        max_tickets_by_type_override=max_tickets_by_type_override,
    )
    return selected, None, None, list(selected)


def _maybe_append_single_race_cover(
    *,
    tickets: list[PredictionTicket],
    strategy_mode: StrategyMode,
    candidate_pool: list[PredictionTicket],
    ev_thresholds: dict[BetType, float],
    params: PortfolioParams,
    budget_override: int | None,
    max_tickets_override: dict[BetType, int] | None,
    race_id: str,
    pro_race_tactic: ProRaceTactic | None = None,
) -> list[PredictionTicket]:
    """単体レース最適化かつカバー通過が有効なとき、残予算で第2段を試みる."""
    if _uses_v2_pro_race_tactic(pro_race_tactic):
        return tickets
    if strategy_mode != "single_race_opt" or not tickets or not params.single_race_cover_pass_enabled:
        return tickets
    before = len(tickets)
    merged = append_single_race_cover_pass(
        primary=tickets,
        candidate_pool=candidate_pool,
        ev_thresholds=ev_thresholds,
        params=params,
        budget_cap_override=budget_override,
        max_tickets_by_type_override=max_tickets_override,
    )
    if len(merged) > before:
        logger.info(
            "single_race_opt カバー通過でチケットを追加",
            race_id=race_id,
            added=len(merged) - before,
        )
    return merged


def _apply_trial_preset_live_ticket_gate(
    *,
    tickets: list[PredictionTicket],
    detail: RaceDetail,
    pro_race_tactic: ProRaceTactic | None,
) -> list[PredictionTicket]:
    from vanguard.services.preset_trial_runtime import apply_trial_preset_ticket_gate

    return apply_trial_preset_ticket_gate(tickets, detail=detail, pro_race_tactic=pro_race_tactic)


def _apply_adopted_ticket_postprocessing(
    *,
    tickets: list[PredictionTicket],
    detail: RaceDetail,
    candidate_tickets: list[PredictionTicket],
    ev_thresholds: dict[BetType, float],
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    budget_per_race: int,
    budget_override: int | None,
    max_tickets_override: dict[BetType, int] | None,
    pro_race_tactic: ProRaceTactic | None,
    grade_special_target: bool,
) -> tuple[list[PredictionTicket], bool, str | None]:
    """採用券 (または参考エミュレーション) にカバー通過・stakes・予算上限後処理を適用する."""
    if not tickets:
        return tickets, False, None
    processed = _maybe_append_single_race_cover(
        tickets=tickets,
        strategy_mode=strategy_mode,
        candidate_pool=candidate_tickets,
        ev_thresholds=ev_thresholds,
        params=params,
        budget_override=budget_override,
        max_tickets_override=max_tickets_override,
        race_id=detail.race_id,
        pro_race_tactic=pro_race_tactic,
    )
    processed = _apply_single_race_stake_scaling(
        processed,
        strategy_mode=strategy_mode,
        params=params,
        budget_override=budget_override,
        pro_race_tactic=pro_race_tactic,
        race_id=detail.race_id,
    )
    grade_special_applied = False
    grade_special_reason: str | None = None
    if grade_special_target and _should_apply_grade_special(strategy_mode=strategy_mode):
        pre_special_total = sum(ticket.recommended_bet_unit for ticket in processed)
        processed = _apply_grade_special_bet_sizing(tickets=processed, params=params)
        if processed:
            grade_special_applied = True
            grade_special_reason = "grade_special_bet_sizing"
        pre_day_limit_total = sum(ticket.recommended_bet_unit for ticket in processed)
        processed = _apply_grade_special_day_budget_limit(
            race_date=detail.race_date,
            tickets=processed,
            params=params,
        )
        post_day_limit_total = sum(ticket.recommended_bet_unit for ticket in processed)
        if pre_day_limit_total > 0 and post_day_limit_total <= 0:
            grade_special_reason = "grade_special_day_budget_exhausted"
        elif 0 < post_day_limit_total < pre_day_limit_total:
            grade_special_reason = "grade_special_day_budget_scaled"
        elif pre_special_total > 0 and post_day_limit_total <= 0:
            grade_special_reason = "grade_special_bet_sizing_scaled_to_zero"
    processed = _apply_daily_budget_limit(race_date=detail.race_date, tickets=processed)
    finalize_budget = _resolve_finalize_budget_per_race(
        params=params,
        strategy_mode=strategy_mode,
        budget_per_race=budget_per_race,
        budget_override=budget_override,
        pro_race_tactic=pro_race_tactic,
    )
    finalized = _finalize_selected_tickets_budget(
        tickets=processed,
        budget_per_race=finalize_budget,
        race_id=detail.race_id,
    )
    return finalized, grade_special_applied, grade_special_reason


def _resolve_no_bet_reference_tickets(
    *,
    candidate_tickets: list[PredictionTicket],
    provisional_tickets: list[PredictionTicket],
    strategy_mode: StrategyMode,
    show_wide_enabled: bool,
    ev_thresholds: dict[BetType, float],
    budget_per_race: int,
    race_id: str,
    detail: RaceDetail,
    params: PortfolioParams,
    budget_override: int | None,
    max_tickets_override: dict[BetType, int] | None,
    pro_race_tactic: ProRaceTactic | None,
    grade_special_target: bool,
) -> list[PredictionTicket] | None:
    """見送り時参考候補。採用券と同じ選抜結果 (provisional) に後処理を適用する."""
    if provisional_tickets:
        emulated, _, _ = _apply_adopted_ticket_postprocessing(
            tickets=list(provisional_tickets),
            detail=detail,
            candidate_tickets=candidate_tickets,
            ev_thresholds=ev_thresholds,
            params=params,
            strategy_mode=strategy_mode,
            budget_per_race=budget_per_race,
            budget_override=budget_override,
            max_tickets_override=max_tickets_override,
            pro_race_tactic=pro_race_tactic,
            grade_special_target=grade_special_target,
        )
        if emulated:
            return emulated
        return _build_reference_tickets(
            candidates=provisional_tickets,
            budget_per_race=budget_per_race,
            race_id=race_id,
        )
    return _build_reference_tickets(
        candidates=_fallback_reference_candidate_pool(
            candidate_tickets=candidate_tickets,
            show_wide_enabled=show_wide_enabled,
            ev_thresholds=ev_thresholds,
        ),
        budget_per_race=budget_per_race,
        race_id=race_id,
    )


def _fallback_reference_candidate_pool(
    *,
    candidate_tickets: list[PredictionTicket],
    show_wide_enabled: bool,
    ev_thresholds: dict[BetType, float],
) -> list[PredictionTicket]:
    """選抜器が空を返したときの参考候補プール (EV 達成候補を ERI 降順で統合)."""
    filtered = candidate_tickets if show_wide_enabled else [x for x in candidate_tickets if x.bet_type == "win"]
    executable_candidates = [x for x in filtered if x.expected_return_index >= ev_thresholds[x.bet_type]]
    reference_candidates = [x for x in filtered if x.expected_return_index < ev_thresholds[x.bet_type]]
    if executable_candidates:
        seen = {(t.horse_number, t.bet_type) for t in reference_candidates}
        merged = list(reference_candidates)
        for ticket in executable_candidates:
            key = (ticket.horse_number, ticket.bet_type)
            if key not in seen:
                merged.append(ticket)
                seen.add(key)
        return sorted(
            merged,
            key=lambda x: (-x.expected_return_index, -x.confidence, x.horse_number),
        )
    if reference_candidates:
        return reference_candidates
    if not filtered:
        return []
    return sorted(
        filtered,
        key=lambda x: (-x.expected_return_index, -x.confidence, x.horse_number),
    )


def _build_ticket_candidates(
    *,
    race_id: str,
    runners: Sequence[tuple[int, str, float, float, float | None]],
    reason_suffix: str,
    params: PortfolioParams,
    runtime_odds_factor: float = 1.0,
    runtime_slippage_rate: float | None = None,
    runtime_minute_bucket: str = "default",
    runtime_correction_profile: dict[str, float] | None = None,
    bracket_by_horse: dict[int, int] | None = None,
    max_single_runners: int | None = 5,
    max_pair_runners: int | None = None,
    meta_weight_by_horse: dict[int, float] | None = None,
) -> list[PredictionTicket]:
    """券種別EVに基づいて候補チケット群を組み立てる(portfolio_simulator 準拠).

    runners は (horse_number, horse_name, win_probability, win_odds, popularity) のタプルリストである。
    max_single_runners が None のときは全出走馬を単勝・複勝候補に使う (分析プール用)。
    max_pair_runners が None のときは wide_pair_topk / quinella_pair_topk に従う。
    """
    if not runners:
        return []

    effective_odds_factor = max(float(runtime_odds_factor), 0.01)
    effective_slippage_rate = (
        _clip(float(runtime_slippage_rate), low=0.0, high=0.99)
        if runtime_slippage_rate is not None
        else _clip(float(params.odds_slippage_rate), low=0.0, high=0.99)
    )
    correction_profile = runtime_correction_profile

    def resolve_runtime_for_odds(odds_raw: float) -> tuple[float, float]:
        if correction_profile is None:
            return effective_odds_factor, effective_slippage_rate
        odds_factor, slippage_rate, _band = _resolve_runtime_adjustments_for_odds(
            minute_bucket=runtime_minute_bucket,
            odds=odds_raw,
            base_slippage_rate=params.odds_slippage_rate,
            profile=correction_profile,
        )
        return odds_factor, slippage_rate

    candidates: list[PredictionTicket] = []
    sorted_runners = sorted(runners, key=lambda x: x[2], reverse=True)

    def _selection_weight_for_horses(*horse_numbers: int) -> float | None:
        if not meta_weight_by_horse:
            return None
        weights = [meta_weight_by_horse[h] for h in horse_numbers if h in meta_weight_by_horse]
        if not weights:
            return None
        return max(weights)

    top_for_single = sorted_runners if max_single_runners is None else sorted_runners[:max_single_runners]
    default_pair_topk = max(params.wide_pair_topk, params.quinella_pair_topk)
    pair_topk = max_pair_runners if max_pair_runners is not None else default_pair_topk
    top_for_pair = sorted_runners[:pair_topk]

    def append_candidate(
        *,
        bet_type: BetType,
        horse_number: int,
        horse_name: str,
        confidence: float,
        expected_return_index: float,
        odds_adj: float,
        reason: str,
        p_hit: float | None = None,
        horse_number_2: int | None = None,
        horse_name_2: str | None = None,
        horse_number_3: int | None = None,
        horse_name_3: str | None = None,
        selection_weight: float | None = None,
    ) -> None:
        if selection_weight is None:
            involved = [horse_number]
            if horse_number_2 is not None and horse_number_2 > 0:
                involved.append(horse_number_2)
            if horse_number_3 is not None and horse_number_3 > 0:
                involved.append(horse_number_3)
            selection_weight = _selection_weight_for_horses(*involved)
        bet_unit = _resolve_recommended_bet_unit(odds_adj, params=params, p_hit=p_hit, bet_type=bet_type)
        if bet_unit is None:
            return
        candidates.append(
            PredictionTicket(
                race_id=race_id,
                horse_number=horse_number,
                horse_name=horse_name,
                horse_number_2=horse_number_2,
                horse_name_2=horse_name_2,
                horse_number_3=horse_number_3,
                horse_name_3=horse_name_3,
                bet_type=bet_type,
                confidence=round(_clip(confidence, low=0.0, high=1.0), 4),
                expected_return_index=round(expected_return_index, 4),
                recommended_bet_unit=bet_unit,
                reason=reason,
                selection_weight=selection_weight,
            )
        )

    for horse_number, horse_name, win_probability, win_odds, _pop in top_for_single:
        single_odds_factor, single_slippage_rate = resolve_runtime_for_odds(win_odds)
        corrected_win_odds = win_odds * single_odds_factor
        if params.min_odds_win <= corrected_win_odds <= params.max_odds_win:
            odds_adj = corrected_win_odds * (1.0 - single_slippage_rate)
            eri = win_probability * odds_adj
            append_candidate(
                bet_type="win",
                horse_number=horse_number,
                horse_name=horse_name,
                confidence=win_probability,
                expected_return_index=eri,
                odds_adj=odds_adj,
                p_hit=win_probability,
                reason=f"単勝EV={eri:.3f}(勝率x調整後オッズ)/{reason_suffix}",
            )

        show_odds_raw = _estimate_show_odds(win_odds, params=params) * single_odds_factor
        if params.min_odds_show <= show_odds_raw <= params.max_odds_show:
            show_probability = _estimate_show_probability(win_probability, params=params)
            show_odds_adj = show_odds_raw * (1.0 - single_slippage_rate)
            show_eri = show_probability * show_odds_adj
            append_candidate(
                bet_type="show",
                horse_number=horse_number,
                horse_name=horse_name,
                confidence=show_probability,
                expected_return_index=show_eri,
                odds_adj=show_odds_adj,
                p_hit=show_probability,
                reason=f"複勝EV={show_eri:.3f}(推定複勝確率x調整後オッズ)/{reason_suffix}",
            )

    for (hn_1, name_1, wp_1, odds_1, pop_1), (hn_2, name_2, wp_2, odds_2, pop_2) in combinations(top_for_pair, 2):
        wide_odds_base = _wide_odds_raw_estimate(odds_1, odds_2, params=params)
        if params.wide_min_odds_exclude_enabled:
            if wide_odds_base < params.min_odds_wide or wide_odds_base > params.max_odds_wide:
                continue
            wide_odds_raw_pre = wide_odds_base
        else:
            wide_odds_raw_pre = _estimate_wide_odds(odds_1, odds_2, params=params)
        wide_odds_factor, wide_slippage_rate = resolve_runtime_for_odds(wide_odds_raw_pre)
        wide_odds_raw = wide_odds_raw_pre * wide_odds_factor
        if not params.wide_min_odds_exclude_enabled and wide_odds_raw > params.max_odds_wide:
            continue
        show_p_1 = _estimate_show_probability(wp_1, params=params)
        show_p_2 = _estimate_show_probability(wp_2, params=params)
        wide_probability = _estimate_wide_pair_probability(
            show_p_1,
            show_p_2,
            params=params,
            popularity_1=pop_1,
            popularity_2=pop_2,
        )
        wide_odds_adj = wide_odds_raw * (1.0 - wide_slippage_rate)
        wide_eri = _apply_wide_conservative_ev_penalties(
            wide_probability * wide_odds_adj,
            params=params,
            wide_odds_raw=wide_odds_raw,
            popularity_1=pop_1,
            popularity_2=pop_2,
        )
        pair_label = f"{hn_1}-{hn_2}"
        append_candidate(
            bet_type="wide",
            horse_number=hn_1,
            horse_name=name_1,
            horse_number_2=hn_2,
            horse_name_2=name_2,
            confidence=wide_probability,
            expected_return_index=wide_eri,
            odds_adj=wide_odds_adj,
            p_hit=wide_probability,
            reason=f"ワイド{pair_label} EV={wide_eri:.3f}(推定ペア確率x調整後オッズ)/{reason_suffix}",
        )

    quinella_pair_limit = params.quinella_pair_topk if max_pair_runners is None else pair_topk
    for (hn_1, name_1, wp_1, odds_1, _pop_1), (hn_2, name_2, wp_2, odds_2, _pop_2) in combinations(
        top_for_pair[:quinella_pair_limit], 2
    ):
        pair_label = f"{hn_1}-{hn_2}"

        quinella_odds_raw_pre = _estimate_quinella_odds(odds_1, odds_2, params=params)
        quinella_odds_factor, quinella_slippage_rate = resolve_runtime_for_odds(quinella_odds_raw_pre)
        quinella_odds_raw = quinella_odds_raw_pre * quinella_odds_factor
        if params.min_odds_quinella <= quinella_odds_raw <= params.max_odds_quinella:
            quinella_probability = _estimate_quinella_pair_probability(wp_1, wp_2, params=params)
            quinella_odds_adj = quinella_odds_raw * (1.0 - quinella_slippage_rate)
            quinella_eri = quinella_probability * quinella_odds_adj
            append_candidate(
                bet_type="quinella",
                horse_number=hn_1,
                horse_name=name_1,
                horse_number_2=hn_2,
                horse_name_2=name_2,
                confidence=quinella_probability,
                expected_return_index=quinella_eri,
                odds_adj=quinella_odds_adj,
                p_hit=quinella_probability,
                reason=f"馬連{pair_label} EV={quinella_eri:.3f}(推定ペア確率x調整後オッズ)/{reason_suffix}",
            )

        exacta_odds_raw_pre = _estimate_exacta_odds(odds_1, odds_2, params=params)
        exacta_odds_factor, exacta_slippage_rate = resolve_runtime_for_odds(exacta_odds_raw_pre)
        exacta_odds_raw = exacta_odds_raw_pre * exacta_odds_factor
        if params.min_odds_exacta <= exacta_odds_raw <= params.max_odds_exacta:
            exacta_probability = _estimate_exacta_pair_probability(wp_1, wp_2, params=params)
            exacta_odds_adj = exacta_odds_raw * (1.0 - exacta_slippage_rate)
            exacta_eri = exacta_probability * exacta_odds_adj
            append_candidate(
                bet_type="exacta",
                horse_number=hn_1,
                horse_name=name_1,
                horse_number_2=hn_2,
                horse_name_2=name_2,
                confidence=exacta_probability,
                expected_return_index=exacta_eri,
                odds_adj=exacta_odds_adj,
                p_hit=exacta_probability,
                reason=f"馬単{hn_1}->{hn_2} EV={exacta_eri:.3f}(推定順序確率x調整後オッズ)/{reason_suffix}",
            )

    if bracket_by_horse and params.w_frame_quinella > 0:
        bracket_reps: dict[int, tuple[int, str, float, float, float | None]] = {}
        for horse_number, horse_name, win_probability, win_odds, popularity in sorted_runners:
            bracket = bracket_by_horse.get(horse_number)
            if bracket is None or bracket <= 0:
                continue
            current = bracket_reps.get(bracket)
            if current is None or win_probability > current[2]:
                bracket_reps[bracket] = (horse_number, horse_name, win_probability, win_odds, popularity)
        frame_topk = max(2, int(params.frame_quinella_pair_topk))
        frame_reps = sorted(bracket_reps.values(), key=lambda item: item[2], reverse=True)[:frame_topk]
        for left, right in combinations(frame_reps, 2):
            b_lo_h, _b_lo_name, wp_lo, odds_lo, _ = left
            b_hi_h, _b_hi_name, wp_hi, odds_hi, _ = right
            bracket_lo = bracket_by_horse[b_lo_h]
            bracket_hi = bracket_by_horse[b_hi_h]
            if bracket_lo == bracket_hi:
                continue
            b_lo, b_hi = (bracket_lo, bracket_hi) if bracket_lo < bracket_hi else (bracket_hi, bracket_lo)
            fq_odds_raw_pre = _estimate_quinella_odds(odds_lo, odds_hi, params=params)
            fq_odds_factor, fq_slippage_rate = resolve_runtime_for_odds(fq_odds_raw_pre)
            fq_odds_raw = fq_odds_raw_pre * fq_odds_factor
            if not (params.min_odds_frame_quinella <= fq_odds_raw <= params.max_odds_frame_quinella):
                continue
            fq_probability = _estimate_quinella_pair_probability(wp_lo, wp_hi, params=params)
            fq_odds_adj = fq_odds_raw * (1.0 - fq_slippage_rate)
            fq_eri = fq_probability * fq_odds_adj
            append_candidate(
                bet_type="frame_quinella",
                horse_number=b_lo,
                horse_name=f"枠{b_lo}",
                horse_number_2=b_hi,
                horse_name_2=f"枠{b_hi}",
                confidence=fq_probability,
                expected_return_index=fq_eri,
                odds_adj=fq_odds_adj,
                p_hit=fq_probability,
                reason=f"枠連{b_lo}-{b_hi} EV={fq_eri:.3f}(推定ペア確率x調整後オッズ)/{reason_suffix}",
            )

    trio_topk = max(int(params.trio_topk), int(params.trifecta_topk), 3)
    top_for_trio = sorted_runners[:trio_topk]
    if len(top_for_trio) >= 3 and (params.w_trio > 0 or params.w_trifecta > 0):
        if params.w_trio > 0:
            for left, middle, right in combinations(top_for_trio, 3):
                hn_1, name_1, wp_1, odds_1, _ = left
                hn_2, name_2, wp_2, odds_2, _ = middle
                hn_3, name_3, wp_3, odds_3, _ = right
                trio_odds_raw_pre = _estimate_trio_odds(odds_1, odds_2, odds_3, params=params)
                trio_odds_factor, _trio_slippage_rate = resolve_runtime_for_odds(trio_odds_raw_pre)
                trio_odds_raw = trio_odds_raw_pre * trio_odds_factor
                if trio_odds_raw > params.max_odds_trio:
                    continue
                trio_probability = _estimate_trio_probability(wp_1, wp_2, wp_3, params=params)
                trio_slippage = _clip(float(params.odds_slippage_rate_trio), low=0.0, high=0.99)
                trio_odds_adj = trio_odds_raw * (1.0 - trio_slippage)
                trio_eri = trio_probability * trio_odds_adj
                label = "-".join(str(n) for n in sorted((hn_1, hn_2, hn_3)))
                append_candidate(
                    bet_type="trio",
                    horse_number=hn_1,
                    horse_name=name_1,
                    horse_number_2=hn_2,
                    horse_name_2=name_2,
                    horse_number_3=hn_3,
                    horse_name_3=name_3,
                    confidence=trio_probability,
                    expected_return_index=trio_eri,
                    odds_adj=trio_odds_adj,
                    p_hit=trio_probability,
                    reason=f"三連複{label} EV={trio_eri:.3f}(推定3頭確率x調整後オッズ)/{reason_suffix}",
                )

        if params.w_trifecta > 0:
            for first, second, third in permutations(top_for_trio, 3):
                hn_1, name_1, wp_1, odds_1, _ = first
                hn_2, name_2, wp_2, odds_2, _ = second
                hn_3, name_3, wp_3, odds_3, _ = third
                trifecta_odds_raw_pre = _estimate_trifecta_odds(odds_1, odds_2, odds_3, params=params)
                trifecta_odds_factor, _ = resolve_runtime_for_odds(trifecta_odds_raw_pre)
                trifecta_odds_raw = trifecta_odds_raw_pre * trifecta_odds_factor
                if trifecta_odds_raw > params.max_odds_trifecta:
                    continue
                trifecta_probability = _estimate_trifecta_probability(wp_1, wp_2, wp_3, params=params)
                trifecta_slippage = _clip(float(params.odds_slippage_rate_trifecta), low=0.0, high=0.99)
                trifecta_odds_adj = trifecta_odds_raw * (1.0 - trifecta_slippage)
                trifecta_eri = trifecta_probability * trifecta_odds_adj
                append_candidate(
                    bet_type="trifecta",
                    horse_number=hn_1,
                    horse_name=name_1,
                    horse_number_2=hn_2,
                    horse_name_2=name_2,
                    horse_number_3=hn_3,
                    horse_name_3=name_3,
                    confidence=trifecta_probability,
                    expected_return_index=trifecta_eri,
                    odds_adj=trifecta_odds_adj,
                    p_hit=trifecta_probability,
                    reason=(
                        f"三連単{hn_1}->{hn_2}->{hn_3} EV={trifecta_eri:.3f}(推定順序確率x調整後オッズ)/{reason_suffix}"
                    ),
                )

    return candidates


def _scoped_bet_types_for_no_bet_maps(
    executable_candidates: list[PredictionTicket],
) -> tuple[BetType, ...] | None:
    """EV 閾値を満たす候補が存在する券種 (表示順). 無ければ None."""
    present = {candidate.bet_type for candidate in executable_candidates}
    if not present:
        return None
    return tuple(bet_type for bet_type in ALL_BET_TYPES if bet_type in present)


def _pipeline_use_deploy_proba_enabled() -> bool:
    """DL-C1: deploy 列をパイプライン候補の Stage1 正本とするか."""
    raw = os.getenv(_PIPELINE_USE_DEPLOY_PROBA_ENV_KEY, "1")
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def read_pipeline_predictions_csv(
    csv_path: Path,
    *,
    merge_sibling_deploy: bool = False,
) -> pd.DataFrame | None:
    """パイプライン予測 CSV を読み込む.

    ``merge_sibling_deploy=True`` のとき同一 Run 配下の deploy CSV から列を取り込む。
    監査で OOF 基準を測る場合は False のままにすること。
    """
    if not csv_path.is_file():
        logger.warning("パイプライン予測CSVが存在しない", path=str(csv_path))
        return None

    header_cols = pd.read_csv(csv_path, nrows=0).columns.tolist()
    missing = [col for col in _PIPELINE_REQUIRED_COLUMNS if col not in header_cols]
    if missing:
        logger.warning("パイプライン予測CSVの必須列が不足", path=str(csv_path), missing_columns=missing)
        return None

    optional_cols = [DEPLOY_PROBA_COLUMN] if DEPLOY_PROBA_COLUMN in header_cols else []
    loaded = pd.read_csv(csv_path, usecols=[*_PIPELINE_REQUIRED_COLUMNS, *optional_cols])
    loaded["race_id"] = loaded["race_id"].astype(str)
    if merge_sibling_deploy:
        return attach_deploy_column_from_sibling(loaded, csv_path)
    return loaded


def pipeline_win_probabilities_from_dataset(
    dataset: pd.DataFrame,
    race_id: str,
    *,
    prefer_deploy: bool,
) -> dict[int, float]:
    """データセットからレースの周辺勝率 dict を構築する."""
    race_rows = dataset[dataset["race_id"] == str(race_id)].copy()
    if race_rows.empty:
        return {}

    race_rows = race_rows.dropna(subset=["horse_number", "pred_proba"])
    if race_rows.empty:
        return {}

    race_rows["horse_number"] = race_rows["horse_number"].astype(int)
    if "odds_t30" in race_rows.columns:
        race_rows = race_rows[race_rows["odds_t30"].astype(float) > 0]
        if race_rows.empty:
            return {}

    scores = pipeline_stage1_scores_for_race_rows(race_rows, prefer_deploy=prefer_deploy)
    race_rows = race_rows.assign(stage1_score=scores).dropna(subset=["stage1_score"])
    if race_rows.empty:
        return {}

    total_pred = float(race_rows["stage1_score"].sum())
    if total_pred <= 0:
        return {}

    return {int(row.horse_number): float(row.stage1_score) / total_pred for row in race_rows.itertuples(index=False)}


def resolve_pipeline_predictions_csv_path(
    *,
    explicit_path: Path | None,
    meta_run_name: str,
    meta_model_root: Path,
) -> Path | None:
    """パイプライン用 predictions_meta.csv のパスを解決する.

    explicit_path が存在すればそれを優先する。未指定または欠損時は
    ``meta_model_root / <meta_run_name>`` 配下の ``predictions_meta.csv`` のうち
    mtime が最新のものを採用する (主レーンと shadow の Run が混在しても shadow に取られない)。

    meta_run_name が空のときのみ meta_model_root 全体を探索する (後方互換・開発用)。
    """
    if explicit_path is not None:
        if explicit_path.exists():
            return explicit_path
        logger.warning("指定されたパイプライン予測CSVが存在しない", path=str(explicit_path))

    scoped = meta_run_name.strip()
    if scoped:
        sub_root = meta_model_root / scoped
        if sub_root.is_dir():
            scoped_candidates = sorted(
                sub_root.glob("**/predictions_meta.csv"),
                key=lambda p: p.stat().st_mtime_ns,
            )
            if scoped_candidates:
                return scoped_candidates[-1]
        logger.warning(
            "主レーン run 配下に predictions_meta.csv が見つからない",
            meta_run_name=scoped,
            sub_root=str(sub_root),
        )

    legacy_candidates = sorted(
        meta_model_root.glob("**/predictions_meta.csv"),
        key=lambda p: p.stat().st_mtime_ns,
    )
    if not legacy_candidates:
        return None
    if scoped:
        logger.warning(
            "主レーン限定探索でヒットしなかったため meta_model 全体から最新を採用",
            picked=str(legacy_candidates[-1]),
        )
    return legacy_candidates[-1]


def _resolve_pipeline_predictions_path() -> Path | None:
    from vanguard.config import settings_api

    return resolve_pipeline_predictions_csv_path(
        explicit_path=settings_api.pipeline_predictions_path,
        meta_run_name=settings_api.pipeline_predictions_meta_run_name,
        meta_model_root=Path("artifacts/meta_model"),
    )


def _load_pipeline_predictions() -> pd.DataFrame | None:
    global _pipeline_predictions_cache
    global _pipeline_predictions_cache_mtime_ns
    global _pipeline_predictions_cache_path

    csv_path = _resolve_pipeline_predictions_path()
    if csv_path is None:
        return None

    current_mtime_ns = csv_path.stat().st_mtime_ns
    if (
        _pipeline_predictions_cache is not None
        and _pipeline_predictions_cache_path == csv_path
        and _pipeline_predictions_cache_mtime_ns == current_mtime_ns
    ):
        return _pipeline_predictions_cache

    loaded = read_pipeline_predictions_csv(csv_path, merge_sibling_deploy=True)
    if loaded is None:
        return None

    _pipeline_predictions_cache = loaded
    _pipeline_predictions_cache_path = csv_path
    _pipeline_predictions_cache_mtime_ns = current_mtime_ns
    logger.info("パイプライン予測CSVを読み込み", path=str(csv_path), rows=len(loaded))
    return loaded


def _build_pipeline_candidates(
    detail: RaceDetail,
    *,
    params: PortfolioParams,
    runtime_odds_factor: float = 1.0,
    runtime_slippage_rate: float | None = None,
    runtime_minute_bucket: str = "default",
    runtime_correction_profile: dict[str, float] | None = None,
) -> tuple[list[PredictionTicket], Path | None]:
    dataset = _load_pipeline_predictions()
    if dataset is None:
        return [], None

    race_id = detail.race_id
    name_by_horse_number = {entry.horse_number: entry.horse_name for entry in detail.entries}
    pop_by_horse_number: dict[int, float | None] = {
        entry.horse_number: float(entry.popularity) if entry.popularity is not None else None
        for entry in detail.entries
    }
    race_rows = dataset[dataset["race_id"] == str(race_id)].copy()
    if race_rows.empty:
        return [], None

    race_rows = race_rows.dropna(subset=["horse_number", "pred_proba", "odds_t30"])
    if race_rows.empty:
        return [], None

    race_rows["horse_number"] = race_rows["horse_number"].astype(int)
    race_rows["odds_t30"] = race_rows["odds_t30"].astype(float)
    race_rows = race_rows[race_rows["odds_t30"] > 0]
    if race_rows.empty:
        return [], None

    prefer_deploy = _pipeline_use_deploy_proba_enabled()
    race_rows["stage1_score"] = pipeline_stage1_scores_for_race_rows(race_rows, prefer_deploy=prefer_deploy)
    race_rows = race_rows.dropna(subset=["stage1_score"])
    if race_rows.empty:
        return [], None

    live_odds_by_horse: dict[int, float] = {
        int(entry.horse_number): float(entry.odds)
        for entry in detail.entries
        if entry.odds is not None and entry.odds > 0
    }

    total_pred = float(race_rows["stage1_score"].sum())
    if total_pred <= 0:
        return [], _pipeline_predictions_cache_path

    race_rows["win_probability"] = race_rows["stage1_score"] / total_pred
    reason_suffix = (
        "predictions_meta_deploy 由来"
        if prefer_deploy and DEPLOY_PROBA_COLUMN in dataset.columns
        else "predictions_meta.csv由来"
    )
    race_rows = race_rows.sort_values(["win_probability", "horse_number"], ascending=[False, True]).head(10)
    runners: list[tuple[int, str, float, float, float | None]] = []
    for row in race_rows.itertuples(index=False):
        horse_number = int(row.horse_number)
        pipeline_odds = float(row.odds_t30)
        odds = live_odds_by_horse.get(horse_number, pipeline_odds)
        if odds <= 0:
            continue
        runners.append(
            (
                horse_number,
                name_by_horse_number.get(horse_number, f"{horse_number}番"),
                float(row.win_probability),
                odds,
                pop_by_horse_number.get(horse_number),
            )
        )

    candidates = _build_ticket_candidates(
        race_id=str(race_id),
        runners=runners,
        reason_suffix=reason_suffix,
        params=params,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
    )
    return candidates, _pipeline_predictions_cache_path


def refresh_race_data(*, race_id: str) -> RefreshRaceResponse:
    """対象レースの最新データを再同期した結果を返す."""
    logger.info("データ再同期を開始", race_id=race_id)
    detail = get_race_detail(race_id)
    if detail is None:
        msg = f"レースが見つからない: {race_id}"
        raise ValueError(msg)

    snapshot_at = detail.db_data_timestamp.isoformat() if detail.db_data_timestamp is not None else _now_iso()
    updated_fields = _infer_updated_fields(detail)
    response = RefreshRaceResponse(
        race_id=race_id,
        refresh_status="success",
        data_version=_build_data_version(race_id=race_id, snapshot_at=snapshot_at),
        snapshot_at=snapshot_at,
        updated_fields=updated_fields,
        warnings=[],
    )
    logger.info("最新データ再同期を完了", race_id=race_id, updated_fields=len(updated_fields))
    return response


def _attach_session_metadata(
    payload: PredictionResultPayload,
    *,
    pro_race_tactic: ProRaceTactic | None,
) -> PredictionResultPayload:
    """PredictionResultPayload に session コンテキストを付与する."""
    tactic_profile_version = None
    if is_pro_tactic_profile_key(pro_race_tactic):
        tactic_profile_version = "v3"
    return payload.model_copy(
        update={
            "session_mode": "pro",
            "play_session_id": None,
            "pro_race_tactic": pro_race_tactic,
            "play_race_stance": None,
            "tactic_profile_version": tactic_profile_version,
        }
    )


def _payload_to_latest_response(payload: PredictionResultPayload) -> LatestPredictionResponse:
    """PredictionResultPayload から LatestPredictionResponse を構築する."""
    return LatestPredictionResponse(
        race_id=payload.race_id,
        prediction_version=payload.prediction_version,
        generated_at=payload.generated_at,
        data_version=payload.data_version,
        snapshot_at=payload.snapshot_at,
        fallback_used=payload.fallback_used,
        realtime_ml_diagnostics=normalize_realtime_ml_diagnostics(payload.realtime_ml_diagnostics),
        computed_minutes_before=payload.computed_minutes_before,
        applied_minutes_before=payload.applied_minutes_before,
        decision=payload.decision,
        no_bet_reason_code=payload.no_bet_reason_code,
        no_bet_reason_label=payload.no_bet_reason_label,
        no_bet_next_action=payload.no_bet_next_action,
        no_bet_reason_code_by_bet_type=payload.no_bet_reason_code_by_bet_type,
        no_bet_reason_label_by_bet_type=payload.no_bet_reason_label_by_bet_type,
        no_bet_next_action_by_bet_type=payload.no_bet_next_action_by_bet_type,
        no_bet_status_by_bet_type=payload.no_bet_status_by_bet_type,
        no_bet_reason=payload.no_bet_reason,
        tickets=payload.tickets,
        reference_tickets=payload.reference_tickets,
        strategy_summary=payload.strategy_summary,
        bet_recommendation_score=payload.bet_recommendation_score,
        bet_recommendation_stars=payload.bet_recommendation_stars,
        prediction_confidence_score=payload.prediction_confidence_score,
        prediction_confidence_stars=payload.prediction_confidence_stars,
        single_race_preset=payload.single_race_preset,
        single_race_applied_options=payload.single_race_applied_options,
        session_mode=payload.session_mode,
        play_session_id=payload.play_session_id,
        pro_race_tactic=payload.pro_race_tactic,
        play_race_stance=payload.play_race_stance,
        tactic_profile_version=payload.tactic_profile_version,
        prediction_source=payload.prediction_source,
        entry_marks=payload.entry_marks,
        mark_basis=payload.mark_basis,
        entry_metrics_by_horse=payload.entry_metrics_by_horse,
        entry_snapshot=payload.entry_snapshot,
    )


def _pipeline_win_probabilities_by_horse(detail: RaceDetail) -> dict[int, float] | None:
    """パイプライン CSV からレース全出走馬の周辺勝率を返す."""
    dataset = _load_pipeline_predictions()
    if dataset is None:
        return None

    race_rows = dataset[dataset["race_id"] == str(detail.race_id)].copy()
    if race_rows.empty:
        return None

    race_rows = race_rows.dropna(subset=["horse_number", "pred_proba", "odds_t30"])
    if race_rows.empty:
        return None

    race_rows["horse_number"] = race_rows["horse_number"].astype(int)
    race_rows = race_rows[race_rows["odds_t30"].astype(float) > 0]
    if race_rows.empty:
        return None

    prefer_deploy = weekly_use_deploy_proba_enabled()
    scores = pipeline_stage1_scores_for_race_rows(race_rows, prefer_deploy=prefer_deploy)
    race_rows = race_rows.assign(stage1_score=scores).dropna(subset=["stage1_score"])
    if race_rows.empty:
        return None

    total_pred = float(race_rows["stage1_score"].sum())
    if total_pred <= 0:
        return None

    return {int(row.horse_number): float(row.stage1_score) / total_pred for row in race_rows.itertuples(index=False)}


def _resolve_portfolio_gate_win_probs(
    *,
    detail: RaceDetail,
    bet_rating_win_probs: dict[int, float] | None,
    source_path: Path | None,
) -> dict[int, float] | None:
    """portfolio ゲート用 pred_proba。オッズ暗黙確率は batch sim 相当にならないため使わない。"""
    if bet_rating_win_probs:
        return bet_rating_win_probs
    if source_path is not None:
        return _pipeline_win_probabilities_by_horse(detail)
    return None


def _resolve_portfolio_gate_feature_missing_rate(
    *,
    race_id: str,
    feature_missing_rate: float | None,
    realtime_ml_diagnostics: RealtimeMlDiagnostics,
) -> float | None:
    """ML 推論成功時のみ特徴量欠損率ゲートを評価する。"""
    if feature_missing_rate is not None:
        return feature_missing_rate
    if realtime_ml_diagnostics.attempted and is_realtime_ml_inference_success(realtime_ml_diagnostics):
        return compute_race_feature_missing_rate(race_id)
    return None


def _resolve_no_bet_strategy_name(*, source_path: Path | None, fallback_used: bool) -> str:
    if source_path is None:
        return "portfolio_opt_realtime"
    if fallback_used:
        return "portfolio_opt_fallback"
    return "portfolio_opt_pipeline"


class _NoBetAnalysisBundle(NamedTuple):
    executable_candidates: list[PredictionTicket]
    reference_candidates: list[PredictionTicket]
    entry_marks: dict[int, EntryMarkKind] | None
    reference_tickets: list[PredictionTicket] | None
    mark_basis: MarkBasis


def _build_no_bet_analysis_from_candidates(
    *,
    candidate_tickets: list[PredictionTicket],
    show_wide_enabled: bool,
    ev_thresholds: dict[BetType, float],
    budget_per_race: int,
    race_id: str,
    include_executable_in_reference: bool = False,
) -> _NoBetAnalysisBundle:
    """見送り時に参考候補・印を組み立てる."""
    filtered = candidate_tickets if show_wide_enabled else [x for x in candidate_tickets if x.bet_type == "win"]
    executable_candidates = [x for x in filtered if x.expected_return_index >= ev_thresholds[x.bet_type]]
    reference_candidates = [x for x in filtered if x.expected_return_index < ev_thresholds[x.bet_type]]
    if include_executable_in_reference and executable_candidates:
        seen = {(t.horse_number, t.bet_type) for t in reference_candidates}
        merged = list(reference_candidates)
        for ticket in executable_candidates:
            key = (ticket.horse_number, ticket.bet_type)
            if key not in seen:
                merged.append(ticket)
                seen.add(key)
        reference_candidates = sorted(
            merged,
            key=lambda x: (-x.expected_return_index, -x.confidence, x.horse_number),
        )
    elif not reference_candidates and filtered:
        reference_candidates = sorted(
            filtered,
            key=lambda x: (-x.expected_return_index, -x.confidence, x.horse_number),
        )
    entry_marks = _build_entry_marks_from_candidates(
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
    )
    reference_tickets = _build_reference_tickets(
        candidates=reference_candidates,
        budget_per_race=budget_per_race,
        race_id=race_id,
    )
    return _NoBetAnalysisBundle(
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
        entry_marks=entry_marks,
        reference_tickets=reference_tickets,
        mark_basis="pre_budget_ev_win",
    )


def _no_bet_reason_maps_for_code(
    reason_code: NoBetReasonCode,
) -> tuple[
    dict[BetType, NoBetReasonCode],
    dict[BetType, str],
    dict[BetType, str] | None,
    dict[BetType, NoBetStatus],
]:
    return build_no_bet_reason_maps(reason_code)


def _resolve_portfolio_gate_no_bet_detail(reason_code: NoBetReasonCode) -> str:
    if reason_code == "MIN_CONFIDENCE_GAP":
        return "1位と2位の勝率差が戦略閾値未満のため購入見送り(下記は分析参考)"
    if reason_code == "FEATURE_MISSING_SKIP":
        return "特徴量欠損率が戦略閾値を超過したため購入見送り(下記は分析参考)"
    if reason_code == "RACE_TYPE_SKIP":
        return "対象外レースのため購入見送り(下記は分析参考)"
    if reason_code == "STAKING_HALT":
        return "週次監視の安全装置(ガードレール)により購入停止中(下記は分析参考)"
    if reason_code == "EV_BELOW_THRESHOLD":
        return "レース最大期待値が戦略閾値未満のため購入見送り(下記は分析参考)"
    if reason_code == "SINGLE_RACE_CONCENTRATION_GATE":
        return "単体レース最適化の集中度上限を超えたため購入見送り(下記は分析参考)"
    if reason_code in {
        "SINGLE_RACE_PROFIT_GATE",
        "SINGLE_RACE_TICKET_GATE",
        "SINGLE_RACE_P10_GATE",
        "TACTIC_MIN_DISTINCT_HORSES",
    }:
        label = get_no_bet_reason_label(reason_code)
        return f"単体レース最適化の条件未達のため購入見送り({label})(下記は分析参考)"
    label = get_no_bet_reason_label(reason_code)
    return f"{label}(下記は分析参考)" if label else "戦略ゲートにより購入見送り(下記は分析参考)"


def _build_portfolio_gate_no_bet_payload(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    fallback_used: bool,
    realtime_ml_diagnostics: RealtimeMlDiagnostics,
    computed_minutes_before: int | None,
    applied_minutes_before: int | None,
    reason_code: NoBetReasonCode,
    portfolio_gate_reasons: list[str],
    candidate_tickets: list[PredictionTicket],
    source_path: Path | None,
    bet_rating_win_probs: dict[int, float] | None,
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    single_race_preset_for_response: SingleRacePresetKey | None,
    single_race_applied_options: SingleRaceOptionPreset | None,
    objective_name: str,
    show_wide_enabled: bool,
    grade_special_target: bool,
    ev_thresholds: dict[BetType, float],
    budget_per_race: int,
    budget_per_day: int,
    feature_missing_rate: float | None,
    runtime_odds_factor: float,
    runtime_slippage_rate: float | None,
    runtime_minute_bucket: str,
    runtime_correction_profile: dict[str, float] | None,
    budget_override: int | None,
    max_tickets_override: dict[BetType, int] | None,
    pro_race_tactic: ProRaceTactic | None,
) -> PredictionResultPayload:
    """portfolio ゲート見送り — 参考候補・印・信頼度付き."""
    filtered_candidates = (
        candidate_tickets if show_wide_enabled else [x for x in candidate_tickets if x.bet_type == "win"]
    )
    executable_candidates = [x for x in filtered_candidates if x.expected_return_index >= ev_thresholds[x.bet_type]]
    reference_candidates = [x for x in filtered_candidates if x.expected_return_index < ev_thresholds[x.bet_type]]
    entry_marks = _build_entry_marks_from_candidates(
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
    )
    _, _, _, provisional_tickets = _select_tickets_by_strategy_mode(
        candidates=executable_candidates,
        params=params,
        strategy_mode=strategy_mode,
        total_budget_override=budget_per_race,
        max_tickets_by_type_override=max_tickets_override,
        pro_race_tactic=pro_race_tactic,
    )
    reference_tickets = _resolve_no_bet_reference_tickets(
        candidate_tickets=candidate_tickets,
        provisional_tickets=provisional_tickets,
        strategy_mode=strategy_mode,
        show_wide_enabled=show_wide_enabled,
        ev_thresholds=ev_thresholds,
        budget_per_race=budget_per_race,
        race_id=detail.race_id,
        detail=detail,
        params=params,
        budget_override=budget_override,
        max_tickets_override=max_tickets_override,
        pro_race_tactic=pro_race_tactic,
        grade_special_target=grade_special_target,
    )
    gate_strategy_name = _resolve_no_bet_strategy_name(
        source_path=source_path,
        fallback_used=fallback_used,
    )
    reason_label = get_no_bet_reason_label(reason_code)
    reason_maps = _no_bet_reason_maps_for_code(reason_code)
    gate_win_probs = _resolve_portfolio_gate_win_probs(
        detail=detail,
        bet_rating_win_probs=bet_rating_win_probs,
        source_path=source_path,
    )
    confidence = compute_prediction_confidence(
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        win_probs_by_horse=gate_win_probs,
        feature_missing_rate=feature_missing_rate,
        params=params,
        fallback_used=fallback_used,
    )
    if is_unanalyzable_no_bet_reason(reason_code) or not reference_tickets:
        bet_rating = BetRecommendationRating(score=0, stars=0)
    else:
        bet_rating = _compute_bet_recommendation_rating(
            race_id=detail.race_id,
            tickets=reference_tickets,
            fallback_used=fallback_used,
            race_win_probs=gate_win_probs,
            horse_to_bracket=_horse_to_bracket_from_race_detail(detail),
        )
    win_probs, probability_source = _resolve_entry_metrics_win_probabilities(
        detail,
        bet_rating_win_probs=bet_rating_win_probs,
        pipeline_used=source_path is not None,
    )
    entry_metrics_by_horse = _build_entry_metrics_by_horse(
        detail=detail,
        win_probabilities_by_horse=win_probs,
        probability_source=probability_source,
        params=params,
        ev_threshold_win_eri=ev_thresholds["win"],
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
    )
    summary = PredictionStrategySummary(
        strategy_name=gate_strategy_name,
        strategy_mode=strategy_mode,
        objective_name=objective_name,
        objective_score=0.0,
        n_tickets=0,
        total_recommended_bet=0,
        budget_per_race=budget_per_race,
        budget_per_day=budget_per_day,
        caution_message="本結果は参考情報であり、最終判断は利用者が行うこと",
        source_path=str(source_path) if source_path is not None else None,
        grade_special_target=grade_special_target,
        grade_special_applied=False,
        grade_special_reason=None,
    )
    return PredictionResultPayload(
        race_id=detail.race_id,
        prediction_version=f"pred_{uuid.uuid4().hex[:8]}",
        generated_at=_now_iso(),
        data_version=data_version,
        snapshot_at=snapshot_at,
        fallback_used=fallback_used,
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        computed_minutes_before=computed_minutes_before,
        applied_minutes_before=applied_minutes_before,
        decision="NO_BET",
        no_bet_reason_code=reason_code,
        no_bet_reason_label=reason_label,
        no_bet_next_action=get_no_bet_next_action(reason_code),
        no_bet_reason_code_by_bet_type=reason_maps[0],
        no_bet_reason_label_by_bet_type=reason_maps[1],
        no_bet_next_action_by_bet_type=reason_maps[2],
        no_bet_status_by_bet_type=reason_maps[3],
        no_bet_reason=_resolve_portfolio_gate_no_bet_detail(reason_code)
        if len(portfolio_gate_reasons) == 1
        else f"{_resolve_portfolio_gate_no_bet_detail(reason_code)} ({','.join(portfolio_gate_reasons)})",
        tickets=[],
        reference_tickets=reference_tickets,
        strategy_summary=summary,
        bet_recommendation_score=bet_rating.score,
        bet_recommendation_stars=bet_rating.stars,
        prediction_confidence_score=confidence.score,
        prediction_confidence_stars=confidence.stars,
        single_race_preset=single_race_preset_for_response,
        single_race_applied_options=single_race_applied_options,
        entry_marks=entry_marks,
        mark_basis="pre_budget_ev_win",
        entry_metrics_by_horse=entry_metrics_by_horse,
    )


def _resolve_entry_metrics_win_probabilities(
    detail: RaceDetail,
    *,
    bet_rating_win_probs: dict[int, float] | None,
    pipeline_used: bool,
) -> tuple[dict[int, float], EntryProbabilitySource]:
    """出馬表 Dev メトリクス用の全頭周辺勝率と算出経路を返す."""
    if bet_rating_win_probs:
        return bet_rating_win_probs, "ml"
    if pipeline_used:
        pipeline_probs = _pipeline_win_probabilities_by_horse(detail)
        if pipeline_probs:
            return pipeline_probs, "pipeline"
    return _win_probabilities_by_horse_from_race_detail(detail), "odds_implied"


def _win_candidate_tier_by_horse(
    *,
    executable_candidates: list[PredictionTicket],
    reference_candidates: list[PredictionTicket],
) -> dict[int, Literal["executable", "reference"]]:
    """単勝候補の executable / reference 区分を馬番キーで返す."""
    tiers: dict[int, Literal["executable", "reference"]] = {}
    for ticket in executable_candidates:
        if ticket.bet_type == "win":
            tiers[ticket.horse_number] = "executable"
    for ticket in reference_candidates:
        if ticket.bet_type == "win" and ticket.horse_number not in tiers:
            tiers[ticket.horse_number] = "reference"
    return tiers


def _assign_entry_metric_ranks(metrics: dict[int, EntryHorseDevMetrics]) -> dict[int, EntryHorseDevMetrics]:
    """P(勝)・ERI のレース内降順ランクを付与する."""
    if not metrics:
        return metrics

    def rank_by(field: Literal["win_probability", "win_eri"]) -> dict[int, int]:
        ranked: list[tuple[int, float]] = []
        for horse_number, row in metrics.items():
            value = row.win_probability if field == "win_probability" else row.win_eri
            if value is not None:
                ranked.append((horse_number, float(value)))
        ranked.sort(key=lambda item: (-item[1], item[0]))
        return {horse_number: index for index, (horse_number, _) in enumerate(ranked, start=1)}

    p_ranks = rank_by("win_probability")
    eri_ranks = rank_by("win_eri")
    out: dict[int, EntryHorseDevMetrics] = {}
    for horse_number, row in metrics.items():
        out[horse_number] = row.model_copy(
            update={
                "win_probability_rank": p_ranks.get(horse_number),
                "win_eri_rank": eri_ranks.get(horse_number),
            }
        )
    return out


def _build_entry_metrics_by_horse(
    *,
    detail: RaceDetail,
    win_probabilities_by_horse: dict[int, float],
    probability_source: EntryProbabilitySource,
    params: PortfolioParams,
    ev_threshold_win_eri: float,
    executable_candidates: list[PredictionTicket],
    reference_candidates: list[PredictionTicket],
    runtime_odds_factor: float = 1.0,
    runtime_slippage_rate: float | None = None,
    runtime_minute_bucket: str = "default",
    runtime_correction_profile: dict[str, float] | None = None,
) -> dict[int, EntryHorseDevMetrics]:
    """全出走馬の Dev 出馬表メトリクスを予測時点で組み立てる."""
    effective_odds_factor = max(float(runtime_odds_factor), 0.01)
    effective_slippage_rate = (
        _clip(float(runtime_slippage_rate), low=0.0, high=0.99)
        if runtime_slippage_rate is not None
        else _clip(float(params.odds_slippage_rate), low=0.0, high=0.99)
    )
    correction_profile = runtime_correction_profile
    tiers = _win_candidate_tier_by_horse(
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
    )

    def resolve_runtime_for_odds(odds_raw: float) -> tuple[float, float]:
        if correction_profile is None:
            return effective_odds_factor, effective_slippage_rate
        odds_factor, slippage_rate, _band = _resolve_runtime_adjustments_for_odds(
            minute_bucket=runtime_minute_bucket,
            odds=odds_raw,
            base_slippage_rate=params.odds_slippage_rate,
            profile=correction_profile,
        )
        return odds_factor, slippage_rate

    partial: dict[int, EntryHorseDevMetrics] = {}
    for entry in detail.entries:
        horse_number = int(entry.horse_number)
        win_probability = win_probabilities_by_horse.get(horse_number)
        implied_probability: float | None = None
        model_edge: float | None = None
        win_eri: float | None = None
        ev: float | None = None
        meets_ev_threshold: bool | None = None

        odds_raw = float(entry.odds) if entry.odds is not None else None
        if odds_raw is not None and odds_raw > 0:
            implied_probability = round(1.0 / odds_raw, 6)
            if win_probability is not None:
                model_edge = round(win_probability - implied_probability, 6)
                odds_factor, slippage_rate = resolve_runtime_for_odds(odds_raw)
                odds_adj = odds_raw * odds_factor * (1.0 - slippage_rate)
                win_eri = round(win_probability * odds_adj, 4)
                ev = round(win_eri - 1.0, 4)
                meets_ev_threshold = win_eri >= ev_threshold_win_eri

        partial[horse_number] = EntryHorseDevMetrics(
            horse_number=horse_number,
            win_probability=round(win_probability, 6) if win_probability is not None else None,
            implied_probability=implied_probability,
            model_edge=model_edge,
            win_eri=win_eri,
            ev=ev,
            meets_ev_threshold=meets_ev_threshold,
            candidate_tier=tiers.get(horse_number, "none"),
            probability_source=probability_source,
        )

    return _assign_entry_metric_ranks(partial)


def _max_win_eri_by_horse(candidates: list[PredictionTicket]) -> dict[int, float]:
    """単勝候補の馬番ごとに max(expected_return_index) を返す."""
    win_eri_by_horse: dict[int, float] = {}
    for ticket in candidates:
        if ticket.bet_type != "win":
            continue
        horse_number = ticket.horse_number
        eri = ticket.expected_return_index
        current = win_eri_by_horse.get(horse_number)
        if current is None or eri > current:
            win_eri_by_horse[horse_number] = eri
    return win_eri_by_horse


def _build_entry_marks_from_candidates(
    *,
    executable_candidates: list[PredictionTicket],
    reference_candidates: list[PredictionTicket],
) -> dict[int, EntryMarkKind]:
    """予算執行前 EV 印を executable/reference 候補から導出する (§9.10.3)."""
    executable_win_eri = _max_win_eri_by_horse(executable_candidates)
    if not executable_win_eri:
        honmei_horse: int | None = None
    else:
        honmei_horse = min(
            horse_number for horse_number, eri in executable_win_eri.items() if eri == max(executable_win_eri.values())
        )

    entry_marks: dict[int, EntryMarkKind] = {}
    for horse_number in executable_win_eri:
        if horse_number == honmei_horse:
            entry_marks[horse_number] = "honmei"
        else:
            entry_marks[horse_number] = "aite"

    reference_win_horses = {ticket.horse_number for ticket in reference_candidates if ticket.bet_type == "win"}
    for horse_number in sorted(reference_win_horses - set(executable_win_eri)):
        entry_marks[horse_number] = "sankou"

    return entry_marks


def _prediction_cache_key(*, user_id: str, race_id: str) -> str:
    return f"{user_id}:pro:{race_id}"


def execute_pro_prediction_for_user(
    *,
    user_id: str,
    detail: RaceDetail,
    allow_fallback: bool,
    strategy_mode: StrategyMode = "long_horizon",
    single_race_overrides: PredictRaceRequest.SingleRaceOverrides | None = None,
    single_race_preset: SingleRacePresetKey | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
    prediction_source: PredictionSource = "manual",
    inference_cache: RaceInferenceCache | None = None,
    snapshot_at: str | None = None,
    record_manual_lock: bool = False,
    persist_snapshot: bool = True,
    update_memory_cache: bool = True,
) -> LatestPredictionResponse:
    """PRO 予測を実行し (任意で) スナップショット保存する — 手動/自動共通."""
    started_at = snapshot_at or _now_iso()
    data_version = _build_data_version(race_id=detail.race_id, snapshot_at=started_at)
    cache = inference_cache or ensure_race_inference_cache(
        detail=detail,
        data_version=data_version,
        snapshot_at=started_at,
        allow_fallback=allow_fallback,
    )
    user_budget = get_user_budget_profile(user_id=user_id, fallback_params=cache.base_params)
    daily_spent = resolve_daily_spent_jpy(user_id=user_id, race_date=detail.race_date)
    payload = apply_execution_for_user(
        cache=cache,
        user_budget=user_budget,
        daily_spent_jpy=daily_spent,
        allow_fallback=allow_fallback,
        strategy_mode=strategy_mode,
        single_race_overrides=single_race_overrides,
        single_race_preset=single_race_preset,
        session_mode="pro",
        play_session_id=None,
        pro_race_tactic=pro_race_tactic,
        prediction_source=prediction_source,
    )
    latest = _payload_to_latest_response(payload)
    if update_memory_cache:
        cache_key = _prediction_cache_key(user_id=user_id, race_id=detail.race_id)
        with _store_lock:
            _latest_predictions[cache_key] = latest
            race_predictions = _predictions_by_race.setdefault(cache_key, {})
            race_predictions[latest.prediction_version] = latest
    if persist_snapshot:
        write_prediction_snapshot(user_id=user_id, latest=latest)
        if record_manual_lock and detail.race_date is not None:
            upsert_manual_prediction_lock(
                user_id=user_id,
                race_id=detail.race_id,
                race_date=detail.race_date,
            )
        if latest.decision == "BET" and detail.race_date is not None:
            record_user_daily_spend(
                user_id=user_id,
                race_date=detail.race_date,
                amount_jpy=latest.strategy_summary.total_recommended_bet,
            )
    return latest


def start_prediction_job(
    *,
    user_id: str,
    race_id: str,
    allow_fallback: bool,
    strategy_mode: StrategyMode = "long_horizon",
    single_race_overrides: PredictRaceRequest.SingleRaceOverrides | None = None,
    single_race_preset: SingleRacePresetKey | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
) -> PredictRaceAccepted:
    """予測ジョブを起動し、受理レスポンスを返す."""
    from vanguard.services.preset_trial_runtime import assert_trial_preset_allowed
    from vanguard.services.tactic_profile import assert_pro_race_tactic_not_sealed

    assert_pro_race_tactic_not_sealed(pro_race_tactic)
    assert_trial_preset_allowed(pro_race_tactic)
    detail = get_race_detail(race_id)
    if detail is None:
        msg = f"レースが見つからない: {race_id}"
        raise ValueError(msg)

    started_at = _now_iso()
    data_version = _build_data_version(race_id=race_id, snapshot_at=started_at)
    job_id = f"job_{uuid.uuid4().hex[:12]}"

    with _store_lock:
        _job_owners[job_id] = user_id
        _jobs[job_id] = JobStatusResponse(
            job_id=job_id,
            status="running",
            progress_pct=10,
            race_id=race_id,
            started_at=started_at,
        )

    logger.info(
        "予測ジョブを開始",
        job_id=job_id,
        race_id=race_id,
        allow_fallback=allow_fallback,
    )

    try:
        latest = execute_pro_prediction_for_user(
            user_id=user_id,
            detail=detail,
            allow_fallback=allow_fallback,
            strategy_mode=strategy_mode,
            single_race_overrides=single_race_overrides,
            single_race_preset=single_race_preset,
            pro_race_tactic=pro_race_tactic,
            prediction_source="manual",
            snapshot_at=started_at,
            record_manual_lock=True,
            persist_snapshot=False,
            update_memory_cache=False,
        )
        payload = PredictionResultPayload.model_validate(latest.model_dump())
        with _store_lock:
            _jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status="succeeded",
                progress_pct=100,
                race_id=race_id,
                started_at=started_at,
                finished_at=_now_iso(),
                result=payload,
                error=None,
            )
            cache_key = _prediction_cache_key(user_id=user_id, race_id=race_id)
            _latest_predictions[cache_key] = latest
            race_predictions = _predictions_by_race.setdefault(cache_key, {})
            race_predictions[latest.prediction_version] = latest
        try:
            write_prediction_snapshot(user_id=user_id, latest=latest)
            if detail.race_date is not None:
                upsert_manual_prediction_lock(
                    user_id=user_id,
                    race_id=race_id,
                    race_date=detail.race_date,
                )
            if latest.decision == "BET" and detail.race_date is not None:
                record_user_daily_spend(
                    user_id=user_id,
                    race_date=detail.race_date,
                    amount_jpy=latest.strategy_summary.total_recommended_bet,
                )
        except (OSError, ValueError) as exc:
            logger.error(
                "予測スナップショットの保存に失敗した",
                race_id=race_id,
                prediction_version=latest.prediction_version,
                user_id=user_id,
                error=str(exc),
                exc_type=type(exc).__name__,
            )
        logger.info(
            "予測ジョブが正常完了",
            job_id=job_id,
            race_id=race_id,
            prediction_version=payload.prediction_version,
            decision=payload.decision,
            n_tickets=len(payload.tickets),
            fallback_used=payload.fallback_used,
            strategy_name=payload.strategy_summary.strategy_name,
            computed_minutes_before=payload.computed_minutes_before,
            applied_minutes_before=payload.applied_minutes_before,
            minute_delta=(
                payload.applied_minutes_before - payload.computed_minutes_before
                if payload.computed_minutes_before is not None and payload.applied_minutes_before is not None
                else None
            ),
        )
    except ValueError as exc:
        logger.warning(
            "予測ジョブが失敗",
            job_id=job_id,
            race_id=race_id,
            error=str(exc),
        )
        with _store_lock:
            _jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status="failed",
                progress_pct=100,
                race_id=race_id,
                started_at=started_at,
                finished_at=_now_iso(),
                result=None,
                error=ApiErrorDetail(
                    code="PREDICTION_FAILED",
                    message=str(exc),
                    details={"race_id": race_id},
                ),
            )
    except Exception:
        logger.exception(
            "予測ジョブが未処理例外で失敗",
            job_id=job_id,
            race_id=race_id,
        )
        with _store_lock:
            _jobs[job_id] = JobStatusResponse(
                job_id=job_id,
                status="failed",
                progress_pct=100,
                race_id=race_id,
                started_at=started_at,
                finished_at=_now_iso(),
                result=None,
                error=ApiErrorDetail(
                    code="INTERNAL_ERROR",
                    message="予測処理中に内部エラーが発生した",
                    details={"race_id": race_id},
                ),
            )
        raise

    return PredictRaceAccepted(
        job_id=job_id,
        status="running",
        race_id=race_id,
        data_version=data_version,
        snapshot_at=started_at,
        fallback_used=False,
    )


def get_job_status(*, job_id: str, user_id: str) -> JobStatusResponse | None:
    """ジョブ状態を返す (所有者が ``user_id`` と一致する場合のみ)."""
    with _store_lock:
        if _job_owners.get(job_id) != user_id:
            return None
        job = _jobs.get(job_id)
    return job


def _hydrate_prediction_in_cache(
    latest: LatestPredictionResponse,
    *,
    user_id: str,
    update_latest_if_newer: bool,
) -> None:
    """ディスクから読んだ予測をメモリキャッシュへ載せる."""
    cache_key = _prediction_cache_key(
        user_id=user_id,
        race_id=latest.race_id,
    )
    with _store_lock:
        race_predictions = _predictions_by_race.setdefault(cache_key, {})
        race_predictions[latest.prediction_version] = latest
        if not update_latest_if_newer:
            return
        current = _latest_predictions.get(cache_key)
        if current is None or latest.generated_at > current.generated_at:
            _latest_predictions[cache_key] = latest


def get_latest_prediction(*, user_id: str, race_id: str) -> LatestPredictionResponse | None:
    """対象レースの直近予測を返す."""
    cache_key = _prediction_cache_key(user_id=user_id, race_id=race_id)
    with _store_lock:
        latest = _latest_predictions.get(cache_key)
    if latest is not None:
        return latest
    loaded = load_latest_prediction_snapshot_from_disk(user_id=user_id, race_id=race_id)
    if loaded is None:
        return None
    _hydrate_prediction_in_cache(loaded, user_id=user_id, update_latest_if_newer=True)
    return loaded


def list_user_prediction_snapshots(*, user_id: str, race_id: str) -> list[PredictionSnapshotListItem]:
    """ディスク保存済みとメモリキャッシュを統合した予測スナップショット一覧を返す (新しい順)."""
    disk_rows = list_prediction_snapshots(user_id=user_id, race_id=race_id)
    adopted = read_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    adopted_version = adopted.prediction_version if adopted else None

    by_version: dict[str, PredictionSnapshotListItem] = {row.prediction_version: row for row in disk_rows}

    cache_key = _prediction_cache_key(user_id=user_id, race_id=race_id)
    with _store_lock:
        memory_by_version = dict(_predictions_by_race.get(cache_key, {}))

    for latest in memory_by_version.values():
        if latest.race_id != race_id:
            continue
        if latest.prediction_version in by_version:
            continue
        item = snapshot_list_item_from_latest(latest)
        by_version[item.prediction_version] = item.model_copy(
            update={"is_adopted": item.prediction_version == adopted_version},
        )

    rows = list(by_version.values())
    rows.sort(key=lambda row: row.generated_at, reverse=True)
    return rows


def get_prediction_by_version(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
) -> LatestPredictionResponse | None:
    """対象レースの指定バージョン予測を返す."""
    cache_key = _prediction_cache_key(user_id=user_id, race_id=race_id)
    with _store_lock:
        race_predictions = _predictions_by_race.get(cache_key, {})
        prediction = race_predictions.get(prediction_version)
    if prediction is not None:
        return prediction
    loaded = read_prediction_snapshot(
        user_id=user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if loaded is None:
        return None
    _hydrate_prediction_in_cache(loaded, user_id=user_id, update_latest_if_newer=True)
    return loaded


def evict_prediction_from_cache(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str | None = None,
) -> None:
    """メモリ上の予測キャッシュから指定版またはレース全体を除去する."""
    cache_key = _prediction_cache_key(user_id=user_id, race_id=race_id)
    with _store_lock:
        if prediction_version is None:
            _predictions_by_race.pop(cache_key, None)
            _latest_predictions.pop(cache_key, None)
            return
        race_predictions = _predictions_by_race.get(cache_key)
        if race_predictions is not None:
            race_predictions.pop(prediction_version, None)
            if not race_predictions:
                _predictions_by_race.pop(cache_key, None)
        current = _latest_predictions.get(cache_key)
        if current is not None and current.prediction_version == prediction_version:
            _latest_predictions.pop(cache_key, None)


def remove_prediction_snapshot(*, user_id: str, race_id: str, prediction_version: str) -> bool:
    """ディスクとキャッシュから単一予測スナップショットを削除する."""
    deleted = delete_prediction_snapshot(
        user_id=user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if deleted:
        evict_prediction_from_cache(
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
    return deleted


def get_pro_adopted_prediction(*, user_id: str, race_id: str) -> ProAdoptedPredictionResponse | None:
    """PRO レースの採用予測メタデータを返す."""
    return read_pro_adopted_prediction(user_id=user_id, race_id=race_id)


def set_pro_adopted_prediction(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
) -> ProAdoptedPredictionResponse:
    """PRO レースの採用予測を手動指定する."""
    return write_pro_adopted_prediction(
        user_id=user_id,
        race_id=race_id,
        prediction_version=prediction_version,
        source="manual",
    )


def clear_pro_adopted_prediction_for_race(*, user_id: str, race_id: str) -> bool:
    """PRO レースの採用予測を手動解除する.

    Returns:
        採用予測が存在し解除した場合は ``True``。未設定の場合は ``False``。
    """
    adopted = read_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    if adopted is None:
        return False
    clear_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    return True


def remove_all_prediction_snapshots(*, user_id: str, race_id: str) -> list[str]:
    """ディスクとキャッシュからレース単位の予測スナップショットをすべて削除する."""
    deleted_versions = delete_all_prediction_snapshots(user_id=user_id, race_id=race_id)
    if deleted_versions:
        evict_prediction_from_cache(user_id=user_id, race_id=race_id, prediction_version=None)
    return deleted_versions


def _infer_updated_fields(detail: RaceDetail) -> list[str]:
    updated = ["entries", "odds", "popularity", "body_weight", "weight_diff"]
    if any(entry.odds is not None for entry in detail.entries):
        updated.append("odds_confirmed")
    return updated


def _resolve_primary_candidate_tickets_for_payload(
    *,
    detail: RaceDetail,
    ui_prediction_mode: str,
    params: PortfolioParams,
    runtime_odds_factor: float,
    runtime_slippage_rate: float | None,
    runtime_minute_bucket: str,
    runtime_correction_profile: dict[str, float] | None,
    fallback_used: bool,
    odds_observations: list[OddsObservation] | None = None,
) -> tuple[list[PredictionTicket], Path | None, dict[int, float] | None, bool, RealtimeMlDiagnostics]:
    """パイプライン / リアルタイムの主経路で候補チケットとフォールバック状態を解決する."""
    candidate_tickets: list[PredictionTicket] = []
    source_path: Path | None = None
    bet_rating_win_probs: dict[int, float] | None = None
    realtime_ml_diagnostics = RealtimeMlDiagnostics()
    if ui_prediction_mode == "realtime_first":
        realtime_result, realtime_ml_diagnostics, rt_win_probs = _build_realtime_candidates(
            detail,
            params=params,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
            odds_observations=odds_observations,
        )
        if realtime_result is not None:
            candidate_tickets = realtime_result
            bet_rating_win_probs = rt_win_probs
            logger.info(
                "リアルタイム推論で候補を生成",
                race_id=detail.race_id,
                n_candidates=len(candidate_tickets),
                runtime_minute_bucket=runtime_minute_bucket,
                runtime_odds_factor=runtime_odds_factor,
                runtime_slippage_rate=runtime_slippage_rate,
            )
        else:
            candidate_tickets, source_path = _build_pipeline_candidates(
                detail,
                params=params,
                runtime_odds_factor=runtime_odds_factor,
                runtime_slippage_rate=runtime_slippage_rate,
                runtime_minute_bucket=runtime_minute_bucket,
                runtime_correction_profile=runtime_correction_profile,
            )
            fallback_used = bool(candidate_tickets)
            if candidate_tickets:
                logger.info(
                    "リアルタイム候補なしのためパイプライン候補へフォールバック",
                    race_id=detail.race_id,
                    n_candidates=len(candidate_tickets),
                    source_path=str(source_path) if source_path is not None else None,
                    runtime_minute_bucket=runtime_minute_bucket,
                    runtime_odds_factor=runtime_odds_factor,
                    runtime_slippage_rate=runtime_slippage_rate,
                )
    else:
        candidate_tickets, source_path = _build_pipeline_candidates(
            detail,
            params=params,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
        )
        if candidate_tickets:
            logger.info(
                "パイプライン候補を生成",
                race_id=detail.race_id,
                n_candidates=len(candidate_tickets),
                source_path=str(source_path) if source_path is not None else None,
                runtime_minute_bucket=runtime_minute_bucket,
                runtime_odds_factor=runtime_odds_factor,
                runtime_slippage_rate=runtime_slippage_rate,
            )
        else:
            realtime_result, realtime_ml_diagnostics, rt_win_probs = _build_realtime_candidates(
                detail,
                params=params,
                runtime_odds_factor=runtime_odds_factor,
                runtime_slippage_rate=runtime_slippage_rate,
                runtime_minute_bucket=runtime_minute_bucket,
                runtime_correction_profile=runtime_correction_profile,
                odds_observations=odds_observations,
            )
            if realtime_result is not None:
                candidate_tickets = realtime_result
                bet_rating_win_probs = rt_win_probs
                fallback_used = True
                logger.info(
                    "パイプライン候補なしのためリアルタイム候補へフォールバック",
                    race_id=detail.race_id,
                    n_candidates=len(candidate_tickets),
                    runtime_minute_bucket=runtime_minute_bucket,
                    runtime_odds_factor=runtime_odds_factor,
                    runtime_slippage_rate=runtime_slippage_rate,
                )
    return candidate_tickets, source_path, bet_rating_win_probs, fallback_used, realtime_ml_diagnostics


def _build_prediction_payload_from_resolved_candidates(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    fallback_used: bool,
    realtime_ml_diagnostics: RealtimeMlDiagnostics,
    computed_minutes_before: int | None,
    applied_minutes_before: int | None,
    candidate_tickets: list[PredictionTicket],
    source_path: Path | None,
    bet_rating_win_probs: dict[int, float] | None,
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    single_race_preset_for_response: SingleRacePresetKey | None,
    single_race_applied_options: SingleRaceOptionPreset | None,
    objective_name: str,
    show_wide_enabled: bool,
    grade_special_target: bool,
    ev_thresholds: dict[BetType, float],
    budget_per_race: int,
    budget_per_day: int,
    budget_override: int | None,
    max_tickets_override: dict[BetType, int] | None,
    runtime_odds_factor: float = 1.0,
    runtime_slippage_rate: float | None = None,
    runtime_minute_bucket: str = "default",
    runtime_correction_profile: dict[str, float] | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
    feature_missing_rate: float | None = None,
) -> PredictionResultPayload:
    """パイプラインまたはリアルタイムで得た候補から BET/NO_BET ペイロードを組み立てる."""
    race_wp_for_gates = _resolve_portfolio_gate_win_probs(
        detail=detail,
        bet_rating_win_probs=bet_rating_win_probs,
        source_path=source_path,
    )
    resolved_feature_rate = _resolve_portfolio_gate_feature_missing_rate(
        race_id=detail.race_id,
        feature_missing_rate=feature_missing_rate,
        realtime_ml_diagnostics=realtime_ml_diagnostics,
    )
    portfolio_gate_reasons = evaluate_live_race_portfolio_no_bet_gates(
        detail=detail,
        candidate_tickets=candidate_tickets,
        win_probs_by_horse=race_wp_for_gates,
        feature_missing_rate=resolved_feature_rate,
        params=params,
        grade_special_target=grade_special_target,
    )
    if portfolio_gate_reasons:
        reason_code = resolve_no_bet_reason_code(gate_reasons=tuple(portfolio_gate_reasons))
        logger.info(
            "live portfolio NO_BET ゲートにより見送り",
            race_id=detail.race_id,
            gate_reasons=portfolio_gate_reasons,
            reason_code=reason_code,
        )
        return _build_portfolio_gate_no_bet_payload(
            detail=detail,
            data_version=data_version,
            snapshot_at=snapshot_at,
            fallback_used=fallback_used,
            realtime_ml_diagnostics=realtime_ml_diagnostics,
            computed_minutes_before=computed_minutes_before,
            applied_minutes_before=applied_minutes_before,
            reason_code=reason_code,
            portfolio_gate_reasons=portfolio_gate_reasons,
            candidate_tickets=candidate_tickets,
            source_path=source_path,
            bet_rating_win_probs=bet_rating_win_probs,
            params=params,
            strategy_mode=strategy_mode,
            single_race_preset_for_response=single_race_preset_for_response,
            single_race_applied_options=single_race_applied_options,
            objective_name=objective_name,
            show_wide_enabled=show_wide_enabled,
            grade_special_target=grade_special_target,
            ev_thresholds=ev_thresholds,
            budget_per_race=budget_per_race,
            budget_per_day=budget_per_day,
            feature_missing_rate=resolved_feature_rate,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
            budget_override=budget_override,
            max_tickets_override=max_tickets_override,
            pro_race_tactic=pro_race_tactic,
        )

    candidate_tickets = filter_live_tickets_for_confidence_gap_scope(
        candidate_tickets=candidate_tickets,
        win_probs_by_horse=race_wp_for_gates,
        params=params,
    )
    if not candidate_tickets:
        reason_code = resolve_no_bet_reason_code(gate_reasons=("min_confidence_gap",))
        logger.info(
            "live portfolio 差ゲート券種スコープにより候補が空",
            race_id=detail.race_id,
            reason_code=reason_code,
        )
        return _build_portfolio_gate_no_bet_payload(
            detail=detail,
            data_version=data_version,
            snapshot_at=snapshot_at,
            fallback_used=fallback_used,
            realtime_ml_diagnostics=realtime_ml_diagnostics,
            computed_minutes_before=computed_minutes_before,
            applied_minutes_before=applied_minutes_before,
            reason_code=reason_code,
            portfolio_gate_reasons=["min_confidence_gap"],
            candidate_tickets=candidate_tickets,
            source_path=source_path,
            bet_rating_win_probs=bet_rating_win_probs,
            params=params,
            strategy_mode=strategy_mode,
            single_race_preset_for_response=single_race_preset_for_response,
            single_race_applied_options=single_race_applied_options,
            objective_name=objective_name,
            show_wide_enabled=show_wide_enabled,
            grade_special_target=grade_special_target,
            ev_thresholds=ev_thresholds,
            budget_per_race=budget_per_race,
            budget_per_day=budget_per_day,
            feature_missing_rate=resolved_feature_rate,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
            budget_override=budget_override,
            max_tickets_override=max_tickets_override,
            pro_race_tactic=pro_race_tactic,
        )

    if not show_wide_enabled:
        candidate_tickets = [x for x in candidate_tickets if x.bet_type == "win"]
    executable_candidates = [x for x in candidate_tickets if x.expected_return_index >= ev_thresholds[x.bet_type]]
    tickets, objective_score, gate_reasons, provisional_tickets = _select_tickets_by_strategy_mode(
        candidates=executable_candidates,
        params=params,
        strategy_mode=strategy_mode,
        total_budget_override=budget_per_race,
        max_tickets_by_type_override=max_tickets_override,
        pro_race_tactic=pro_race_tactic,
    )
    total_before_finalize = sum(ticket.recommended_bet_unit for ticket in tickets)
    tickets, grade_special_applied, grade_special_reason = _apply_adopted_ticket_postprocessing(
        tickets=tickets,
        detail=detail,
        candidate_tickets=candidate_tickets,
        ev_thresholds=ev_thresholds,
        params=params,
        strategy_mode=strategy_mode,
        budget_per_race=budget_per_race,
        budget_override=budget_override,
        max_tickets_override=max_tickets_override,
        pro_race_tactic=pro_race_tactic,
        grade_special_target=grade_special_target,
    )
    total_after_finalize = sum(ticket.recommended_bet_unit for ticket in tickets)
    tickets = _apply_trial_preset_live_ticket_gate(
        tickets=tickets,
        detail=detail,
        pro_race_tactic=pro_race_tactic,
    )
    if _uses_v2_pro_race_tactic(pro_race_tactic):
        profile = get_tactic_profile(pro_race_tactic) if pro_race_tactic is not None else None
        snapshot = (
            build_tactic_profile_snapshot(profile=profile, b_0=max(params.max_bet_per_race, 0))
            if profile is not None
            else None
        )
        logger.info(
            "tactic_post_finalize",
            race_id=detail.race_id,
            pro_race_tactic=pro_race_tactic,
            finalize_budget=_resolve_finalize_budget_per_race(
                params=params,
                strategy_mode=strategy_mode,
                budget_per_race=budget_per_race,
                budget_override=budget_override,
                pro_race_tactic=pro_race_tactic,
            ),
            finalize_scaled=total_after_finalize < total_before_finalize,
            total_before_finalize=total_before_finalize,
            total_after_finalize=total_after_finalize,
            tactic_profile_snapshot=snapshot,
        )
    reference_candidates = [x for x in candidate_tickets if x.expected_return_index < ev_thresholds[x.bet_type]]
    entry_marks = _build_entry_marks_from_candidates(
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
    )
    mark_basis: MarkBasis = "pre_budget_ev_win"
    total_bet = sum(x.recommended_bet_unit for x in tickets)

    if tickets:
        decision: PredictionDecision = "BET"
        no_bet_reason_code: NoBetReasonCode | None = None
        no_bet_reason_label: str | None = None
        no_bet_next_action: str | None = None
        no_bet_reason_code_by_bet_type: dict[BetType, NoBetReasonCode] | None = None
        no_bet_reason_label_by_bet_type: dict[BetType, str] | None = None
        no_bet_next_action_by_bet_type: dict[BetType, str] | None = None
        no_bet_status_by_bet_type: dict[BetType, NoBetStatus] | None = None
        no_bet_reason: str | None = None
        reference_tickets: list[PredictionTicket] | None = None
    else:
        decision = "NO_BET"
        no_bet_reason_code = resolve_no_bet_reason_code(gate_reasons=tuple(gate_reasons or ()))
        no_bet_reason_label = get_no_bet_reason_label(no_bet_reason_code)
        no_bet_next_action = get_no_bet_next_action(no_bet_reason_code)
        (
            no_bet_reason_code_by_bet_type,
            no_bet_reason_label_by_bet_type,
            no_bet_next_action_by_bet_type,
            no_bet_status_by_bet_type,
        ) = build_no_bet_reason_maps(
            no_bet_reason_code,
            scoped_bet_types=_scoped_bet_types_for_no_bet_maps(executable_candidates),
        )
        no_bet_reason = _resolve_ev_below_threshold_reason_text(
            strategy_mode=strategy_mode,
            objective_score=objective_score,
            params=params,
            gate_reasons=gate_reasons or (),
        )
        reference_tickets = _resolve_no_bet_reference_tickets(
            candidate_tickets=candidate_tickets,
            provisional_tickets=provisional_tickets,
            strategy_mode=strategy_mode,
            show_wide_enabled=show_wide_enabled,
            ev_thresholds=ev_thresholds,
            budget_per_race=budget_per_race,
            race_id=detail.race_id,
            detail=detail,
            params=params,
            budget_override=budget_override,
            max_tickets_override=max_tickets_override,
            pro_race_tactic=pro_race_tactic,
            grade_special_target=grade_special_target,
        )

    strategy_name = "portfolio_opt_realtime" if source_path is None else "portfolio_opt_pipeline"
    summary = PredictionStrategySummary(
        strategy_name=strategy_name,
        strategy_mode=strategy_mode,
        objective_name=objective_name,
        objective_score=objective_score,
        n_tickets=len(tickets),
        total_recommended_bet=total_bet,
        budget_per_race=budget_per_race,
        budget_per_day=budget_per_day,
        caution_message="本結果は参考情報であり、最終判断は利用者が行うこと",
        source_path=str(source_path) if source_path is not None else None,
        grade_special_target=grade_special_target,
        grade_special_applied=grade_special_applied,
        grade_special_reason=grade_special_reason,
    )
    race_wp_for_rating = (
        bet_rating_win_probs
        if bet_rating_win_probs is not None
        else _win_probabilities_by_horse_from_race_detail(detail)
    )
    bet_rating = _compute_bet_recommendation_rating(
        race_id=detail.race_id,
        tickets=tickets,
        fallback_used=fallback_used,
        race_win_probs=race_wp_for_rating,
        horse_to_bracket=_horse_to_bracket_from_race_detail(detail),
    )
    win_probs, probability_source = _resolve_entry_metrics_win_probabilities(
        detail,
        bet_rating_win_probs=bet_rating_win_probs,
        pipeline_used=source_path is not None,
    )
    entry_metrics_by_horse = _build_entry_metrics_by_horse(
        detail=detail,
        win_probabilities_by_horse=win_probs,
        probability_source=probability_source,
        params=params,
        ev_threshold_win_eri=ev_thresholds["win"],
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
    )
    resolved_feature_rate = _resolve_portfolio_gate_feature_missing_rate(
        race_id=detail.race_id,
        feature_missing_rate=feature_missing_rate,
        realtime_ml_diagnostics=realtime_ml_diagnostics,
    )
    confidence = compute_prediction_confidence(
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        win_probs_by_horse=_resolve_portfolio_gate_win_probs(
            detail=detail,
            bet_rating_win_probs=bet_rating_win_probs,
            source_path=source_path,
        ),
        feature_missing_rate=resolved_feature_rate,
        params=params,
        fallback_used=fallback_used,
    )
    return PredictionResultPayload(
        race_id=detail.race_id,
        prediction_version=f"pred_{uuid.uuid4().hex[:8]}",
        generated_at=_now_iso(),
        data_version=data_version,
        snapshot_at=snapshot_at,
        fallback_used=fallback_used,
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        computed_minutes_before=computed_minutes_before,
        applied_minutes_before=applied_minutes_before,
        decision=decision,
        no_bet_reason_code=no_bet_reason_code,
        no_bet_reason_label=no_bet_reason_label,
        no_bet_next_action=no_bet_next_action,
        no_bet_reason_code_by_bet_type=no_bet_reason_code_by_bet_type,
        no_bet_reason_label_by_bet_type=no_bet_reason_label_by_bet_type,
        no_bet_next_action_by_bet_type=no_bet_next_action_by_bet_type,
        no_bet_status_by_bet_type=no_bet_status_by_bet_type,
        no_bet_reason=no_bet_reason,
        tickets=tickets,
        reference_tickets=reference_tickets,
        strategy_summary=summary,
        bet_recommendation_score=bet_rating.score,
        bet_recommendation_stars=bet_rating.stars,
        prediction_confidence_score=confidence.score,
        prediction_confidence_stars=confidence.stars,
        single_race_preset=single_race_preset_for_response,
        single_race_applied_options=single_race_applied_options,
        entry_marks=entry_marks,
        mark_basis=mark_basis,
        entry_metrics_by_horse=entry_metrics_by_horse,
    )


def _build_prediction_payload_odds_approximation_fallback(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    allow_fallback: bool,
    fallback_used: bool,
    realtime_ml_diagnostics: RealtimeMlDiagnostics,
    computed_minutes_before: int | None,
    applied_minutes_before: int | None,
    params: PortfolioParams,
    strategy_mode: StrategyMode,
    single_race_preset_for_response: SingleRacePresetKey | None,
    single_race_applied_options: SingleRaceOptionPreset | None,
    objective_name: str,
    show_wide_enabled: bool,
    grade_special_target: bool,
    limited_release_mode: bool,
    ev_thresholds: dict[BetType, float],
    budget_per_race: int,
    budget_per_day: int,
    budget_override: int | None,
    max_tickets_override: dict[BetType, int] | None,
    runtime_odds_factor: float,
    runtime_slippage_rate: float | None,
    runtime_minute_bucket: str,
    runtime_correction_profile: dict[str, float] | None,
    pro_race_tactic: ProRaceTactic | None = None,
) -> PredictionResultPayload:
    """候補ゼロ時にオッズ近似でチケットを組み立てる。"""
    entries_with_odds = [x for x in detail.entries if x.odds is not None]
    target_entries: list[RaceEntry]
    if entries_with_odds:
        target_entries = sorted(entries_with_odds, key=lambda x: x.odds or 9999.0)
    else:
        if not allow_fallback:
            return _build_no_bet_payload(
                detail=detail,
                data_version=data_version,
                snapshot_at=snapshot_at,
                fallback_used=False,
                realtime_ml_diagnostics=realtime_ml_diagnostics,
                computed_minutes_before=computed_minutes_before,
                applied_minutes_before=applied_minutes_before,
                reason_code="ODDS_UNAVAILABLE",
                reason="オッズ情報が取得できないため見送り",
                budget_per_race=budget_per_race,
                budget_per_day=budget_per_day,
                strategy_mode=strategy_mode,
                single_race_preset=single_race_preset_for_response,
                single_race_applied_options=single_race_applied_options,
            )
        target_entries = list(detail.entries)
        fallback_used = True
    if not target_entries:
        return _build_no_bet_payload(
            detail=detail,
            data_version=data_version,
            snapshot_at=snapshot_at,
            fallback_used=fallback_used,
            realtime_ml_diagnostics=realtime_ml_diagnostics,
            computed_minutes_before=computed_minutes_before,
            applied_minutes_before=applied_minutes_before,
            reason_code="EMPTY_ENTRIES",
            reason="出馬情報が存在しないため見送り",
            budget_per_race=budget_per_race,
            budget_per_day=budget_per_day,
            strategy_mode=strategy_mode,
            single_race_preset=single_race_preset_for_response,
            single_race_applied_options=single_race_applied_options,
        )

    runners: list[tuple[int, str, float, float, float | None]] = []
    normalized = sorted(target_entries, key=lambda x: x.odds if x.odds is not None else 9999.0)[:10]
    inv_sum = sum(1.0 / max((entry.odds if entry.odds is not None else 9999.0), 1.0) for entry in normalized)
    if inv_sum <= 0:
        inv_sum = float(len(normalized))
    for entry in normalized:
        odds = float(entry.odds if entry.odds is not None else 9999.0)
        win_probability = (1.0 / max(odds, 1.0)) / inv_sum
        pop = float(entry.popularity) if entry.popularity is not None else None
        runners.append((entry.horse_number, entry.horse_name, win_probability, odds, pop))

    all_candidates = _build_ticket_candidates(
        race_id=detail.race_id,
        runners=runners,
        reason_suffix="当日オッズ近似由来",
        params=params,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
    )
    if not show_wide_enabled:
        all_candidates = [x for x in all_candidates if x.bet_type == "win"]
    executable_candidates = [x for x in all_candidates if x.expected_return_index >= ev_thresholds[x.bet_type]]
    tickets, objective_score, gate_reasons, provisional_tickets = _select_tickets_by_strategy_mode(
        candidates=executable_candidates,
        params=params,
        strategy_mode=strategy_mode,
        total_budget_override=budget_per_race,
        max_tickets_by_type_override=max_tickets_override,
        pro_race_tactic=pro_race_tactic,
    )
    total_before_finalize = sum(ticket.recommended_bet_unit for ticket in tickets)
    tickets, grade_special_applied, grade_special_reason = _apply_adopted_ticket_postprocessing(
        tickets=tickets,
        detail=detail,
        candidate_tickets=all_candidates,
        ev_thresholds=ev_thresholds,
        params=params,
        strategy_mode=strategy_mode,
        budget_per_race=budget_per_race,
        budget_override=budget_override,
        max_tickets_override=max_tickets_override,
        pro_race_tactic=pro_race_tactic,
        grade_special_target=grade_special_target,
    )
    total_after_finalize = sum(ticket.recommended_bet_unit for ticket in tickets)
    tickets = _apply_trial_preset_live_ticket_gate(
        tickets=tickets,
        detail=detail,
        pro_race_tactic=pro_race_tactic,
    )
    if _uses_v2_pro_race_tactic(pro_race_tactic):
        profile = get_tactic_profile(pro_race_tactic) if pro_race_tactic is not None else None
        snapshot = (
            build_tactic_profile_snapshot(profile=profile, b_0=max(params.max_bet_per_race, 0))
            if profile is not None
            else None
        )
        logger.info(
            "tactic_post_finalize",
            race_id=detail.race_id,
            pro_race_tactic=pro_race_tactic,
            finalize_budget=_resolve_finalize_budget_per_race(
                params=params,
                strategy_mode=strategy_mode,
                budget_per_race=budget_per_race,
                budget_override=budget_override,
                pro_race_tactic=pro_race_tactic,
            ),
            finalize_scaled=total_after_finalize < total_before_finalize,
            total_before_finalize=total_before_finalize,
            total_after_finalize=total_after_finalize,
            tactic_profile_snapshot=snapshot,
        )
    reference_candidates = [x for x in all_candidates if x.expected_return_index < ev_thresholds[x.bet_type]]
    entry_marks = _build_entry_marks_from_candidates(
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
    )
    mark_basis: MarkBasis = "pre_budget_ev_win"

    total_bet = sum(x.recommended_bet_unit for x in tickets)
    decision: PredictionDecision
    no_bet_reason_code: NoBetReasonCode | None
    no_bet_reason_label: str | None
    no_bet_next_action: str | None
    no_bet_reason_code_by_bet_type: dict[BetType, NoBetReasonCode] | None
    no_bet_reason_label_by_bet_type: dict[BetType, str] | None
    no_bet_next_action_by_bet_type: dict[BetType, str] | None
    no_bet_status_by_bet_type: dict[BetType, NoBetStatus] | None
    no_bet_reason: str | None
    reference_tickets: list[PredictionTicket] | None
    if tickets:
        decision = "BET"
        no_bet_reason_code = None
        no_bet_reason_label = None
        no_bet_next_action = None
        no_bet_reason_code_by_bet_type = None
        no_bet_reason_label_by_bet_type = None
        no_bet_next_action_by_bet_type = None
        no_bet_status_by_bet_type = None
        no_bet_reason = None
        reference_tickets = None
    else:
        decision = "NO_BET"
        no_bet_reason_code = resolve_no_bet_reason_code(gate_reasons=tuple(gate_reasons or ()))
        no_bet_reason_label = get_no_bet_reason_label(no_bet_reason_code)
        no_bet_next_action = get_no_bet_next_action(no_bet_reason_code)
        (
            no_bet_reason_code_by_bet_type,
            no_bet_reason_label_by_bet_type,
            no_bet_next_action_by_bet_type,
            no_bet_status_by_bet_type,
        ) = build_no_bet_reason_maps(
            no_bet_reason_code,
            scoped_bet_types=_scoped_bet_types_for_no_bet_maps(executable_candidates),
        )
        no_bet_reason = _resolve_ev_below_threshold_reason_text(
            strategy_mode=strategy_mode,
            objective_score=objective_score,
            params=params,
            gate_reasons=gate_reasons or (),
        )
        reference_tickets = _resolve_no_bet_reference_tickets(
            candidate_tickets=all_candidates,
            provisional_tickets=provisional_tickets,
            strategy_mode=strategy_mode,
            show_wide_enabled=show_wide_enabled,
            ev_thresholds=ev_thresholds,
            budget_per_race=budget_per_race,
            race_id=detail.race_id,
            detail=detail,
            params=params,
            budget_override=budget_override,
            max_tickets_override=max_tickets_override,
            pro_race_tactic=pro_race_tactic,
            grade_special_target=grade_special_target,
        )
    strategy_name = "portfolio_opt_limited" if limited_release_mode else "portfolio_opt_fallback"
    from vanguard.analysis.guardrail_multiplier import (
        is_staking_execution_halted,
        realtime_ml_effective_success,
    )

    if is_staking_execution_halted(params) and realtime_ml_effective_success(
        diagnostics=realtime_ml_diagnostics,
        params=params,
    ):
        strategy_name = "portfolio_opt_realtime"
    summary = PredictionStrategySummary(
        strategy_name=strategy_name,
        strategy_mode=strategy_mode,
        objective_name=objective_name,
        objective_score=objective_score,
        n_tickets=len(tickets),
        total_recommended_bet=total_bet,
        budget_per_race=budget_per_race,
        budget_per_day=budget_per_day,
        caution_message="本結果は参考情報であり、最終判断は利用者が行うこと",
        source_path=None,
        grade_special_target=grade_special_target,
        grade_special_applied=grade_special_applied,
        grade_special_reason=grade_special_reason,
    )
    bet_rating = _compute_bet_recommendation_rating(
        race_id=detail.race_id,
        tickets=tickets,
        fallback_used=fallback_used,
        race_win_probs=_win_probabilities_by_horse_from_race_detail(detail),
        horse_to_bracket=_horse_to_bracket_from_race_detail(detail),
    )
    win_probs, probability_source = _resolve_entry_metrics_win_probabilities(
        detail,
        bet_rating_win_probs=None,
        pipeline_used=False,
    )
    entry_metrics_by_horse = _build_entry_metrics_by_horse(
        detail=detail,
        win_probabilities_by_horse=win_probs,
        probability_source=probability_source,
        params=params,
        ev_threshold_win_eri=ev_thresholds["win"],
        executable_candidates=executable_candidates,
        reference_candidates=reference_candidates,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
    )
    confidence = compute_prediction_confidence(
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        win_probs_by_horse=win_probs,
        feature_missing_rate=None,
        params=params,
        fallback_used=fallback_used,
    )
    return PredictionResultPayload(
        race_id=detail.race_id,
        prediction_version=f"pred_{uuid.uuid4().hex[:8]}",
        generated_at=_now_iso(),
        data_version=data_version,
        snapshot_at=snapshot_at,
        fallback_used=fallback_used,
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        computed_minutes_before=computed_minutes_before,
        applied_minutes_before=applied_minutes_before,
        decision=decision,
        no_bet_reason_code=no_bet_reason_code,
        no_bet_reason_label=no_bet_reason_label,
        no_bet_next_action=no_bet_next_action,
        no_bet_reason_code_by_bet_type=no_bet_reason_code_by_bet_type,
        no_bet_reason_label_by_bet_type=no_bet_reason_label_by_bet_type,
        no_bet_next_action_by_bet_type=no_bet_next_action_by_bet_type,
        no_bet_status_by_bet_type=no_bet_status_by_bet_type,
        no_bet_reason=no_bet_reason,
        tickets=tickets,
        reference_tickets=reference_tickets,
        strategy_summary=summary,
        bet_recommendation_score=bet_rating.score,
        bet_recommendation_stars=bet_rating.stars,
        prediction_confidence_score=confidence.score,
        prediction_confidence_stars=confidence.stars,
        single_race_preset=single_race_preset_for_response,
        single_race_applied_options=single_race_applied_options,
        entry_marks=entry_marks,
        mark_basis=mark_basis,
        entry_metrics_by_horse=entry_metrics_by_horse,
    )


def _build_prediction_payload(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    allow_fallback: bool,
    strategy_mode: StrategyMode = "long_horizon",
    single_race_overrides: PredictRaceRequest.SingleRaceOverrides | None = None,
    single_race_preset: SingleRacePresetKey | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
    ui_prediction_mode_override: str | None = None,
) -> PredictionResultPayload:
    single_race_preset_for_response: SingleRacePresetKey | None = (
        single_race_preset if strategy_mode == "single_race_opt" else None
    )
    detail, computed_minutes_before, applied_minutes_before, _odds_observations = _apply_runtime_snapshot_odds(detail)
    entry_snapshot = capture_entry_snapshot(detail)
    params = _load_portfolio_params()
    if strategy_mode == "single_race_opt" and _uses_v2_simple_budget():
        if pro_race_tactic is None:
            from vanguard.services.tactic_profile import resolve_standard_pro_race_params

            params = resolve_standard_pro_race_params(params)
        else:
            params = _apply_pro_race_tactic_preset(params=params, pro_race_tactic=pro_race_tactic)
    if strategy_mode == "single_race_opt":
        params = _apply_single_race_overrides(params=params, overrides=single_race_overrides)
    single_race_applied_options: SingleRaceOptionPreset | None = (
        _single_race_applied_options_from_params(params=params) if strategy_mode == "single_race_opt" else None
    )
    objective_name = _resolve_objective_name(strategy_mode=strategy_mode)
    fallback_used = False
    show_wide_enabled = _is_show_wide_enabled_for_race(race_id=detail.race_id)
    grade_special_target = _is_grade_special_target_for_race(detail=detail, params=params)
    if _uses_v2_simple_budget():
        grade_special_target = False
    limited_release_mode = _is_limited_release_mode()
    ui_prediction_mode = ui_prediction_mode_override or _resolve_ui_prediction_mode()
    runtime_correction_profile = _runtime_minute_correction_profile()
    runtime_odds_factor, runtime_slippage_rate, runtime_minute_bucket = _resolve_runtime_adjustments(
        applied_minutes_before=applied_minutes_before,
        base_slippage_rate=params.odds_slippage_rate,
        profile=runtime_correction_profile,
    )
    budget_per_race, budget_per_day = _effective_budget_limits(params=params, limited_release_mode=limited_release_mode)
    ev_thresholds = _ev_threshold_eri(params)

    if limited_release_mode:
        max_tickets_override: dict[BetType, int] | None = _limited_release_max_tickets_by_type()
        budget_override: int | None = min(_limited_release_total_budget(), _limited_release_per_race_budget())
    else:
        max_tickets_override = None
        budget_override = None
    pro_race_ceiling = (
        max(params.max_bet_per_race, 0) if _uses_v2_simple_budget() and pro_race_tactic is not None else None
    )
    budget_per_race = _resolve_live_race_budget_cap(
        params=params,
        strategy_mode=strategy_mode,
        grade_special_target=grade_special_target,
        budget_override=budget_override,
        single_race_budget_override=None,
        pro_race_ceiling=pro_race_ceiling,
    )
    logger.info(
        "予測予算上限を解決",
        race_id=detail.race_id,
        budget_per_race=budget_per_race,
        budget_per_day=budget_per_day,
        max_bet_per_race=params.max_bet_per_race,
        grade_special_target=grade_special_target,
    )

    def _finalize(payload: PredictionResultPayload) -> PredictionResultPayload:
        with_snapshot = payload.model_copy(update={"entry_snapshot": entry_snapshot})
        return _attach_session_metadata(
            with_snapshot,
            pro_race_tactic=pro_race_tactic,
        )

    candidate_tickets, source_path, bet_rating_win_probs, fallback_used, realtime_ml_diagnostics = (
        _resolve_primary_candidate_tickets_for_payload(
            detail=detail,
            ui_prediction_mode=ui_prediction_mode,
            params=params,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
            fallback_used=fallback_used,
        )
    )

    candidate_tickets = _apply_liquidity_hard_cap(candidates=candidate_tickets, params=params)
    circuit_open, fallback_telemetry = _register_fallback_event(fallback_used=fallback_used)
    feature_missing_rate = (
        compute_race_feature_missing_rate(detail.race_id)
        if realtime_ml_diagnostics.attempted and is_realtime_ml_inference_success(realtime_ml_diagnostics)
        else None
    )
    if circuit_open:
        logger.warning(
            "fallback サーキットブレーカーが開いたため見送り",
            race_id=detail.race_id,
            fallback_used=fallback_used,
            telemetry=fallback_telemetry,
        )
        return _finalize(
            _build_no_bet_payload(
                detail=detail,
                data_version=data_version,
                snapshot_at=snapshot_at,
                fallback_used=fallback_used,
                realtime_ml_diagnostics=realtime_ml_diagnostics,
                computed_minutes_before=computed_minutes_before,
                applied_minutes_before=applied_minutes_before,
                reason_code="FALLBACK_CIRCUIT_OPEN",
                reason=(
                    "フォールバック異常が閾値を超過したため自動停止"
                    f"(window={fallback_telemetry['window']},"
                    f"fallbacks={fallback_telemetry['recent_fallback_count']},"
                    f"consecutive={fallback_telemetry['consecutive_fallback_count']})"
                ),
                budget_per_race=budget_per_race,
                budget_per_day=budget_per_day,
                strategy_mode=strategy_mode,
                single_race_preset=single_race_preset_for_response,
                single_race_applied_options=single_race_applied_options,
            )
        )

    if candidate_tickets:
        return _finalize(
            _build_prediction_payload_from_resolved_candidates(
                detail=detail,
                data_version=data_version,
                snapshot_at=snapshot_at,
                fallback_used=fallback_used,
                realtime_ml_diagnostics=realtime_ml_diagnostics,
                computed_minutes_before=computed_minutes_before,
                applied_minutes_before=applied_minutes_before,
                candidate_tickets=candidate_tickets,
                source_path=source_path,
                bet_rating_win_probs=bet_rating_win_probs,
                params=params,
                strategy_mode=strategy_mode,
                single_race_preset_for_response=single_race_preset_for_response,
                single_race_applied_options=single_race_applied_options,
                objective_name=objective_name,
                show_wide_enabled=show_wide_enabled,
                grade_special_target=grade_special_target,
                ev_thresholds=ev_thresholds,
                budget_per_race=budget_per_race,
                budget_per_day=budget_per_day,
                budget_override=budget_override,
                max_tickets_override=max_tickets_override,
                runtime_odds_factor=runtime_odds_factor,
                runtime_slippage_rate=runtime_slippage_rate,
                runtime_minute_bucket=runtime_minute_bucket,
                runtime_correction_profile=runtime_correction_profile,
                pro_race_tactic=pro_race_tactic,
                feature_missing_rate=feature_missing_rate,
            )
        )

    return _finalize(
        _build_prediction_payload_odds_approximation_fallback(
            detail=detail,
            data_version=data_version,
            snapshot_at=snapshot_at,
            allow_fallback=allow_fallback,
            fallback_used=fallback_used,
            realtime_ml_diagnostics=realtime_ml_diagnostics,
            computed_minutes_before=computed_minutes_before,
            applied_minutes_before=applied_minutes_before,
            params=params,
            strategy_mode=strategy_mode,
            single_race_preset_for_response=single_race_preset_for_response,
            single_race_applied_options=single_race_applied_options,
            objective_name=objective_name,
            show_wide_enabled=show_wide_enabled,
            grade_special_target=grade_special_target,
            limited_release_mode=limited_release_mode,
            ev_thresholds=ev_thresholds,
            budget_per_race=budget_per_race,
            budget_per_day=budget_per_day,
            budget_override=budget_override,
            max_tickets_override=max_tickets_override,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
            pro_race_tactic=pro_race_tactic,
        )
    )


def _normalize_ml_win_probabilities(predictions: list[tuple[int, float]]) -> dict[int, float] | None:
    """ML 生スコアをレース内で正規化し、勝率周辺 (合計1) の辞書にする.

    チケット構成と同じ ``pred / sum(pred)`` であり、Plackett-Luce の強度としてそのまま使う。
    """
    total = sum(p for _, p in predictions)
    if total <= 1e-15:
        return None
    return {int(hn): float(p) / total for hn, p in predictions}


def _build_realtime_candidates(
    detail: RaceDetail,
    *,
    params: PortfolioParams,
    runtime_odds_factor: float = 1.0,
    runtime_slippage_rate: float | None = None,
    runtime_minute_bucket: str = "default",
    runtime_correction_profile: dict[str, float] | None = None,
    odds_observations: list[OddsObservation] | None = None,
) -> tuple[list[PredictionTicket] | None, RealtimeMlDiagnostics, dict[int, float] | None]:
    """リアルタイム ML 推論でチケット候補を生成する.

    戻り値の第3要素は、推論が成功し正規化可能なとき ML 由来の勝率辞書 (馬番 -> 周辺勝率、合計1)。
    失敗時は None。BET 総合スコアの Plackett-Luce と券の confidence を同一結合の周辺に揃えるために用いる。

    モデルが未保存・推論失敗・候補構成失敗時は (None, diagnostics, None) または ([], diagnostics, probs) を返す。
    """
    outcome = ml_predict_race(detail.race_id)
    if outcome.predictions is None:
        return (
            None,
            realtime_ml_diagnostics_inference_failed(
                failure_code=outcome.failure_code or "inference_failed",
                failure_message=outcome.failure_message,
                failure_detail_code=outcome.failure_detail_code,
                failure_detail_message=outcome.failure_detail_message,
            ),
            None,
        )
    if not outcome.predictions:
        return (
            None,
            realtime_ml_diagnostics_inference_failed(
                failure_code="empty_predictions",
                failure_message="推論結果の馬番リストが空である",
            ),
            None,
        )

    stage1_predictions = list(outcome.predictions)
    meta_weight_by_horse: dict[int, float] | None = None
    if params.meta_ev_separation_enabled:
        meta_separation = resolve_meta_ev_separation(
            detail,
            stage1_predictions,
            odds_observations=odds_observations,
            enabled=True,
            selection_weight_mode=params.meta_selection_weight_mode,
        )
        predictions = stage1_predictions
        if meta_separation is not None:
            meta_weight_by_horse = meta_separation.meta_scores_by_horse
    else:
        meta_adjusted = apply_meta_to_stage1_predictions(
            detail,
            stage1_predictions,
            odds_observations=odds_observations,
        )
        predictions = meta_adjusted if meta_adjusted is not None else stage1_predictions

    name_by_hn = {entry.horse_number: entry.horse_name for entry in detail.entries}
    pop_by_hn: dict[int, float | None] = {
        entry.horse_number: float(entry.popularity) if entry.popularity is not None else None
        for entry in detail.entries
    }
    observed_odds = odds_by_horse_number(odds_observations) if odds_observations else {}
    odds_by_hn: dict[int, float] = {}
    for entry in detail.entries:
        odds = observed_odds.get(entry.horse_number)
        if odds is None or odds <= 0:
            odds = float(entry.odds) if entry.odds is not None else 9999.0
        odds_by_hn[entry.horse_number] = odds

    total_pred = sum(p for _, p in predictions)
    if total_pred <= 0:
        return (
            None,
            realtime_ml_diagnostics_inference_failed(
                failure_code="prediction_sum_non_positive",
                failure_message="推論確率の合計が正でない",
            ),
            None,
        )

    ml_win_probs_for_rating = _normalize_ml_win_probabilities(stage1_predictions)

    runners: list[tuple[int, str, float, float, float | None]] = []
    sorted_preds = sorted(predictions, key=lambda x: x[1], reverse=True)[:10]
    for horse_number, pred_proba in sorted_preds:
        win_probability = pred_proba / total_pred
        odds = odds_by_hn.get(horse_number, 9999.0)
        if odds <= 0:
            continue
        runners.append(
            (
                horse_number,
                name_by_hn.get(horse_number, f"{horse_number}番"),
                win_probability,
                odds,
                pop_by_hn.get(horse_number),
            )
        )

    if not runners:
        return (
            None,
            realtime_ml_diagnostics_inference_failed(
                failure_code="no_valid_odds_runners",
                failure_message="有効な単勝オッズを持つ出走馬がなく、候補を構成できない",
            ),
            ml_win_probs_for_rating,
        )

    tickets = _build_ticket_candidates(
        race_id=detail.race_id,
        runners=runners,
        reason_suffix="リアルタイムML推論由来",
        params=params,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
        meta_weight_by_horse=meta_weight_by_horse,
    )
    if not tickets:
        return (
            [],
            realtime_ml_diagnostics_inference_ok(
                ticket_candidates_built=False,
                failure_code="empty_ticket_candidates",
                failure_message=EMPTY_TICKET_CANDIDATES_MESSAGE,
            ),
            ml_win_probs_for_rating,
        )
    return (
        tickets,
        realtime_ml_diagnostics_inference_ok(ticket_candidates_built=True),
        ml_win_probs_for_rating,
    )


class BetRecommendationRating(NamedTuple):
    """レース単位の BET 推奨の数値評価 (100点満点スコアと5段階星)."""

    score: int  # 100点満点の整数 (見送り等は 0)
    stars: int  # score を20点幅で量子化した表示用 (0〜5)


def _stars_from_bet_recommendation_score(score: int) -> int:
    """100点満点を5段階の星に写像する (1〜20→1 … 81〜100→5)。BET かつ score=0 は最弱帯として1。"""
    if score <= 0:
        return 1
    return min(5, max(1, (score + 19) // 20))


# ポートフォリオ総合スコア: 期待利益率・P(的中)・リスク(分散)の正規化と合成重み
# ev_total/total_stake が EV_EDGE_CAP を超えたら期待値項は満点扱い
_BET_RATING_EV_EDGE_CAP = 0.22
# 合計損益の標準偏差が total_stake に対しこの倍率程度になるとリスク項が大きく下がる目安
_BET_RATING_RISK_STD_FRAC = 0.55
# リスク正規化分母への加算 (小額で分母が過小にならないようにする)
_BET_RATING_RISK_STD_FLOOR_JPY = 400.0
_BET_RATING_W_EV = 0.38
_BET_RATING_W_PANY = 0.32
_BET_RATING_W_RISK = 0.30
# Plackett-Luce 着順シミュレーションの反復回数 (スコア安定性と計算量の妥協点)
_BET_RATING_MC_SAMPLES = 512


def _horse_to_bracket_from_race_detail(detail: RaceDetail) -> dict[int, int]:
    """出馬表から馬番→枠番の対応を得る (Plackett-Luce 着順から枠連的中判定に用いる)."""
    out: dict[int, int] = {}
    for e in detail.entries:
        hn = int(e.horse_number)
        bn = int(e.bracket_number)
        if hn > 0 and bn > 0:
            out[hn] = bn
    return out


def _win_probabilities_by_horse_from_race_detail(detail: RaceDetail) -> dict[int, float]:
    """単勝オッズの逆数正規化で、各馬の勝率(周辺)を推定する.

    ``_build_prediction_payload`` の当日オッズ近似と同じスケールである。
    """
    entries = [e for e in detail.entries if e.odds is not None]
    if not entries:
        return {}
    inv_sum = sum(1.0 / max(float(e.odds or 9999.0), 1.0) for e in entries)
    if inv_sum <= 0:
        inv_sum = float(len(entries))
    out: dict[int, float] = {}
    for e in entries:
        odds = float(e.odds if e.odds is not None else 9999.0)
        wp = (1.0 / max(odds, 1.0)) / inv_sum
        out[e.horse_number] = wp
    return out


def _normalize_race_win_probabilities(weights: dict[int, float]) -> dict[int, float]:
    """非負に切り、合計が 1 になるよう正規化する。無効時は空辞書。"""
    pos = {h: max(0.0, float(w)) for h, w in weights.items()}
    s = sum(pos.values())
    if s <= 1e-15:
        return {}
    return {h: w / s for h, w in pos.items()}


def _race_win_probs_cover_tickets(
    race_win_probs: dict[int, float],
    tickets: Sequence[PredictionTicket],
) -> bool:
    """ポートフォリオに登場する全馬番が勝率辞書に含まれること.

    ``frame_quinella`` の ``horse_number`` / ``horse_number_2`` は枠番であるため検査対象外とする。
    """
    for t in tickets:
        if t.bet_type == "frame_quinella":
            continue
        nums = [t.horse_number]
        if t.horse_number_2 is not None:
            nums.append(t.horse_number_2)
        if t.horse_number_3 is not None:
            nums.append(t.horse_number_3)
        for hn in nums:
            if hn not in race_win_probs:
                return False
    return True


def _portfolio_is_win_only_distinct_horses(tickets: Sequence[PredictionTicket]) -> bool:
    """全券が単勝かつ馬番が互いに異なる (排他的な的中の前提)。"""
    seen: set[int] = set()
    for t in tickets:
        if t.bet_type != "win":
            return False
        if t.horse_number in seen:
            return False
        seen.add(t.horse_number)
    return True


def _p_any_at_least_one_win_distinct_exclusive(
    tickets: Sequence[PredictionTicket],
    race_win_probs: dict[int, float],
) -> float:
    """単勝のみ・馬番重複なしのとき P(少なくとも1枚的中) = min(1, sum p_i)。"""
    s = sum(race_win_probs.get(t.horse_number, 0.0) for t in tickets)
    return max(0.0, min(1.0, s))


def _bet_rating_mc_seed(*, race_id: str, tickets: Sequence[PredictionTicket]) -> int:
    """プロセス間で再現可能な擬似乱数種 (hash 乱数化の影響を受けない)。"""
    parts = race_id.encode()
    for t in tickets:
        parts += b"|"
        sig = f"{t.bet_type},{t.horse_number},{t.horse_number_2},{t.horse_number_3},{t.recommended_bet_unit}"
        parts += sig.encode()
    return int(hashlib.sha256(parts).hexdigest()[:16], 16)


def _ticket_is_hit_for_ranking(
    ticket: PredictionTicket,
    rank: list[int],
    *,
    horse_to_bracket: dict[int, int] | None = None,
) -> bool:
    """確定着順 ``rank`` (先頭が1着) に対する的中判定。複勝・ワイドは3着以内。"""
    if not rank:
        return False
    top3 = set(rank[: min(3, len(rank))])
    top2 = rank[: min(2, len(rank))]
    if ticket.bet_type == "win":
        return rank[0] == ticket.horse_number
    if ticket.bet_type == "show":
        return ticket.horse_number in top3
    hn2 = ticket.horse_number_2
    if hn2 is None:
        return False
    if ticket.bet_type == "wide":
        return ticket.horse_number in top3 and hn2 in top3
    if ticket.bet_type == "frame_quinella":
        if not horse_to_bracket or len(top2) < 2:
            return False
        b_first = horse_to_bracket.get(top2[0])
        b_second = horse_to_bracket.get(top2[1])
        if b_first is None or b_second is None:
            return False
        brackets_finish = sorted((b_first, b_second))
        brackets_ticket = sorted((ticket.horse_number, hn2))
        return brackets_finish == brackets_ticket
    if ticket.bet_type == "quinella":
        return len(top2) >= 2 and {top2[0], top2[1]} == {ticket.horse_number, hn2}
    if ticket.bet_type == "exacta":
        return len(top2) >= 2 and top2[0] == ticket.horse_number and top2[1] == hn2
    hn3 = ticket.horse_number_3
    if hn3 is None:
        return False
    top3_list = rank[: min(3, len(rank))]
    if ticket.bet_type == "trio":
        return len(top3_list) >= 3 and set(top3_list) == {ticket.horse_number, hn2, hn3}
    if ticket.bet_type == "trifecta":
        return (
            len(top3_list) >= 3 and top3_list[0] == ticket.horse_number and top3_list[1] == hn2 and top3_list[2] == hn3
        )
    return False


def _ticket_profit_jpy_given_hit(ticket: PredictionTicket, hit: bool) -> float:
    """券の二点分布に基づく損益(円)。的中時払戻は ``eri * stake / p`` とする。"""
    stake = float(ticket.recommended_bet_unit)
    if not hit:
        return -stake
    p = max(1e-15, min(1.0, float(ticket.confidence)))
    eri = float(ticket.expected_return_index)
    return eri * stake / p - stake


def _portfolio_metrics_plackett_mc(
    tickets: Sequence[PredictionTicket],
    horse_weights: dict[int, float],
    *,
    p_any_override: float | None,
    rng: random.Random,
    n_samples: int = _BET_RATING_MC_SAMPLES,
    horse_to_bracket: dict[int, int] | None = None,
) -> tuple[float, float, float]:
    """Plackett-Luce 着順シミュレーションによる合計損益の平均・標準偏差と P(1枚以上).

    ``p_any_override`` を与えたとき (単勝のみ・馬番重複なし) は的中確率のみそちらを用い、
    期待値・分散はシミュレーション値を使う。
    """
    profits: list[float] = []
    any_hits: list[float] = []
    for _ in range(n_samples):
        rank = sample_plackett_luce_ranking(rng, horse_weights)
        total_p = 0.0
        any_hit = False
        for t in tickets:
            hit = _ticket_is_hit_for_ranking(t, rank, horse_to_bracket=horse_to_bracket)
            if hit:
                any_hit = True
            total_p += _ticket_profit_jpy_given_hit(t, hit)
        profits.append(total_p)
        any_hits.append(1.0 if any_hit else 0.0)
    n_f = float(n_samples)
    ev = sum(profits) / n_f
    var = sum((p - ev) ** 2 for p in profits) / n_f
    std = math.sqrt(max(0.0, var))
    p_any = max(0.0, min(1.0, p_any_override)) if p_any_override is not None else sum(any_hits) / n_f
    return ev, std, p_any


def _ticket_profit_mean_variance_jpy(ticket: PredictionTicket) -> tuple[float, float]:
    """1枚を二点分布とみなした損益(円)の期待値と分散.

    ``confidence`` を独立近似の的中確率、``expected_return_index`` を p と実効オッズ倍率の積とみなす。
    的中時の払戻総額を ``eri * stake / p`` とおき、不的中時は -stake とする。
    """
    stake = float(ticket.recommended_bet_unit)
    p = max(0.0, min(1.0, float(ticket.confidence)))
    eri = float(ticket.expected_return_index)
    mu = (eri - 1.0) * stake
    if p <= 1e-15:
        return -stake, 0.0
    profit_hit = eri * stake / p - stake
    profit_miss = -stake
    e2 = p * profit_hit * profit_hit + (1.0 - p) * profit_miss * profit_miss
    var = max(0.0, e2 - mu * mu)
    return mu, var


def _portfolio_p_at_least_one_hit_indep_approx(tickets: Sequence[PredictionTicket]) -> float:
    """券間独立近似での「少なくとも1枚が的中する確率」= 1 - Π(1 - p_i)。"""
    miss_all = 1.0
    for t in tickets:
        p = max(0.0, min(1.0, float(t.confidence)))
        miss_all *= 1.0 - p
    return max(0.0, min(1.0, 1.0 - miss_all))


def _portfolio_profit_mean_std_indep_approx(
    tickets: Sequence[PredictionTicket],
) -> tuple[float, float, float]:
    """独立近似での合計損益の期待(円)・分散・標準偏差。"""
    total_mu = 0.0
    total_var = 0.0
    total_stake = 0.0
    for t in tickets:
        mu_i, var_i = _ticket_profit_mean_variance_jpy(t)
        total_mu += mu_i
        total_var += var_i
        total_stake += float(t.recommended_bet_unit)
    std = math.sqrt(max(0.0, total_var))
    return total_mu, std, total_stake


def _composite_0_1_from_portfolio_metrics(
    ev_total_jpy: float,
    std_total_jpy: float,
    p_any_hit: float,
    total_stake_jpy: float,
) -> float:
    """期待利益率・独立近似P(的中)・低ボラティリティを 0〜1 に束ねて線形結合する。"""
    denom_stake = max(total_stake_jpy, 1.0)
    ev_edge = ev_total_jpy / denom_stake
    ev_norm = max(0.0, min(1.0, ev_edge / _BET_RATING_EV_EDGE_CAP))
    p_norm = max(0.0, min(1.0, p_any_hit))
    risk_denom = denom_stake * _BET_RATING_RISK_STD_FRAC + _BET_RATING_RISK_STD_FLOOR_JPY
    risk_norm = max(0.0, min(1.0, 1.0 - std_total_jpy / risk_denom))
    return _BET_RATING_W_EV * ev_norm + _BET_RATING_W_PANY * p_norm + _BET_RATING_W_RISK * risk_norm


def _compute_bet_recommendation_rating(
    *,
    race_id: str,
    tickets: Sequence[PredictionTicket],
    fallback_used: bool,
    race_win_probs: dict[int, float] | None = None,
    horse_to_bracket: dict[int, int] | None = None,
) -> BetRecommendationRating:
    """表示用チケットからレース単位の総合スコア(100点)と星(5段階)を算出する.

    チケットが空のときは (0, 0)。``decision`` が NO_BET でもチケットがあれば算出する。

    ``race_win_probs`` は呼び出し元が **ML 正規化周辺** または **オッズ逆数正規化** のいずれかを渡す。
    チケットの全馬番をカバーし正規化可能なときは **Plackett-Luce** で着順をモンテカルロし、
    同一レース内の結合構造に沿って合計損益の平均・標準偏差と P(少なくとも1枚的中) を推定する。

    全券が単勝かつ馬番が互いに異なるときは、排他性により
    ``P(少なくとも1枚的中) = min(1, sum p_i)`` を厳密に用い、期待値・ばらつきはシミュレーション値とする。

    勝率辞書が使えないときは従来どおり **券間独立近似** (周辺二点分布の和) にフォールバックする。

    API の **8 ``BetType``** (``frame_quinella`` を含む) を同一レース内で混在させて合成できる。
    枠連は ``horse_to_bracket`` により着順シミュレーション上の 1・2 着馬番を枠番へ写像して評価する。

    フォールバック経由の候補は ``raw`` を 1 段階下げる (星1段階控えめと同様)。
    """
    if not tickets:
        return BetRecommendationRating(score=0, stars=0)
    total_stake = sum(float(t.recommended_bet_unit) for t in tickets)

    norm_probs: dict[int, float] = {}
    if race_win_probs:
        norm_probs = _normalize_race_win_probabilities(race_win_probs)
    use_pl = bool(norm_probs) and _race_win_probs_cover_tickets(norm_probs, tickets)

    if use_pl:
        p_any_override: float | None = None
        if _portfolio_is_win_only_distinct_horses(tickets):
            p_any_override = _p_any_at_least_one_win_distinct_exclusive(tickets, norm_probs)
        rng = random.Random(_bet_rating_mc_seed(race_id=race_id, tickets=tickets))
        ev_total, std_total, p_any = _portfolio_metrics_plackett_mc(
            tickets,
            norm_probs,
            p_any_override=p_any_override,
            rng=rng,
            horse_to_bracket=horse_to_bracket,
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
    if fallback_used:
        raw = max(1.0, raw - 1.0)
    score = round((raw - 1.0) / 4.0 * 100)
    score = max(0, min(100, score))
    stars = _stars_from_bet_recommendation_score(score)
    return BetRecommendationRating(score=score, stars=stars)


def _build_no_bet_payload(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    fallback_used: bool,
    realtime_ml_diagnostics: RealtimeMlDiagnostics | None = None,
    computed_minutes_before: int | None,
    applied_minutes_before: int | None,
    reason_code: NoBetReasonCode,
    reason: str,
    budget_per_race: int,
    budget_per_day: int,
    strategy_mode: StrategyMode = "long_horizon",
    single_race_preset: SingleRacePresetKey | None = None,
    single_race_applied_options: SingleRaceOptionPreset | None = None,
    strategy_name: str = "portfolio_opt_nobet",
    source_path: Path | None = None,
) -> PredictionResultPayload:
    (
        reason_code_by_bet_type,
        reason_label_by_bet_type,
        reason_next_action_by_bet_type,
        reason_status_by_bet_type,
    ) = build_no_bet_reason_maps(reason_code)
    diag = realtime_ml_diagnostics if realtime_ml_diagnostics is not None else RealtimeMlDiagnostics()
    summary = PredictionStrategySummary(
        strategy_name=strategy_name,
        strategy_mode=strategy_mode,
        objective_name=_resolve_objective_name(strategy_mode=strategy_mode),
        n_tickets=0,
        total_recommended_bet=0,
        budget_per_race=budget_per_race,
        budget_per_day=budget_per_day,
        caution_message="本結果は参考情報であり、最終判断は利用者が行うこと",
        source_path=str(source_path) if source_path is not None else None,
    )
    return PredictionResultPayload(
        race_id=detail.race_id,
        prediction_version=f"pred_{uuid.uuid4().hex[:8]}",
        generated_at=_now_iso(),
        data_version=data_version,
        snapshot_at=snapshot_at,
        fallback_used=fallback_used,
        realtime_ml_diagnostics=diag,
        computed_minutes_before=computed_minutes_before,
        applied_minutes_before=applied_minutes_before,
        decision="NO_BET",
        no_bet_reason_code=reason_code,
        no_bet_reason_label=get_no_bet_reason_label(reason_code),
        no_bet_next_action=get_no_bet_next_action(reason_code),
        no_bet_reason_code_by_bet_type=reason_code_by_bet_type,
        no_bet_reason_label_by_bet_type=reason_label_by_bet_type,
        no_bet_next_action_by_bet_type=reason_next_action_by_bet_type,
        no_bet_status_by_bet_type=reason_status_by_bet_type,
        no_bet_reason=reason,
        tickets=[],
        reference_tickets=None,
        strategy_summary=summary,
        bet_recommendation_score=0,
        bet_recommendation_stars=0,
        prediction_confidence_score=0,
        prediction_confidence_stars=0,
        single_race_preset=single_race_preset,
        single_race_applied_options=single_race_applied_options,
    )
