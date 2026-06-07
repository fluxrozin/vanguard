"""Phase T Release B live micro 実験 readiness ゲート."""

from __future__ import annotations

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.phase_t_release_b_dry_run_activation import (
    CheckResult,
    verify_admin_access_control,
    verify_frontend_surface,
    verify_prerequisites,
    verify_production_unchanged,
)
from vanguard.analysis.phase_t_release_b_dry_run_log_review import verify_activation_prerequisite
from vanguard.analysis.phase_t_release_b_runtime_guard import run_dry_run_preflight
from vanguard.release_b.contract import CANDIDATE_ID, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.live_micro_activation import activate_live_micro_runtime, load_live_micro_activation

logger = structlog.get_logger()

APPROACH = "phase_t_release_b_live_micro_experiment_readiness"
LOG_REVIEW_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_log_review_20260605.json")
DRY_RUN_ACTIVATION_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_release_b_live_micro_experiment_readiness_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_release_b_live_micro_experiment_readiness_20260608.md")

LIVE_MICRO_FIXED: dict[str, object] = {
    "activation_mode": "live_micro",
    "real_betting_automation": False,
    "manual_purchase_logging": True,
    "user_scope": "admin_only",
    "candidate": CANDIDATE_ID,
    "policy": POLICY_ID,
    "budget_guard": True,
    "stop_loss_guard": True,
    "rollback": True,
    "logging": "jsonl_full",
    "ui_label": "experimental_research",
    "public_exposure": False,
    "production_flag": False,
}


class ReadinessVerdict(TypedDict):
    live_micro_experiment_readiness: str
    release_b_live_micro_activation: str
    real_betting_automation: bool
    production_activation: bool
    manual_purchase_logging: bool


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))


def verify_log_review_prerequisite() -> dict[str, object]:
    """dry-run log review が PASS かつ live readiness allowed であること."""
    review_json = _load_json(LOG_REVIEW_JSON)
    gate = as_dict(review_json.get("gate_verdict"))
    activation_prereq = verify_activation_prerequisite()
    checks = {
        "log_review_pass": gate.get("dry_run_log_review") == "PASS",
        "live_readiness_allowed": gate.get("live_micro_experiment_readiness") == "allowed",
        "real_betting_false": gate.get("real_betting") is False,
        "activation_prerequisite_ok": activation_prereq.get("ok") is True,
    }
    violations = [key for key, ok in checks.items() if not ok]
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
        "log_review_json": str(LOG_REVIEW_JSON),
        "review_summary": as_dict(as_dict(review_json.get("log_review")).get("summary")),
    }


def run_readiness_verification(
    *,
    state_path: Path,
    log_path: Path,
    activation_path: Path,
) -> dict[str, object]:
    """live micro readiness 確認項目を一括実行する."""
    checks: list[CheckResult] = []

    log_review = verify_log_review_prerequisite()
    checks.append(
        {
            "check_id": "log_review_prerequisite_ok",
            "pass_": bool(log_review.get("ok")),
            "detail": ",".join(cast(list[str], log_review.get("violations", []))) or "ok",
        }
    )

    prereq = verify_prerequisites()
    checks.append(
        {
            "check_id": "design_prerequisites_ok",
            "pass_": bool(prereq.get("ok")),
            "detail": ",".join(cast(list[str], prereq.get("violations", []))) or "ok",
        }
    )

    checks.extend(verify_admin_access_control())
    checks.extend(verify_frontend_surface())

    dry_run = run_dry_run_preflight(state_path=state_path, log_path=log_path)
    for case_obj in as_list(dry_run.get("cases", [])):
        case = as_dict(case_obj)
        checks.append(
            {
                "check_id": f"runtime_{case.get('case_id', 'unknown')}",
                "pass_": bool(case.get("pass_")),
                "detail": str(case.get("detail", "")),
            }
        )

    production = verify_production_unchanged()
    checks.append(
        {
            "check_id": "production_toml_recorded",
            "pass_": bool(production.get("production_toml_exists")),
            "detail": str(production.get("production_toml_sha256", ""))[:16],
        }
    )
    checks.append(
        {
            "check_id": "production_activation_false",
            "pass_": bool(production.get("production_flag_unchanged")),
            "detail": f"production_activation={production.get('production_activation')}",
        }
    )

    all_pass = all(c["pass_"] for c in checks)
    activation_state = None
    if all_pass:
        activation_state = activate_live_micro_runtime(path=activation_path)
    else:
        loaded = load_live_micro_activation(path=activation_path)
        if loaded and loaded.active:
            checks.append(
                {
                    "check_id": "stale_activation_detected",
                    "pass_": False,
                    "detail": "prior active state remains; not re-activated",
                }
            )
            all_pass = False

    return {
        "verdict": "PASS" if all_pass else "NG",
        "all_pass": all_pass,
        "checks": checks,
        "log_review_prerequisite": log_review,
        "design_prerequisites": prereq,
        "dry_run_preflight": dry_run,
        "production_unchanged": production,
        "activation_state": (
            {
                "active": activation_state.active,
                "activation_mode": activation_state.activation_mode,
                "real_betting": activation_state.real_betting,
                "manual_purchase_logging": activation_state.manual_purchase_logging,
                "production_activation": activation_state.production_activation,
                "admin_only_experimental_runtime": activation_state.admin_only_experimental_runtime,
                "activated_at": activation_state.activated_at,
            }
            if activation_state
            else None
        ),
    }


