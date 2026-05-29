"""per-user 予算プロファイル — app-db 正本 + TOML フォールバック."""

from __future__ import annotations

from dataclasses import dataclass

import structlog

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.app_db.users import get_admin_user_by_id
from vanguard.config import settings_user_budget_defaults
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()


@dataclass(frozen=True, slots=True)
class UserBudgetProfile:
    """執行層に注入するユーザー予算."""

    kelly_bankroll_jpy: int
    max_bet_per_race_jpy: int
    max_bet_per_day_jpy: int


def get_user_budget_profile(*, user_id: str, fallback_params: PortfolioParams | None = None) -> UserBudgetProfile:
    """users テーブルから予算を取得する. 未接続時は TOML / 既定値."""
    try:
        row = get_admin_user_by_id(user_id)
        if row is not None:
            return UserBudgetProfile(
                kelly_bankroll_jpy=row.kelly_bankroll_jpy,
                max_bet_per_race_jpy=row.max_bet_per_race_jpy,
                max_bet_per_day_jpy=row.max_bet_per_day_jpy,
            )
    except DbConnectionError:
        logger.debug("app-db 未接続のため TOML 予算にフォールバック", user_id=user_id)

    if fallback_params is not None:
        return UserBudgetProfile(
            kelly_bankroll_jpy=int(fallback_params.kelly_bankroll),
            max_bet_per_race_jpy=int(fallback_params.max_bet_per_race),
            max_bet_per_day_jpy=int(fallback_params.max_bet_per_day),
        )

    defaults = settings_user_budget_defaults
    return UserBudgetProfile(
        kelly_bankroll_jpy=defaults.kelly_bankroll_jpy,
        max_bet_per_race_jpy=defaults.max_bet_per_race_jpy,
        max_bet_per_day_jpy=defaults.max_bet_per_day_jpy,
    )


def overlay_user_budget_on_params(*, params: PortfolioParams, budget: UserBudgetProfile) -> PortfolioParams:
    """PortfolioParams に per-user 予算 3 項目を上書きする."""
    return params.model_copy(
        update={
            "kelly_bankroll": budget.kelly_bankroll_jpy,
            "max_bet_per_race": budget.max_bet_per_race_jpy,
            "max_bet_per_day": budget.max_bet_per_day_jpy,
        },
    )
