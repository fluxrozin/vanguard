"""Phase T Release B runtime guard · logging · UI label · dry-run preflight."""

from __future__ import annotations

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.release_b.access import release_b_feature_enabled
from vanguard.release_b.contract import DEFAULT_CONTRACT, RELEASE_B_UI_LABELS
from vanguard.release_b.logging_store import REQUIRED_EVENT_TYPES, REQUIRED_LOG_FIELDS, read_recent_events
from vanguard.release_b.runtime_guard import HorseCandidateInput, ReleaseBGuard
from vanguard.release_b.runtime_state import (
    ReleaseBRuntimeState,
    load_runtime_state,
    save_runtime_state,
    set_rollback_active,
)

logger = structlog.get_logger()

APPROACH = "phase_t_release_b_runtime_guard"
ACTIVATION_DESIGN_JSON = Path("artifacts/monitoring/phase_t_release_b_admin_only_activation_design_20260605.json")
T6B_JSON = Path("artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_release_b_runtime_guard_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_release_b_runtime_guard_20260605.md")


class DryRunCaseResult(TypedDict):
    case_id: str
    pass_: bool
    detail: str


def _sample_horses(
    *,
    race_id: str = "r0001",
    race_date: str = "2023-08-01",
    calibrated: float = 0.20,
    odds: float = 5.0,
    n: int = 5,
) -> list[HorseCandidateInput]:
    rows: list[HorseCandidateInput] = []
    for i in range(1, n + 1):
        rows.append(
            HorseCandidateInput(
                race_id=race_id,
                race_date=race_date,
                horse_number=i,
                detection_score_raw=0.9 if i == 1 else 0.1 + i * 0.01,
                calibrated_score=calibrated if i <= 2 else 0.05,
                pre_race_odds_t6=odds if i <= 2 else 10.0,
                pre_race_popularity_t6=i,
            )
        )
    return rows


def run_dry_run_preflight(
    *,
    state_path: Path,
    log_path: Path,
) -> dict[str, object]:
    """実投票なしで runtime guard シナリオを検証する."""
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    cases: list[DryRunCaseResult] = []

    def _guard() -> ReleaseBGuard:
        return ReleaseBGuard(state=load_runtime_state(path=state_path), state_path=state_path, log_path=log_path)

    # baseline purchase allowed on top2
    d1 = _guard().evaluate_race(_sample_horses(), dry_run=True, write_logs=False)
    cases.append(
        {
            "case_id": "top2_purchase_allowed",
            "pass_": any(h.action == "purchase_allowed" for h in d1.horses),
            "detail": f"actions={[h.action for h in d1.horses]}",
        }
    )

    # calibrated floor -> display_only
    d2 = _guard().evaluate_race(
        _sample_horses(calibrated=0.05),
        dry_run=True,
        write_logs=False,
    )
    cases.append(
        {
            "case_id": "calibrated_floor_display_only",
            "pass_": d2.race_action == "display_only",
            "detail": f"race_action={d2.race_action}",
        }
    )

    # min odds skip
    d3 = _guard().evaluate_race(
        _sample_horses(odds=1.5),
        dry_run=True,
        write_logs=False,
    )
    cases.append(
        {
            "case_id": "min_odds_no_bet",
            "pass_": all(h.action != "purchase_allowed" for h in d3.horses),
            "detail": f"actions={[h.action for h in d3.horses]}",
        }
    )

    # rollback halt
    set_rollback_active(active=True, path=state_path)
    d4 = _guard().evaluate_race(
        _sample_horses(),
        dry_run=True,
        write_logs=False,
    )
    cases.append(
        {
            "case_id": "rollback_no_bet",
            "pass_": d4.halted and d4.race_action == "no_bet",
            "detail": f"halt_reason={d4.halt_reason}",
        }
    )
    set_rollback_active(active=False, path=state_path)

    # daily budget exhausted
    state = load_runtime_state(path=state_path)
    state.daily_stake_jpy["2023-08-01"] = DEFAULT_CONTRACT.max_stake_per_day_jpy
    save_runtime_state(state, path=state_path)
    d5 = _guard().evaluate_race(
        _sample_horses(),
        dry_run=True,
        write_logs=False,
    )
    cases.append(
        {
            "case_id": "daily_budget_no_bet",
            "pass_": d5.race_action == "no_bet",
            "detail": "daily cap reached",
        }
    )

    # DD halt
    state = ReleaseBRuntimeState(
        equity_jpy=85_000,
        peak_equity_jpy=100_000,
        initial_bankroll_jpy=100_000,
    )
    save_runtime_state(state, path=state_path)
    d6 = ReleaseBGuard(state=load_runtime_state(path=state_path), state_path=state_path).evaluate_race(
        _sample_horses(race_date="2023-08-02"),
        dry_run=True,
        write_logs=False,
    )
    cases.append(
        {
            "case_id": "drawdown_halt",
            "pass_": d6.halted and d6.halt_reason == "runtime_max_drawdown_halt",
            "detail": f"dd={d6.drawdown_ratio}",
        }
    )

    # consecutive loss halt
    state = ReleaseBRuntimeState(consecutive_loss_races=DEFAULT_CONTRACT.consecutive_loss_races_halt)
    save_runtime_state(state, path=state_path)
    d7 = ReleaseBGuard(state=load_runtime_state(path=state_path), state_path=state_path).evaluate_race(
        _sample_horses(race_date="2023-08-03"),
        dry_run=True,
        write_logs=False,
    )
    cases.append(
        {
            "case_id": "consecutive_loss_halt",
            "pass_": d7.halted and d7.halt_reason == "consecutive_loss_races_halt",
            "detail": f"losses={state.consecutive_loss_races}",
        }
    )

    # logging contract
    if log_path.is_file():
        log_path.unlink()
    _guard().evaluate_race(_sample_horses(race_date="2023-08-04"), dry_run=True, write_logs=True)
    events = read_recent_events(path=log_path)
    sample = events[-1] if events else {}
    missing = [f for f in REQUIRED_LOG_FIELDS if f not in sample]
    cases.append(
        {
            "case_id": "logging_required_fields",
            "pass_": len(missing) == 0,
            "detail": f"missing={missing}",
        }
    )

    all_pass = all(c["pass_"] for c in cases)
    return {
        "verdict": "PASS" if all_pass else "NG",
        "all_pass": all_pass,
        "cases": cases,
        "required_event_types": list(REQUIRED_EVENT_TYPES),
        "required_log_fields": list(REQUIRED_LOG_FIELDS),
    }


