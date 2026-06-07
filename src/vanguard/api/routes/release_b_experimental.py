"""Release B admin-only experimental API (実投票なし · live micro は手動ログのみ)."""

from __future__ import annotations

from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, HTTPException

from vanguard.analysis.object_coercion import as_list
from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.release_b_experimental import (
    ReleaseBEvaluateRequest,
    ReleaseBEvaluateResponse,
    ReleaseBHorseDecisionResponse,
    ReleaseBLiveMicroActivationResponse,
    ReleaseBLogEventResponse,
    ReleaseBManualPurchaseRequest,
    ReleaseBManualPurchaseResponse,
    ReleaseBRollbackRequest,
    ReleaseBRollbackResponse,
    ReleaseBStatusResponse,
    ReleaseBUiLabelsResponse,
)
from vanguard.release_b.access import assert_release_b_admin_access, release_b_feature_enabled
from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_B_UI_LABELS, RELEASE_SCOPE
from vanguard.release_b.dry_run_activation import load_dry_run_activation
from vanguard.release_b.live_micro_activation import (
    activate_live_micro_runtime,
    load_live_micro_activation,
    require_live_micro_active,
)
from vanguard.release_b.logging_store import read_recent_events
from vanguard.release_b.runtime_guard import HorseCandidateInput, ReleaseBGuard
from vanguard.release_b.runtime_state import load_runtime_state, set_rollback_active

router = APIRouter(prefix="/release-b/experimental", tags=["release-b-experimental"])


def _require_release_b_admin(user: Annotated[UserContext, Depends(get_current_user)]) -> UserContext:
    assert_release_b_admin_access(user)
    return user


def _ui_labels() -> ReleaseBUiLabelsResponse:
    return ReleaseBUiLabelsResponse(
        title=str(RELEASE_B_UI_LABELS["title"]),
        subtitle=str(RELEASE_B_UI_LABELS["subtitle"]),
        disclaimer=str(RELEASE_B_UI_LABELS["disclaimer"]),
        budget_note=str(RELEASE_B_UI_LABELS["budget_note"]),
        signal_labels_allowed=[str(label) for label in as_list(RELEASE_B_UI_LABELS["signal_labels_allowed"])],
        signal_labels_forbidden=[str(label) for label in as_list(RELEASE_B_UI_LABELS["signal_labels_forbidden"])],
    )


def _resolve_activation_mode() -> tuple[str | None, str, bool]:
    live_micro = load_live_micro_activation()
    if live_micro and live_micro.active:
        return (
            live_micro.activation_mode,
            live_micro.admin_only_experimental_runtime,
            live_micro.manual_purchase_logging,
        )
    dry_run = load_dry_run_activation()
    if dry_run and dry_run.active:
        return dry_run.activation_mode, dry_run.admin_only_experimental_runtime, False
    return None, "inactive", False


