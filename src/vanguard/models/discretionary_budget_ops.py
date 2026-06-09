"""裁量予算 vessel API モデル (DEV-4 · 本格統計から隔離)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DiscretionaryBudgetWeekSnapshot(BaseModel):
    """週次裁量予算の使用状況 (参照のみ · 本格モード統計に混ぜない)."""

    week_label: str
    cap_jpy: int = Field(ge=0)
    used_jpy: int = Field(ge=0)
    remaining_jpy: int = Field(ge=0)
    n_bets: int = Field(ge=0)
    fraction: float = Field(ge=0.0, le=1.0)
    reference_bankroll_jpy: int = Field(ge=0)
    isolated_vessel: bool = True


class DiscretionaryBetRecordRequest(BaseModel):
    """裁量購入の記録リクエスト (ledger のみ · 本格予測経路とは分離)."""

    week_label: str = Field(min_length=7, max_length=8, pattern=r"^\d{4}w\d{2}$")
    race_id: str = Field(min_length=12, max_length=12)
    bet_type: str = Field(min_length=1)
    bet_amount_jpy: int = Field(gt=0)
    profit_jpy: int | None = None
    note: str = ""


class DiscretionaryBetRecordResponse(BaseModel):
    """記録済み裁量購入."""

    recorded_at: str
    week_label: str
    race_id: str
    bet_type: str
    bet_amount_jpy: int
    profit_jpy: int | None = None
    loss_class: str
    note: str = ""
