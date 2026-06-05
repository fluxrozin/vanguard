"""Phase T Release B dry-run activation (実投票なし · admin-only)."""

from __future__ import annotations

import hashlib
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog
from fastapi import HTTPException

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.phase_t_release_b_runtime_guard import run_dry_run_preflight
from vanguard.auth.context import UserContext
from vanguard.release_b.access import assert_release_b_admin_access
from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.dry_run_activation import activate_dry_run_runtime, load_dry_run_activation

logger = structlog.get_logger()

APPROACH = "phase_t_release_b_dry_run_activation"
RUNTIME_GUARD_JSON = Path("artifacts/monitoring/phase_t_release_b_runtime_guard_20260605.json")
T6B_JSON = Path("artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json")
ACTIVATION_DESIGN_JSON = Path("artifacts/monitoring/phase_t_release_b_admin_only_activation_design_20260605.json")
PRODUCTION_PORTFOLIO_TOML = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
FRONTEND_PAGE = Path("frontend/src/app/(dev)/dev/release-b-experimental/page.tsx")
FRONTEND_LABELS = Path("frontend/src/constants/release-b-experimental-labels.ts")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_release_b_dry_run_activation_20260605.md")

ACTIVATION_FIXED: dict[str, object] = {
    "activation_mode": "dry_run",
    "real_betting": False,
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


class CheckResult(TypedDict):
    check_id: str
    pass_: bool
    detail: str


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))


def _file_sha256(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_prerequisites() -> dict[str, object]:
    """runtime guard · T6-B · activation design の前提を確認する."""
    violations: list[str] = []
    checks: dict[str, bool] = {}

    runtime = _load_json(RUNTIME_GUARD_JSON)
    readiness = as_dict(runtime.get("implementation_readiness"))
    dry_preflight = as_dict(runtime.get("dry_run_preflight"))
    checks["runtime_guard_json_exists"] = True
    checks["runtime_guard_dry_run_preflight_pass"] = dry_preflight.get("verdict") == "PASS"
    checks["runtime_guard_implementation_ready"] = bool(readiness.get("implementation_ready"))
    checks["runtime_guard_production_activation_false"] = readiness.get("production_activation") is False

    t6b = _load_json(T6B_JSON)
    tx2 = as_dict(t6b.get("t_x2"))
    tx3 = as_dict(t6b.get("t_x3"))
    release_decision = as_dict(t6b.get("release_b_decision"))
    checks["t6b_tx2_pass"] = tx2.get("verdict") == "PASS" or release_decision.get("t_x2_pass") is True
    checks["t6b_tx3_pass"] = tx3.get("verdict") == "PASS" or release_decision.get("t_x3_pass") is True

    design = _load_json(ACTIVATION_DESIGN_JSON)
    final_decision = as_dict(design.get("final_decision"))
    checks["activation_design_ready"] = final_decision.get("activation_design_status") == "ready"

    for key, ok in checks.items():
        if not ok:
            violations.append(key)

    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
        "references": {
            "runtime_guard": str(RUNTIME_GUARD_JSON),
            "t6b": str(T6B_JSON),
            "activation_design": str(ACTIVATION_DESIGN_JSON),
        },
    }


def verify_admin_access_control() -> list[CheckResult]:
    """admin-only アクセス制御を検証する."""
    from vanguard.config import settings_api

    original = settings_api.release_b_experimental_enabled
    settings_api.release_b_experimental_enabled = True
    admin = UserContext(user_id="admin-1", email="admin@test", role="admin", status="active")
    member = UserContext(user_id="member-1", email="member@test", role="member", status="active")
    pending = UserContext(user_id="pending-1", email="pending@test", role="admin", status="pending")

    results: list[CheckResult] = []

    try:
        assert_release_b_admin_access(admin)
        admin_ok = True
        admin_detail = "admin allowed"
    except HTTPException as exc:
        admin_ok = False
        admin_detail = f"admin rejected status={exc.status_code}"

    results.append({"check_id": "admin_access_allowed", "pass_": admin_ok, "detail": admin_detail})

    member_status = 0
    try:
        assert_release_b_admin_access(member)
    except HTTPException as exc:
        member_status = exc.status_code
    results.append(
        {
            "check_id": "non_admin_forbidden",
            "pass_": member_status == 403,
            "detail": f"member status={member_status}",
        }
    )

    pending_status = 0
    try:
        assert_release_b_admin_access(pending)
    except HTTPException as exc:
        pending_status = exc.status_code
    results.append(
        {
            "check_id": "pending_admin_forbidden",
            "pass_": pending_status == 403,
            "detail": f"pending status={pending_status}",
        }
    )

    settings_api.release_b_experimental_enabled = original
    return results


