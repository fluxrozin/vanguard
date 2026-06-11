"""Dashboard v2 API (サーキットブレーカー monitor_only)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.circuit_breaker_state import BreakerStateResponse
from vanguard.services.circuit_breaker_state_service import get_breaker_state_response

router = APIRouter(prefix="/v2/dashboard", tags=["dashboard-v2"])


@router.get("/breaker-state", response_model=BreakerStateResponse)
def get_breaker_state(
    _user: Annotated[UserContext, Depends(get_current_user)],
    debug_snapshot: bool = False,
) -> BreakerStateResponse:
    """サーキットブレーカー運用状態 (monitor_only · 自動切替 OFF)."""
    return get_breaker_state_response(debug_snapshot=debug_snapshot)
