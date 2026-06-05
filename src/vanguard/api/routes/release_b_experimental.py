"""Release B admin-only experimental API (実投票なし)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vanguard.analysis.object_coercion import as_list
from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.release_b_experimental import (
    ReleaseBEvaluateRequest,
    ReleaseBEvaluateResponse,
    ReleaseBHorseDecisionResponse,
    ReleaseBLogEventResponse,
    ReleaseBRollbackRequest,
    ReleaseBRollbackResponse,
    ReleaseBStatusResponse,
    ReleaseBUiLabelsResponse,
)
from vanguard.release_b.access import assert_release_b_admin_access, release_b_feature_enabled
from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_B_UI_LABELS, RELEASE_SCOPE
from vanguard.release_b.dry_run_activation import load_dry_run_activation
from vanguard.release_b.logging_store import read_recent_events
from vanguard.release_b.runtime_guard import HorseCandidateInput, ReleaseBGuard
from vanguard.release_b.runtime_state import load_runtime_state, set_rollback_active

router = APIRouter(prefix="/release-b/experimental", tags=["release-b-experimental"])


def _require_release_b_admin(user: Annotated[UserContext, Depends(get_current_user)]) -> UserContext:
    assert_release_b_admin_access(user)
    return user


@router.get("/status", response_model=ReleaseBStatusResponse)
def get_release_b_status(
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBStatusResponse:
    """Release B ガード状態と UI ラベル."""
    state = load_runtime_state()
    labels = ReleaseBUiLabelsResponse(
        title=str(RELEASE_B_UI_LABELS["title"]),
        subtitle=str(RELEASE_B_UI_LABELS["subtitle"]),
        disclaimer=str(RELEASE_B_UI_LABELS["disclaimer"]),
        budget_note=str(RELEASE_B_UI_LABELS["budget_note"]),
        signal_labels_allowed=[str(label) for label in as_list(RELEASE_B_UI_LABELS["signal_labels_allowed"])],
        signal_labels_forbidden=[str(label) for label in as_list(RELEASE_B_UI_LABELS["signal_labels_forbidden"])],
    )
    activation = load_dry_run_activation()
    return ReleaseBStatusResponse(
        enabled=release_b_feature_enabled(),
        release_scope=RELEASE_SCOPE,
        candidate_id=CANDIDATE_ID,
        policy_id=POLICY_ID,
        activation_mode="dry_run" if activation and activation.active else None,
        admin_only_experimental_runtime=(activation.admin_only_experimental_runtime if activation else "inactive"),
        production_activation=DEFAULT_CONTRACT.production_activation,
        rollback_active=state.rollback_active,
        halted_reason=state.halted_reason,
        equity_jpy=state.equity_jpy,
        drawdown_ratio=state.current_drawdown_ratio(),
        consecutive_loss_races=state.consecutive_loss_races,
        ui_labels=labels,
    )


@router.post("/evaluate", response_model=ReleaseBEvaluateResponse)
def post_release_b_evaluate(
    body: ReleaseBEvaluateRequest,
    _user: Annotated[UserContext, Depends(_require_release_b_admin)],
) -> ReleaseBEvaluateResponse:
    """レース候補のガード評価 (dry-run 固定 · 実投票なし)."""
    if not body.dry_run:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=403,
            detail={"code": "REAL_BETTING_FORBIDDEN", "message": "dry-run activation 中は実投票不可"},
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