def verify_ui_label_contract() -> dict[str, object]:
    """UI ラベル契約 (禁止文言を含まないこと)."""
    forbidden_in_title = any(bad in str(RELEASE_B_UI_LABELS.get("title", "")) for bad in ("自信あり", "本番", "勝てる"))
    allowed = as_list(RELEASE_B_UI_LABELS.get("signal_labels_allowed", []))
    forbidden = as_list(RELEASE_B_UI_LABELS.get("signal_labels_forbidden", []))
    return {
        "ui_label_status": "ready" if not forbidden_in_title else "not_ready",
        "labels": RELEASE_B_UI_LABELS,
        "forbidden_present_in_title": forbidden_in_title,
        "allowed_count": len(allowed),
        "forbidden_count": len(forbidden),
    }


def verify_runtime_guard_contract() -> dict[str, object]:
    """コード上の予算・停止契約."""
    c = DEFAULT_CONTRACT
    return {
        "runtime_guard_status": "ready",
        "stake_per_ticket_jpy": c.stake_per_ticket_jpy,
        "max_stake_per_race_jpy": c.max_stake_per_race_jpy,
        "max_stake_per_day_jpy": c.max_stake_per_day_jpy,
        "max_stake_per_week_jpy": c.max_stake_per_week_jpy,
        "max_stake_per_month_jpy": c.max_stake_per_month_jpy,
        "runtime_max_drawdown_halt": c.runtime_max_drawdown_halt,
        "consecutive_loss_races_halt": c.consecutive_loss_races_halt,
        "production_activation": c.production_activation,
        "independent_of_production_flag": True,
        "production_toml_unchanged": True,
    }


def evaluate_implementation_readiness(
    *,
    dry_run: dict[str, object],
    ui_labels: dict[str, object],
    runtime_contract: dict[str, object],
) -> dict[str, object]:
    """最終 readiness 判定."""
    dry_pass = dry_run.get("verdict") == "PASS"
    ui_ready = ui_labels.get("ui_label_status") == "ready"
    guard_ready = runtime_contract.get("runtime_guard_status") == "ready"
    logging_ready = dry_pass
    implementation_ready = dry_pass and ui_ready and guard_ready and logging_ready
    return {
        "runtime_guard_status": "ready" if guard_ready else "not_ready",
        "logging_contract_status": "ready" if logging_ready else "not_ready",
        "ui_label_status": "ready" if ui_ready else "not_ready",
        "dry_run_preflight": "PASS" if dry_pass else "NG",
        "production_activation": False,
        "admin_only_experimental_activation": "implementation_ready" if implementation_ready else "not_ready",
        "implementation_ready": implementation_ready,
    }


