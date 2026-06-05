"""Phase T Release B dry-run ログ監査ゲート."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.release_b.dry_run_activation import load_dry_run_activation
from vanguard.release_b.log_review import LogReviewThresholds, run_log_review

logger = structlog.get_logger()

APPROACH = "phase_t_release_b_dry_run_log_review"
DRY_RUN_ACTIVATION_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json")
DEFAULT_LOG_PATH = Path("var/release_b/experimental_events.jsonl")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_log_review_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_release_b_dry_run_log_review_20260605.md")


class GateVerdict(TypedDict):
    dry_run_log_review: str
    real_betting: bool
    live_micro_experiment_readiness: str


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))


def _runtime_active_from_evidence_snapshot(activation_json: dict[str, object]) -> bool:
    """var/release_b が無い環境向けに evidence 内 snapshot で active を判定する."""
    verification = as_dict(activation_json.get("verification"))
    snapshot = as_dict(verification.get("activation_state"))
    if not snapshot:
        return False
    return snapshot.get("active") is True and snapshot.get("admin_only_experimental_runtime") == "active"


def verify_activation_prerequisite() -> dict[str, object]:
    """dry-run activation が active であること."""
    activation_json = _load_json(DRY_RUN_ACTIVATION_JSON)
    verdict = as_dict(activation_json.get("activation_verdict"))
    activation_path = Path(str(activation_json.get("activation_state_path", "var/release_b/dry_run_activation.json")))
    runtime_state = load_dry_run_activation(path=activation_path)
    runtime_active = bool(runtime_state and runtime_state.active)
    runtime_source = "runtime_file"
    if not runtime_active and activation_path == Path("var/release_b/dry_run_activation.json"):
        runtime_active = _runtime_active_from_evidence_snapshot(activation_json)
        if runtime_active:
            runtime_source = "evidence_snapshot"
    checks = {
        "activation_evidence_pass": verdict.get("release_b_dry_run_activation") == "PASS",
        "runtime_active": runtime_active,
        "real_betting_false": verdict.get("real_betting") is False,
        "production_activation_false": verdict.get("production_activation") is False,
    }
    violations = [k for k, ok in checks.items() if not ok]
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
        "activation_state_path": str(activation_path),
        "runtime_source": runtime_source,
    }


def evaluate_log_review_gate(review: dict[str, object], *, prerequisite: dict[str, object]) -> GateVerdict:
    """live 小額実験 readiness を判定する."""
    prereq_ok = bool(prerequisite.get("ok"))
    review_pass = review.get("verdict") == "PASS"
    allowed = prereq_ok and review_pass
    return {
        "dry_run_log_review": "PASS" if review_pass and prereq_ok else "NG",
        "real_betting": False,
        "live_micro_experiment_readiness": "allowed" if allowed else "blocked",
    }


def render_log_review_markdown(artifact: dict[str, object]) -> str:
    """evidence Markdown."""
    gate = as_dict(artifact.get("gate_verdict"))
    review = as_dict(artifact.get("log_review"))
    summary = as_dict(review.get("summary"))
    prereq = as_dict(artifact.get("activation_prerequisite"))

    lines = [
        "# Phase T Release B — Dry-run Log Review Gate",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- 前提: [`phase_t_release_b_dry_run_activation_20260605.md`]"
        "(./phase_t_release_b_dry_run_activation_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **dry_run_log_review** | **{gate.get('dry_run_log_review')}** |",
        f"| **real_betting** | **{gate.get('real_betting')}** |",
        f"| **live_micro_experiment_readiness** | **{gate.get('live_micro_experiment_readiness')}** |",
        "",
        "**要点**: dry-run ログを監査し、live 小額実験へ進める運用品質があるかを判定する。",
        "**実投票・一般公開・本番 TOML/flag 変更は未実施**である。",
        "",
        "## 1. ログ概要",
        "",
        f"- log path: `{artifact.get('log_path')}`",
        f"- event_count: **{summary.get('event_count', review.get('event_count', 0))}**",
        f"- observation_span_hours: **{summary.get('observation_span_hours', 0)}**",
        f"- distinct_race_dates: **{summary.get('distinct_race_dates', 0)}**",
        "",
        "## 2. 監査観点",
        "",
        "| 観点 | 確認内容 |",
        "| --- | --- |",
        "| admin-only | 管理者以外の評価・表示が混入していない |",
        "| dry-run強制 | real_betting=false が常に守られている |",
        "| 候補生成 | top2_per_race が正しく出ている |",
        "| no-bet | 閾値・オッズ・予算・rollback による no-bet が記録される |",
        "| ログ完全性 | 21 必須項目が欠損なく保存される |",
        "| 重複 | race/horse/timestamp の完全一致重複がない |",
        "| 予算計算 | 日次・レース上限の消化計算が正しい |",
        "| UI表示 | experimental / research / admin-only ラベル |",
        "| 本番隔離 | 本番 TOML/flag が変化していない |",
        "| rollback | rollback 後に evaluate が停止する |",
        "",
        f"- review verdict: **{review.get('verdict')}**",
        f"- activation prerequisite: **{'ok' if prereq.get('ok') else 'ng'}**",
        "",
        "## 3. live 小額実験へ進む条件",
        "",
        "以下をすべて満たす場合のみ `live_micro_experiment_readiness = allowed` とする。",
        "",
        "1. dry_run_log_review = PASS",
        "2. real_betting = false のまま全ログ整合",
        "3. admin_only 違反 0",
        "4. logging 欠損 0",
        "5. budget guard 違反 0",
        "6. rollback 動作 OK",
        "7. production TOML/flag 変更なし",
        "8. UI label 表示 OK",
        "",
        "## 4. 次のゲート",
        "",
        "本ゲートが PASS した後に、",
        "`phase_t_release_b_live_micro_experiment_readiness_202606XX.md` を起票する。",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_release_b_dry_run_log_review(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    log_path: Path = DEFAULT_LOG_PATH,
    thresholds: LogReviewThresholds | None = None,
) -> dict[str, object]:
    """dry-run ログ監査ゲートを実行し evidence を生成する."""
    activation_artifact = _load_json(DRY_RUN_ACTIVATION_JSON)
    production = as_dict(activation_artifact.get("production_unchanged"))
    baseline_sha = str(production.get("production_toml_sha256", ""))

    prerequisite = verify_activation_prerequisite()
    review = run_log_review(
        log_path=log_path,
        baseline_production_toml_sha256=baseline_sha,
        thresholds=thresholds,
    )
    gate = evaluate_log_review_gate(review, prerequisite=prerequisite)

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "log_path": str(log_path),
        "activation_prerequisite": prerequisite,
        "log_review": review,
        "gate_verdict": gate,
        "input_references": {
            "dry_run_activation": str(DRY_RUN_ACTIVATION_JSON),
        },
        "json_path": str(json_path),
        "forbidden": [
            "real_betting",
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
    md_path.write_text(render_log_review_markdown(artifact), encoding="utf-8")

    logger.info(
        "phase_t_release_b_dry_run_log_review_complete",
        dry_run_log_review=gate.get("dry_run_log_review"),
        live_readiness=gate.get("live_micro_experiment_readiness"),
        event_count=review.get("event_count"),
    )
    return artifact