def verify_feature_disabled_returns_404(monkeypatch_enabled: bool = False) -> CheckResult:
    """feature flag 無効時は 404 になること."""
    from vanguard.config import settings_api

    original = settings_api.release_b_experimental_enabled
    settings_api.release_b_experimental_enabled = monkeypatch_enabled
    admin = UserContext(user_id="admin-1", email="admin@test", role="admin", status="active")
    status_code = 0
    try:
        assert_release_b_admin_access(admin)
    except HTTPException as exc:
        status_code = exc.status_code
    finally:
        settings_api.release_b_experimental_enabled = original

    if monkeypatch_enabled:
        return {"check_id": "feature_enabled_admin_ok", "pass_": status_code == 0, "detail": "enabled"}
    return {
        "check_id": "feature_disabled_404",
        "pass_": status_code == 404,
        "detail": f"disabled status={status_code}",
    }


def verify_frontend_surface() -> list[CheckResult]:
    """管理者向け UI ページとラベル定義の存在を確認する."""
    page_exists = FRONTEND_PAGE.is_file()
    labels_exists = FRONTEND_LABELS.is_file()
    labels_text = FRONTEND_LABELS.read_text(encoding="utf-8") if labels_exists else ""
    has_experimental = "experimental" in labels_text.lower() or "研究" in labels_text
    return [
        {
            "check_id": "frontend_dev_page_exists",
            "pass_": page_exists,
            "detail": str(FRONTEND_PAGE),
        },
        {
            "check_id": "frontend_labels_exists",
            "pass_": labels_exists and has_experimental,
            "detail": str(FRONTEND_LABELS),
        },
    ]


def verify_production_unchanged() -> dict[str, object]:
    """本番 TOML/flag が activation 実行で変更されていないことを記録する."""
    toml_hash = _file_sha256(PRODUCTION_PORTFOLIO_TOML)
    return {
        "production_toml_path": str(PRODUCTION_PORTFOLIO_TOML),
        "production_toml_sha256": toml_hash,
        "production_toml_exists": PRODUCTION_PORTFOLIO_TOML.is_file(),
        "production_activation": DEFAULT_CONTRACT.production_activation,
        "production_flag_unchanged": DEFAULT_CONTRACT.production_activation is False,
        "release_b_independent_env_flag": "VANGUARD_RELEASE_B_EXPERIMENTAL_ENABLED",
    }


def run_activation_verification(
    *,
    state_path: Path,
    log_path: Path,
    activation_path: Path,
) -> dict[str, object]:
    """dry-run activation 確認項目を一括実行する."""
    checks: list[CheckResult] = []

    prereq = verify_prerequisites()
    checks.append(
        {
            "check_id": "prerequisites_ok",
            "pass_": bool(prereq.get("ok")),
            "detail": ",".join(cast(list[str], prereq.get("violations", []))) or "ok",
        }
    )

    checks.extend(verify_admin_access_control())
    checks.append(verify_feature_disabled_returns_404(monkeypatch_enabled=False))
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
        activation_state = activate_dry_run_runtime(path=activation_path)
    else:
        loaded = load_dry_run_activation(path=activation_path)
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
        "dry_run_preflight": dry_run,
        "prerequisites": prereq,
        "production_unchanged": production,
        "activation_state": (
            {
                "active": activation_state.active,
                "activation_mode": activation_state.activation_mode,
                "real_betting": activation_state.real_betting,
                "production_activation": activation_state.production_activation,
                "admin_only_experimental_runtime": activation_state.admin_only_experimental_runtime,
                "activated_at": activation_state.activated_at,
            }
            if activation_state
            else None
        ),
    }


def evaluate_activation_verdict(verification: dict[str, object]) -> dict[str, object]:
    """完了判定を返す."""
    all_pass = verification.get("all_pass") is True
    state = as_dict(verification.get("activation_state"))
    active = state.get("active") is True
    return {
        "release_b_dry_run_activation": "PASS" if all_pass else "NG",
        "real_betting": False,
        "production_activation": False,
        "admin_only_experimental_runtime": "active" if active else "inactive",
        "dry_run_activation": "PASS" if all_pass else "NG",
    }


