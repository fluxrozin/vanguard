"""Release B dry-run activation 状態 (実投票なし)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_SCOPE

ActivationMode = Literal["dry_run"]


@dataclass
class DryRunActivationState:
    """dry-run activation 実行時状態."""

    active: bool
    activation_mode: ActivationMode
    real_betting: bool
    production_activation: bool
    admin_only_experimental_runtime: Literal["active", "inactive"]
    candidate_id: str
    policy_id: str
    release_scope: str
    activated_at: str
    last_verified_at: str


def default_activation_path() -> Path:
    from vanguard.config import settings_api

    return settings_api.release_b_dry_run_activation_path


def load_dry_run_activation(*, path: Path | None = None) -> DryRunActivationState | None:
    """activation 状態を読み込む。未起動なら None."""
    target = path or default_activation_path()
    if not target.is_file():
        return None
    data = json.loads(target.read_text(encoding="utf-8"))
    return DryRunActivationState(
        active=bool(data.get("active")),
        activation_mode="dry_run",
        real_betting=bool(data.get("real_betting", False)),
        production_activation=bool(data.get("production_activation", False)),
        admin_only_experimental_runtime=data.get("admin_only_experimental_runtime", "inactive"),
        candidate_id=str(data.get("candidate_id", CANDIDATE_ID)),
        policy_id=str(data.get("policy_id", POLICY_ID)),
        release_scope=str(data.get("release_scope", RELEASE_SCOPE)),
        activated_at=str(data.get("activated_at", "")),
        last_verified_at=str(data.get("last_verified_at", "")),
    )


def save_dry_run_activation(
    state: DryRunActivationState,
    *,
    path: Path | None = None,
) -> Path:
    """activation 状態を保存する."""
    target = path or default_activation_path()
    state.last_verified_at = datetime.now(UTC).isoformat()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(asdict(state), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


def activate_dry_run_runtime(*, path: Path | None = None) -> DryRunActivationState:
    """dry-run activation を active にする."""
    now = datetime.now(UTC).isoformat()
    state = DryRunActivationState(
        active=True,
        activation_mode="dry_run",
        real_betting=False,
        production_activation=DEFAULT_CONTRACT.production_activation,
        admin_only_experimental_runtime="active",
        candidate_id=CANDIDATE_ID,
        policy_id=POLICY_ID,
        release_scope=RELEASE_SCOPE,
        activated_at=now,
        last_verified_at=now,
    )
    save_dry_run_activation(state, path=path)
    return state


def deactivate_dry_run_runtime(*, path: Path | None = None) -> DryRunActivationState:
    """dry-run activation を停止する."""
    now = datetime.now(UTC).isoformat()
    state = DryRunActivationState(
        active=False,
        activation_mode="dry_run",
        real_betting=False,
        production_activation=DEFAULT_CONTRACT.production_activation,
        admin_only_experimental_runtime="inactive",
        candidate_id=CANDIDATE_ID,
        policy_id=POLICY_ID,
        release_scope=RELEASE_SCOPE,
        activated_at=now,
        last_verified_at=now,
    )
    save_dry_run_activation(state, path=path)
    return state