def evaluate_readiness_verdict(verification: dict[str, object]) -> ReadinessVerdict:
    """完了判定を返す."""
    all_pass = verification.get("all_pass") is True
    state = as_dict(verification.get("activation_state"))
    active = state.get("active") is True
    return {
        "live_micro_experiment_readiness": "ready" if all_pass else "blocked",
        "release_b_live_micro_activation": "PASS" if all_pass else "NG",
        "real_betting_automation": False,
        "production_activation": False,
        "manual_purchase_logging": bool(state.get("manual_purchase_logging")) if active else False,
    }


def render_live_micro_readiness_markdown(artifact: dict[str, object]) -> str:
    """evidence Markdown."""
    verdict = as_dict(artifact.get("readiness_verdict"))
    fixed = as_dict(artifact.get("live_micro_fixed", {}))
    verification = as_dict(artifact.get("verification"))
    production = as_dict(artifact.get("production_unchanged"))
    log_review = as_dict(artifact.get("log_review_prerequisite"))

    lines = [
        "# Phase T Release B — Live Micro Experiment Readiness",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- 前提: [`phase_t_release_b_dry_run_log_review_20260605.md`]"
        "(./phase_t_release_b_dry_run_log_review_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **live_micro_experiment_readiness** | **{verdict.get('live_micro_experiment_readiness')}** |",
        f"| **release_b_live_micro_activation** | **{verdict.get('release_b_live_micro_activation')}** |",
        f"| **real_betting_automation** | **{verdict.get('real_betting_automation')}** |",
        f"| **manual_purchase_logging** | **{verdict.get('manual_purchase_logging')}** |",
        f"| **production_activation** | **{verdict.get('production_activation')}** |",
        "",
        "**要点**: dry-run 監査 PASS 後、**管理者限定 · 手動購入ログ** の live micro 実験へ進める。",
        "**自動投票 · 一般公開 · 本番 TOML/flag 変更は未実施**である。",
        "",
        "## 1. 前提ゲート",
        "",
        f"- dry-run log review: **{as_dict(log_review.get('checks')).get('log_review_pass')}**",
        f"- live readiness (log review): **{as_dict(log_review.get('checks')).get('live_readiness_allowed')}**",
        f"- log events (dry-run): **{as_dict(log_review.get('review_summary')).get('event_count', '—')}**",
        "",
        "## 2. live micro 運用契約",
        "",
        f"- activation_mode: **{fixed.get('activation_mode')}**",
        f"- candidate: **{fixed.get('candidate')}**",
        f"- policy: **{fixed.get('policy')}**",
        f"- user_scope: **{fixed.get('user_scope')}**",
        "- evaluate API: **dry-run 固定** (自動投票不可)",
        "- manual-purchase API: **live micro active 時のみ** (JRA 投票は人手)",
        "- budget/stop-loss/rollback/logging: **有効**",
        "",
        "## 3. 確認項目",
        "",
        f"- verification verdict: **{verification.get('verdict')}**",
        f"- checks: {len(as_list(verification.get('checks', [])))}",
        "",
        "確認内容:",
        "",
        "1. dry-run log review = PASS · live_micro_experiment_readiness = allowed",
        "2. 管理者のみ `/dev/release-b-experimental` と API を利用できる",
        "3. `POST /api/release-b/experimental/activate-live-micro` で live micro を有効化",
        "4. `POST /api/release-b/experimental/manual-purchase` で手動購入を JSONL 記録",
        "5. evaluate API は引き続き dry-run 固定 (real_betting_automation=false)",
        "6. 本番 TOML/flag は変更していない",
        "",
        "## 4. 本番設定の非変更",
        "",
        f"- portfolio TOML: `{production.get('production_toml_path')}`",
        f"- sha256 (記録): `{str(production.get('production_toml_sha256', ''))[:16]}…`",
        f"- production_activation: **{production.get('production_activation')}**",
        "",
        "## 5. 次の運用",
        "",
        "1. 開催日に evaluate (dry-run) → ガード OK の馬のみ人手で購入",
        "2. `manual-purchase` で submitted / result を記録",
        "3. 日次で JSONL 完全性・予算・rollback を確認",
        "4. Release C (T-G6) は別工程 · 新 sealed holdout 必須",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_release_b_live_micro_experiment_readiness(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    activation_path: Path | None = None,
) -> dict[str, object]:
    """live micro readiness 検証と evidence 生成."""
    from vanguard.config import settings_api

    act_path = activation_path or settings_api.release_b_live_micro_activation_path

    with tempfile.TemporaryDirectory() as tmp:
        state_path = Path(tmp) / "runtime_state.json"
        log_path = Path(tmp) / "events.jsonl"
        verification = run_readiness_verification(
            state_path=state_path,
            log_path=log_path,
            activation_path=act_path,
        )

    verdict = evaluate_readiness_verdict(verification)
    production = verify_production_unchanged()
    log_review = verify_log_review_prerequisite()

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "release_scope": RELEASE_SCOPE,
        "live_micro_fixed": LIVE_MICRO_FIXED,
        "input_references": {
            "dry_run_log_review": str(LOG_REVIEW_JSON),
            "dry_run_activation": str(DRY_RUN_ACTIVATION_JSON),
        },
        "log_review_prerequisite": log_review,
        "verification": verification,
        "readiness_verdict": verdict,
        "production_unchanged": production,
        "activation_state_path": str(act_path),
        "json_path": str(json_path),
        "forbidden": [
            "real_betting_automation",
            "auto_purchase",
            "general_user_release",
            "production_model_display",
            "production_toml_change",
            "production_flag_change",
            "release_c_t_g6",
            "live_micro_without_log_review_pass",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_live_micro_readiness_markdown(artifact), encoding="utf-8")

    logger.info(
        "phase_t_release_b_live_micro_experiment_readiness_complete",
        readiness=verdict.get("live_micro_experiment_readiness"),
        activation=verdict.get("release_b_live_micro_activation"),
    )
    return artifact
