"""ポートフォリオ mutation preview / commit API (P17 Stage 1)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from vanguard.analysis.discretionary_budget import DiscretionaryBudgetError
from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user, require_active_admin
from vanguard.models.auto_halt_ops import (
    AutoHaltMonitoringSnapshot,
    AutoHaltReleaseRequest,
    AutoHaltReleaseResponse,
)
from vanguard.models.discretionary_budget_ops import (
    DiscretionaryBetRecordRequest,
    DiscretionaryBetRecordResponse,
    DiscretionaryBudgetWeekSnapshot,
)
from vanguard.models.portfolio_mutation import (
    PortfolioBudgetSnapshot,
    PortfolioMutationCommitRequest,
    PortfolioMutationCommitResponse,
    PortfolioMutationPreviewRequest,
    PortfolioMutationPreviewResponse,
    WeeklyKellySyncInfo,
)
from vanguard.services.auto_halt_monitoring_service import (
    get_auto_halt_monitoring_snapshot,
    record_auto_halt_release,
)
from vanguard.services.dev_debug_service import attach_portfolio_budget_dev_debug, dev_debug_requested
from vanguard.services.discretionary_budget_service import (
    get_discretionary_budget_snapshot,
    record_discretionary_bet_for_user,
)
from vanguard.services.portfolio_mutation_service import (
    commit_portfolio_mutation,
    get_latest_weekly_kelly_sync,
    get_portfolio_budget_snapshot,
    preview_portfolio_mutation,
)

router = APIRouter(tags=["portfolio"])


@router.get("/portfolio/budget", response_model=PortfolioBudgetSnapshot)
def get_portfolio_budget(
    request: Request,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PortfolioBudgetSnapshot:
    """有効な PRO 予算設定 (auth user 自身の予算) を返す."""
    snapshot = get_portfolio_budget_snapshot(user_id=user.user_id)
    if dev_debug_requested(request):
        return attach_portfolio_budget_dev_debug(snapshot)
    return snapshot


@router.post("/portfolio/mutation/preview", response_model=PortfolioMutationPreviewResponse)
def post_portfolio_mutation_preview(
    body: PortfolioMutationPreviewRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PortfolioMutationPreviewResponse:
    """パラメータ変更の影響プレビューを計算する (auth user 自身の予算)."""
    try:
        return preview_portfolio_mutation(body, user_id=user.user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "MUTATION_PREVIEW_INVALID", "message": str(exc), "details": {}},
        ) from exc


@router.get("/portfolio/weekly-kelly-sync", response_model=WeeklyKellySyncInfo)
def get_portfolio_weekly_kelly_sync(
    _user: Annotated[UserContext, Depends(get_current_user)],
) -> WeeklyKellySyncInfo:
    """直近週次 JSON の ``kelly_bankroll_recommendation`` を返す (参照のみ)."""
    return get_latest_weekly_kelly_sync()


@router.get("/portfolio/auto-halt/monitoring", response_model=AutoHaltMonitoringSnapshot)
def get_portfolio_auto_halt_monitoring(
    _user: Annotated[UserContext, Depends(get_current_user)],
) -> AutoHaltMonitoringSnapshot:
    """auto-halt 監視スナップショット (自動停止は行わない)."""
    return get_auto_halt_monitoring_snapshot()


@router.post("/portfolio/auto-halt/release", response_model=AutoHaltReleaseResponse)
def post_portfolio_auto_halt_release(
    body: AutoHaltReleaseRequest,
    admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AutoHaltReleaseResponse:
    """halt 解除の手動記録 (管理者・運用証跡)."""
    try:
        return record_auto_halt_release(request=body, released_by=admin.email)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "AUTO_HALT_RELEASE_INVALID", "message": str(exc), "details": {}},
        ) from exc


@router.get(
    "/portfolio/discretionary-budget/{week_label}",
    response_model=DiscretionaryBudgetWeekSnapshot,
)
def get_portfolio_discretionary_budget(
    week_label: str,
    _user: Annotated[UserContext, Depends(get_current_user)],
) -> DiscretionaryBudgetWeekSnapshot:
    """週次裁量予算 vessel の使用状況 (本格統計から隔離 · 参照のみ)."""
    return get_discretionary_budget_snapshot(week_label=week_label)


@router.post(
    "/portfolio/discretionary-budget/record",
    response_model=DiscretionaryBetRecordResponse,
)
def post_portfolio_discretionary_budget_record(
    body: DiscretionaryBetRecordRequest,
    _user: Annotated[UserContext, Depends(get_current_user)],
) -> DiscretionaryBetRecordResponse:
    """裁量購入を ledger に記録する (本格モード統計に混ぜない)."""
    try:
        return record_discretionary_bet_for_user(request=body)
    except DiscretionaryBudgetError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "DISCRETIONARY_BUDGET_EXCEEDED", "message": str(exc), "details": {}},
        ) from exc


@router.post("/portfolio/mutation/commit", response_model=PortfolioMutationCommitResponse)
def post_portfolio_mutation_commit(
    body: PortfolioMutationCommitRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PortfolioMutationCommitResponse:
    """preview_hash 検証後に mutation を確定する (auth user 自身の予算)."""
    try:
        return commit_portfolio_mutation(body, user_id=user.user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "MUTATION_COMMIT_REJECTED", "message": str(exc), "details": {}},
        ) from exc