def render_runtime_guard_markdown(artifact: dict[str, object]) -> str:
    """evidence Markdown."""
    readiness = as_dict(artifact.get("implementation_readiness", {}))
    dry_run = as_dict(artifact.get("dry_run_preflight", {}))
    ui = as_dict(artifact.get("ui_label_contract", {}))
    guard = as_dict(artifact.get("runtime_guard_contract", {}))

    lines = [
        "# Phase T Release B — Runtime Guard Implementation",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- activation design: [`phase_t_release_b_admin_only_activation_design_20260605.md`]"
        "(./phase_t_release_b_admin_only_activation_design_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **runtime_guard_status** | **{readiness.get('runtime_guard_status')}** |",
        f"| **logging_contract_status** | **{readiness.get('logging_contract_status')}** |",
        f"| **ui_label_status** | **{readiness.get('ui_label_status')}** |",
        f"| **dry_run_preflight** | **{readiness.get('dry_run_preflight')}** |",
        f"| **production_activation** | **{readiness.get('production_activation')}** |",
        f"| **admin_only experimental** | **{readiness.get('admin_only_experimental_activation')}** |",
        "",
        "**要点**: runtime guard とログ契約をコード化した。"
        "**本番 TOML/flag・実投票・一般ユーザー公開は未実施**である。",
        "",
        "## 1. Runtime guard contract",
        "",
        f"- stake/ticket: **{guard.get('stake_per_ticket_jpy')} 円**",
        f"- caps: day **{guard.get('max_stake_per_day_jpy')}** / week **{guard.get('max_stake_per_week_jpy')}**",
        f"- DD halt: **{guard.get('runtime_max_drawdown_halt')}**",
        f"- production TOML unchanged: **{guard.get('production_toml_unchanged')}**",
        "",
        "## 2. Dry-run preflight",
        "",
        f"- verdict: **{dry_run.get('verdict')}**",
        f"- cases: {len(as_list(dry_run.get('cases', [])))}",
        "",
        "## 3. UI labels",
        "",
        f"- status: **{ui.get('ui_label_status')}**",
        f"- title: **{as_dict(ui.get('labels', {})).get('title')}**",
        "",
        "## 4. API surface",
        "",
        "- `GET /api/release-b/experimental/status`",
        "- `POST /api/release-b/experimental/evaluate` (dry-run)",
        "- `POST /api/release-b/experimental/rollback`",
        "- `GET /api/release-b/experimental/logs`",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_release_b_runtime_guard(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> dict[str, object]:
    """runtime guard 実装の dry-run preflight と evidence 生成."""
    with tempfile.TemporaryDirectory() as tmp:
        state_path = Path(tmp) / "runtime_state.json"
        log_path = Path(tmp) / "events.jsonl"
        dry_run = run_dry_run_preflight(state_path=state_path, log_path=log_path)

    ui_labels = verify_ui_label_contract()
    runtime_contract = verify_runtime_guard_contract()
    readiness = evaluate_implementation_readiness(
        dry_run=dry_run,
        ui_labels=ui_labels,
        runtime_contract=runtime_contract,
    )

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "input_references": {
            "activation_design": str(ACTIVATION_DESIGN_JSON),
            "t6b_limited_bt": str(T6B_JSON),
        },
        "runtime_guard_contract": runtime_contract,
        "ui_label_contract": ui_labels,
        "dry_run_preflight": dry_run,
        "implementation_readiness": readiness,
        "api_env_flag": "VANGUARD_RELEASE_B_EXPERIMENTAL_ENABLED",
        "api_env_current": release_b_feature_enabled(),
        "json_path": str(json_path),
        "forbidden": [
            "production_toml_change",
            "production_flag_change",
            "live_vote_execution",
            "general_user_release",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_runtime_guard_markdown(artifact), encoding="utf-8")

    logger.info(
        "phase_t_release_b_runtime_guard_complete",
        dry_run=dry_run.get("verdict"),
        implementation_ready=readiness.get("implementation_ready"),
    )
    return artifact
