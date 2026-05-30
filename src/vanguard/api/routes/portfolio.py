"""ポートフォリオ mutation preview / commit API (P17 Stage 1)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.portfolio_mutation import (
    PortfolioBudgetSnapshot,
    PortfolioMutationCommitRequest,
    PortfolioMutationCommitResponse,
    PortfolioMutationPreviewRequest,
    PortfolioMutationPreviewResponse,
)
from vanguard.services.dev_debug_service import attach_portfolio_budget_dev_debug, dev_debug_requested
from vanguard.services.portfolio_mutation_service import (
    commit_portfolio_mutation,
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
