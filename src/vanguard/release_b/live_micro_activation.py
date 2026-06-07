"""Release B live micro 実験 activation (手動購入ログ · 自動投票なし)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, status

from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_SCOPE

ActivationMode = Literal["live_micro"]


@dataclass
class LiveMicroActivationState:
    """live micro 実験の実行時状態."""

    active: bool
    activation_mode: ActivationMode
    real_betting: bool
    manual_purchase_logging: bool
    production_activation: bool
    admin_only_experimental_runtime: Literal["active", "inactive"]
    candidate_id: str
    policy_id: str
    release_scope: str
    activated_at: str
    last_verified_at: str


def default_activation_path() -> Path:
    from vanguard.config import settings_api

    return settings_api.release_b_live_micro_activation_path


def load_live_micro_activation(*, path: Path | None = None) -> LiveMicroActivationState | None:
    """live micro activation 状態を読み込む。未起動なら None."""
    target = path or default_activation_path()
    if not target.is_file():
        return None
    data = json.loads(target.read_text(encoding="utf-8"))
    return LiveMicroActivationState(
        active=bool(data.get("active")),
        activation_mode="live_micro",
        real_betting=bool(data.get("real_betting", False)),
        manual_purchase_logging=bool(data.get("manual_purchase_logging", False)),
        production_activation=bool(data.get("production_activation", False)),
        admin_only_experimental_runtime=data.get("admin_only_experimental_runtime", "inactive"),
        candidate_id=str(data.get("candidate_id", CANDIDATE_ID)),
        policy_id=str(data.get("policy_id", POLICY_ID)),
        release_scope=str(data.get("release_scope", RELEASE_SCOPE)),
        activated_at=str(data.get("activated_at", "")),
        last_verified_at=str(data.get("last_verified_at", "")),
    )


def save_live_micro_activation(
    state: LiveMicroActivationState,
    *,
    path: Path | None = None,
) -> Path:
    """live micro activation 状態を保存する."""
    target = path or default_activation_path()
    state.last_verified_at = datetime.now(UTC).isoformat()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(asdict(state), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


def activate_live_micro_runtime(*, path: Path | None = None) -> LiveMicroActivationState:
    """live micro 実験を active にする (手動購入ログのみ · 自動投票なし)."""
    now = datetime.now(UTC).isoformat()
    state = LiveMicroActivationState(
        active=True,
        activation_mode="live_micro",
        real_betting=False,
        manual_purchase_logging=True,
        production_activation=DEFAULT_CONTRACT.production_activation,
        admin_only_experimental_runtime="active",
        candidate_id=CANDIDATE_ID,
        policy_id=POLICY_ID,
        release_scope=RELEASE_SCOPE,
        activated_at=now,
        last_verified_at=now,
    )
    save_live_micro_activation(state, path=path)
    return state


def deactivate_live_micro_runtime(*, path: Path | None = None) -> LiveMicroActivationState:
    """live micro 実験を停止する."""
    now = datetime.now(UTC).isoformat()
    state = LiveMicroActivationState(
        active=False,
        activation_mode="live_micro",
        real_betting=False,
        manual_purchase_logging=False,
        production_activation=DEFAULT_CONTRACT.production_activation,
        admin_only_experimental_runtime="inactive",
        candidate_id=CANDIDATE_ID,
        policy_id=POLICY_ID,
        release_scope=RELEASE_SCOPE,
        activated_at=now,
        last_verified_at=now,
    )
    save_live_micro_activation(state, path=path)
    return state


def require_live_micro_active(*, path: Path | None = None) -> LiveMicroActivationState:
    """live micro が active でない場合は 403 を返す."""
    state = load_live_micro_activation(path=path)
    if state is None or not state.active or not state.manual_purchase_logging:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "LIVE_MICRO_INACTIVE",
                "message": "live micro 実験が有効化されていない",
            },
        )
    return state