@router.get("/status", response_model=ReleaseBStatusResponse)
def get_release_b_status(
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBStatusResponse:
    """Release B ガード状態と UI ラベル."""
    state = load_runtime_state()
    activation_mode, admin_runtime, manual_logging = _resolve_activation_mode()
    return ReleaseBStatusResponse(
        enabled=release_b_feature_enabled(),
        release_scope=RELEASE_SCOPE,
        candidate_id=CANDIDATE_ID,
        policy_id=POLICY_ID,
        activation_mode=activation_mode,
        admin_only_experimental_runtime=admin_runtime,
        manual_purchase_logging=manual_logging,
        production_activation=DEFAULT_CONTRACT.production_activation,
        rollback_active=state.rollback_active,
        halted_reason=state.halted_reason,
        equity_jpy=state.equity_jpy,
        drawdown_ratio=state.current_drawdown_ratio(),
        consecutive_loss_races=state.consecutive_loss_races,
        ui_labels=_ui_labels(),
    )


@router.post("/evaluate", response_model=ReleaseBEvaluateResponse)
def post_release_b_evaluate(
    body: ReleaseBEvaluateRequest,
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBEvaluateResponse:
    """レース候補のガード評価 (dry-run 固定 · 実投票なし)."""
    if not body.dry_run:
        raise HTTPException(
            status_code=403,
            detail={"code": "REAL_BETTING_FORBIDDEN", "message": "evaluate は dry-run 固定 · 自動投票不可"},
        )
    guard = ReleaseBGuard()
    horses = [
        HorseCandidateInput(
            race_id=body.race_id,
            race_date=body.race_date,
            horse_number=h.horse_number,
            detection_score_raw=h.detection_score_raw,
            calibrated_score=h.calibrated_score,
            pre_race_odds_t6=h.pre_race_odds_t6,
            pre_race_popularity_t6=h.pre_race_popularity_t6,
            residual_lift=h.residual_lift,
        )
        for h in body.horses
    ]
    decision = guard.evaluate_race(horses, dry_run=body.dry_run, write_logs=True)
    return ReleaseBEvaluateResponse(
        race_id=decision.race_id,
        race_date=decision.race_date,
        policy_id=decision.policy_id,
        rollback_active=decision.rollback_active,
        halted=decision.halted,
        halt_reason=decision.halt_reason,
        race_action=decision.race_action,
        horses=[
            ReleaseBHorseDecisionResponse(
                horse_number=h.horse_number,
                action=h.action,
                skip_rule_id=h.skip_rule_id,
                skip_reason=h.skip_reason,
                bet_amount_jpy=h.bet_amount_jpy,
                detection_score_raw=h.detection_score_raw,
                calibrated_score=h.calibrated_score,
                pre_race_odds_t6=h.pre_race_odds_t6,
            )
            for h in decision.horses
        ],
        total_bet_jpy=decision.total_bet_jpy,
        daily_stake_after_jpy=decision.daily_stake_after_jpy,
        equity_jpy=decision.equity_jpy,
        drawdown_ratio=decision.drawdown_ratio,
        dry_run=body.dry_run,
    )


@router.post("/activate-live-micro", response_model=ReleaseBLiveMicroActivationResponse)
def post_release_b_activate_live_micro(
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBLiveMicroActivationResponse:
    """live micro 実験を有効化する (手動購入ログ · 自動投票なし)."""
    state = activate_live_micro_runtime()
    return ReleaseBLiveMicroActivationResponse(
        active=state.active,
        activation_mode=state.activation_mode,
        manual_purchase_logging=state.manual_purchase_logging,
        real_betting=state.real_betting,
        production_activation=state.production_activation,
        admin_only_experimental_runtime=state.admin_only_experimental_runtime,
        activated_at=state.activated_at,
    )


@router.post("/manual-purchase", response_model=ReleaseBManualPurchaseResponse)
def post_release_b_manual_purchase(
    body: ReleaseBManualPurchaseRequest,
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBManualPurchaseResponse:
    """管理者の手動購入を JSONL に記録する (JRA 投票は人手 · API はログのみ)."""
    require_live_micro_active()
    phase = cast(Literal["submitted", "result"], body.phase)
    guard = ReleaseBGuard()
    try:
        result = guard.record_manual_purchase(
            race_id=body.race_id,
            race_date=body.race_date,
            horse_number=body.horse_number,
            bet_amount_jpy=body.bet_amount_jpy,
            bet_type=body.bet_type,
            detection_score_raw=body.detection_score_raw,
            calibrated_score=body.calibrated_score,
            pre_race_odds_t6=body.pre_race_odds_t6,
            phase=phase,
            pre_race_popularity_t6=body.pre_race_popularity_t6,
            payout_jpy=body.payout_jpy,
            is_hit=body.is_hit,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "MANUAL_PURCHASE_REJECTED", "message": str(exc)},
        ) from exc
    return ReleaseBManualPurchaseResponse(
        race_id=result.race_id,
        race_date=result.race_date,
        horse_number=result.horse_number,
        phase=result.phase,
        bet_amount_jpy=result.bet_amount_jpy,
        daily_stake_after_jpy=result.daily_stake_after_jpy,
        equity_jpy=result.equity_jpy,
        drawdown_ratio=result.drawdown_ratio,
        halted=result.halted,
        halt_reason=result.halt_reason,
    )


@router.post("/rollback", response_model=ReleaseBRollbackResponse)
def post_release_b_rollback(
    body: ReleaseBRollbackRequest,
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBRollbackResponse:
    """即時 rollback スイッチ."""
    state = set_rollback_active(active=body.active)
    return ReleaseBRollbackResponse(
        rollback_active=state.rollback_active,
        halted_reason=state.halted_reason,
    )


@router.get("/logs", response_model=ReleaseBLogEventResponse)
def get_release_b_logs(
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBLogEventResponse:
    """直近 experimental ログ."""
    return ReleaseBLogEventResponse(events=read_recent_events(limit=50))