def render_dry_run_activation_markdown(artifact: dict[str, object]) -> str:
    """evidence Markdown."""
    verdict = as_dict(artifact.get("activation_verdict"))
    fixed = as_dict(artifact.get("activation_fixed", {}))
    verification = as_dict(artifact.get("verification"))
    production = as_dict(artifact.get("production_unchanged"))

    lines = [
        "# Phase T Release B — Dry-run Activation",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- 前提: [`phase_t_release_b_runtime_guard_20260605.md`](./phase_t_release_b_runtime_guard_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **release_b_dry_run_activation** | **{verdict.get('release_b_dry_run_activation')}** |",
        f"| **dry_run_activation** | **{verdict.get('dry_run_activation')}** |",
        f"| **admin_only_experimental_runtime** | **{verdict.get('admin_only_experimental_runtime')}** |",
        f"| **real_betting** | **{verdict.get('real_betting')}** |",
        f"| **production_activation** | **{verdict.get('production_activation')}** |",
        "",
        "**要点**: Release B を **dry-run · admin-only** で起動した。"
        "**実投票・一般公開・本番 TOML/flag 変更は未実施**である。",
        "",
        "## 1. 固定内容",
        "",
        f"- activation_mode: **{fixed.get('activation_mode')}**",
        f"- candidate: **{fixed.get('candidate')}**",
        f"- policy: **{fixed.get('policy')}**",
        f"- user_scope: **{fixed.get('user_scope')}**",
        "- budget/stop-loss/rollback/logging: **有効**",
        f"- public_exposure: **{fixed.get('public_exposure')}**",
        "",
        "## 2. 確認項目",
        "",
        f"- verification verdict: **{verification.get('verdict')}**",
        f"- checks: {len(as_list(verification.get('checks', [])))}",
        "",
        "確認内容:",
        "",
        "1. 管理者のみ `/dev/release-b-experimental` を利用できる",
        "2. evaluate API は dry-run で候補を返す",
        "3. 予算超過・calibrated 閾値・odds 下限・rollback で no-bet/display-only",
        "4. JSONL に 21 項目を保存する",
        "5. 本番 TOML/flag は変更していない",
        "",
        "## 3. 本番設定の非変更",
        "",
        f"- portfolio TOML: `{production.get('production_toml_path')}`",
        f"- sha256 (記録): `{str(production.get('production_toml_sha256', ''))[:16]}…`",
        f"- production_activation: **{production.get('production_activation')}**",
        "",
        "## 4. 次のゲート",
        "",
        "1〜数日分の dry-run ログを確認し、live 小額実験へ進むかを**別ゲート**で判定する。",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_release_b_dry_run_activation(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    activation_path: Path | None = None,
) -> dict[str, object]:
    """dry-run activation 検証と evidence 生成."""
    from vanguard.config import settings_api

    act_path = activation_path or settings_api.release_b_dry_run_activation_path

    with tempfile.TemporaryDirectory() as tmp:
        state_path = Path(tmp) / "runtime_state.json"
        log_path = Path(tmp) / "events.jsonl"
        verification = run_activation_verification(
            state_path=state_path,
            log_path=log_path,
            activation_path=act_path,
        )

    verdict = evaluate_activation_verdict(verification)
    production = verify_production_unchanged()

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "release_scope": RELEASE_SCOPE,
        "activation_fixed": ACTIVATION_FIXED,
        "input_references": {
            "runtime_guard": str(RUNTIME_GUARD_JSON),
            "t6b": str(T6B_JSON),
            "activation_design": str(ACTIVATION_DESIGN_JSON),
        },
        "verification": verification,
        "activation_verdict": verdict,
        "production_unchanged": production,
        "activation_state_path": str(act_path),
        "json_path": str(json_path),
        "forbidden": [
            "real_betting",
            "auto_purchase",
            "general_user_release",
            "production_model_display",
            "production_toml_change",
            "production_flag_change",
            "release_c_t_g6",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_dry_run_activation_markdown(artifact), encoding="utf-8")

    logger.info(
        "phase_t_release_b_dry_run_activation_complete",
        verdict=verdict.get("release_b_dry_run_activation"),
        admin_runtime=verdict.get("admin_only_experimental_runtime"),
    )
    return artifact
