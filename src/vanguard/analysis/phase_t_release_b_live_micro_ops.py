"""Phase T Release B live micro 手動購入ログ運用 evidence."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_dry_run_activation import verify_production_unchanged
from vanguard.analysis.phase_t_t6b_handoff_closure import DEFAULT_JSON as HANDOFF_CLOSURE_JSON
from vanguard.release_b.contract import CANDIDATE_ID, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.live_micro_activation import activate_live_micro_runtime, load_live_micro_activation
from vanguard.release_b.live_micro_log_review import run_live_micro_log_review_events
from vanguard.release_b.logging_store import read_all_events
from vanguard.release_b.runtime_guard import HorseCandidateInput, ReleaseBGuard
from vanguard.release_b.runtime_state import ReleaseBRuntimeState, save_runtime_state

logger = structlog.get_logger()

APPROACH = "phase_t_release_b_live_micro_ops"
LIVE_MICRO_READINESS_JSON = Path("artifacts/monitoring/phase_t_release_b_live_micro_experiment_readiness_20260608.json")
DRY_RUN_ACTIVATION_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_release_b_live_micro_ops_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_release_b_live_micro_ops_20260608.md")
REVIEW_LATEST_JSON = Path("artifacts/monitoring/phase_t_release_b_live_micro_ops_review_latest.json")
BOOTSTRAP_EVIDENCE_MD = Path("docs/analysis/evidence/phase_t_release_b_live_micro_ops_20260608.md")

DRILL_RACE_IDS: frozenset[str] = frozenset({"202606080511", "202606080512"})

LiveMicroOpsMode = Literal["drill", "review", "full"]


class LiveMicroOpsVerdict(TypedDict):
    live_micro_ops_readiness: str
    release_b_manual_purchase_ops: str
    real_betting_automation: bool
    production_activation: bool


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_review_evidence_paths(*, race_date: str) -> tuple[Path, Path]:
    """開催日単位の review evidence パスを返す."""
    date_stamp = race_date.replace("-", "")
    return (
        Path(f"artifacts/monitoring/phase_t_release_b_live_micro_ops_review_{date_stamp}.json"),
        Path(f"docs/analysis/evidence/phase_t_release_b_live_micro_ops_review_{date_stamp}.md"),
    )


def infer_ops_race_date(
    events: list[dict[str, object]],
    *,
    exclude_drill: bool = True,
) -> str | None:
    """手動購入 submitted がある最新 race_date を推定する."""
    candidates: list[str] = []
    for event in events:
        if event.get("event_type") != "purchase_submitted":
            continue
        race_id = str(event.get("race_id", ""))
        if exclude_drill and race_id in DRILL_RACE_IDS:
            continue
        race_date = str(event.get("race_date", ""))
        if race_date:
            candidates.append(race_date)
    if not candidates and exclude_drill:
        return infer_ops_race_date(events, exclude_drill=False)
    return max(candidates) if candidates else None


def resolve_ops_review_window(
    events: list[dict[str, object]],
    *,
    race_date: str | None,
) -> tuple[str | None, str, list[dict[str, object]]]:
    """監査対象の race_date とフィルタ後イベントを返す."""
    if race_date is not None:
        window_events = [event for event in events if str(event.get("race_date", "")) == race_date]
        return race_date, "race_date_explicit", window_events
    inferred = infer_ops_race_date(events)
    if inferred is not None:
        window_events = [event for event in events if str(event.get("race_date", "")) == inferred]
        kind = "race_date_inferred"
        submitted = [event for event in window_events if event.get("event_type") == "purchase_submitted"]
        if submitted and all(str(event.get("race_id", "")) in DRILL_RACE_IDS for event in submitted):
            kind = "race_date_inferred_drill_only"
        return inferred, kind, window_events
    return None, "full_log", events


def _sample_horses(*, race_id: str, race_date: str) -> list[HorseCandidateInput]:
    rows: list[HorseCandidateInput] = []
    for i in range(1, 7):
        rows.append(
            HorseCandidateInput(
                race_id=race_id,
                race_date=race_date,
                horse_number=i,
                detection_score_raw=0.92 if i == 1 else 0.15 + i * 0.02,
                calibrated_score=0.22 if i <= 2 else 0.06,
                pre_race_odds_t6=5.0 if i <= 2 else 12.0,
                pre_race_popularity_t6=i,
            )
        )
    return rows


def verify_live_micro_ops_prerequisites() -> dict[str, object]:
    """live micro readiness と T6-B handoff が CLOSED であること."""
    readiness = _load_json(LIVE_MICRO_READINESS_JSON)
    handoff = _load_json(HANDOFF_CLOSURE_JSON)
    readiness_verdict = as_dict(readiness.get("readiness_verdict"))
    checks = {
        "live_micro_readiness_ready": readiness_verdict.get("live_micro_experiment_readiness") == "ready",
        "live_micro_activation_pass": readiness_verdict.get("release_b_live_micro_activation") == "PASS",
        "manual_purchase_logging": readiness_verdict.get("manual_purchase_logging") is True,
        "t6b_handoff_closed": handoff.get("verdict") == "t6_b_handoff_closed",
        "handoff_status_closed": handoff.get("handoff_status") == "CLOSED",
    }
    violations = [key for key, ok in checks.items() if not ok]
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
        "live_micro_readiness_json": str(LIVE_MICRO_READINESS_JSON),
        "handoff_closure_json": str(HANDOFF_CLOSURE_JSON),
    }


def verify_live_micro_runtime_active(*, activation_path: Path) -> dict[str, object]:
    """live micro activation が active であること."""
    state = load_live_micro_activation(path=activation_path)
    checks = {
        "runtime_active": bool(state and state.active),
        "manual_purchase_logging": bool(state and state.manual_purchase_logging),
        "real_betting_false": bool(state and not state.real_betting),
        "production_activation_false": bool(state and not state.production_activation),
        "candidate_match": bool(state and state.candidate_id == CANDIDATE_ID),
        "policy_match": bool(state and state.policy_id == POLICY_ID),
    }
    violations = [key for key, ok in checks.items() if not ok]
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
        "activation_path": str(activation_path),
        "activation_state": (
            {
                "active": state.active,
                "activation_mode": state.activation_mode,
                "manual_purchase_logging": state.manual_purchase_logging,
                "real_betting": state.real_betting,
                "activated_at": state.activated_at,
            }
            if state
            else None
        ),
    }


def run_live_micro_ops_drill(
    *,
    log_path: Path,
    state_path: Path,
    activation_path: Path,
    archive_existing: bool = False,
) -> dict[str, object]:
    """evaluate + manual-purchase の運用ドリルを実行する."""
    if archive_existing and log_path.is_file():
        archived = log_path.with_suffix(f".{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}.bak.jsonl")
        shutil.move(str(log_path), str(archived))
        logger.info("release_b_live_micro_ops_archived_log", archived=str(archived))

    log_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    activate_live_micro_runtime(path=activation_path)

    guard = ReleaseBGuard(state_path=state_path, log_path=log_path)
    base_ts = datetime(2026, 6, 8, 10, 0, tzinfo=UTC)
    race_date = "2026-06-08"
    race_id_1 = "202606080511"
    race_id_2 = "202606080512"

    guard.evaluate_race(
        _sample_horses(race_id=race_id_1, race_date=race_date),
        dry_run=True,
        write_logs=True,
        log_timestamp_utc=base_ts,
    )
    guard.record_manual_purchase(
        race_id=race_id_1,
        race_date=race_date,
        horse_number=1,
        bet_amount_jpy=100,
        bet_type="win",
        detection_score_raw=0.92,
        calibrated_score=0.22,
        pre_race_odds_t6=5.0,
        phase="submitted",
        pre_race_popularity_t6=1,
    )
    guard.record_manual_purchase(
        race_id=race_id_1,
        race_date=race_date,
        horse_number=1,
        bet_amount_jpy=100,
        bet_type="win",
        detection_score_raw=0.92,
        calibrated_score=0.22,
        pre_race_odds_t6=5.0,
        phase="result",
        pre_race_popularity_t6=1,
        payout_jpy=0,
        is_hit=False,
    )
    guard.evaluate_race(
        _sample_horses(race_id=race_id_2, race_date=race_date),
        dry_run=True,
        write_logs=True,
        log_timestamp_utc=base_ts + timedelta(hours=1),
    )

    return {
        "log_path": str(log_path),
        "state_path": str(state_path),
        "activation_path": str(activation_path),
        "race_ids": [race_id_1, race_id_2],
        "manual_purchase_pairs": 1,
        "evaluate_races": 2,
    }


def evaluate_live_micro_ops_gate(
    *,
    prerequisite: dict[str, object],
    runtime: dict[str, object],
    review: dict[str, object],
) -> LiveMicroOpsVerdict:
    """live micro 運用ゲート判定."""
    ok = bool(prerequisite.get("ok")) and bool(runtime.get("ok")) and review.get("verdict") == "PASS"
    return {
        "live_micro_ops_readiness": "ready" if ok else "blocked",
        "release_b_manual_purchase_ops": "PASS" if ok else "NG",
        "real_betting_automation": False,
        "production_activation": False,
    }


def write_ops_artifact(
    artifact: dict[str, object],
    *,
    json_path: Path,
    md_path: Path,
) -> None:
    """ops evidence を JSON / Markdown に書き出す."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    if artifact.get("mode") == "review":
        renderer = render_live_micro_ops_review_markdown
    else:
        renderer = render_live_micro_ops_markdown
    md_path.write_text(renderer(artifact), encoding="utf-8")


def render_live_micro_ops_review_markdown(artifact: dict[str, object]) -> str:
    """live micro 実運用後 review evidence Markdown."""
    verdict = as_dict(artifact.get("ops_verdict"))
    review = as_dict(artifact.get("log_review"))
    window = as_dict(artifact.get("ops_window"))
    full_summary = as_dict(artifact.get("full_log_summary", {}))
    window_summary = as_dict(review.get("summary"))
    production = as_dict(artifact.get("production_unchanged"))
    race_date = window.get("race_date")

    lines = [
        "# Phase T Release B — Live Micro Ops Review",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        f"- race_date: **{race_date or '—'}**",
        "- bootstrap: [`phase_t_release_b_live_micro_ops_20260608.md`](./phase_t_release_b_live_micro_ops_20260608.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **release_b_manual_purchase_ops** | **{verdict.get('release_b_manual_purchase_ops')}** |",
        f"| **live_micro_ops_readiness** | **{verdict.get('live_micro_ops_readiness')}** |",
        f"| **ops_window_kind** | `{window.get('kind')}` |",
        f"| **race_date** | `{race_date}` |",
        "",
        "**要点**: 実運用後の JSONL を開催日単位で再監査した記録である。",
        "自動投票は行わない。",
        "",
        "## 1. 監査窓",
        "",
        f"- window events: **{window.get('event_count', 0)}**",
        f"- full log events: **{full_summary.get('event_count', '—')}**",
        (
            "- purchase_submitted (window): **"
            f"{as_dict(window_summary.get('event_types')).get('purchase_submitted', '—')}**"
        ),
        f"- log path: `{artifact.get('log_path')}`",
        "",
        "## 2. ログ監査",
        "",
        f"- review verdict: **{review.get('verdict')}**",
        f"- purchase_events (window): **{window_summary.get('purchase_events', '—')}**",
        f"- event_types (window): {window_summary.get('event_types', {})}",
        "",
        "## 3. 本番設定の非変更",
        "",
        f"- portfolio TOML sha256: `{str(production.get('production_toml_sha256', ''))[:16]}…`",
        f"- production_activation: **{production.get('production_activation')}**",
        "",
        "## 4. 再実行",
        "",
        "```bash",
        (
            "uv run task analysis:run-phase-t-release-b-live-micro-ops "
            f"-- --mode review --race-date {race_date or 'YYYY-MM-DD'}"
        ),
        "```",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def render_live_micro_ops_markdown(artifact: dict[str, object]) -> str:
    """live micro 運用 evidence Markdown."""
    verdict = as_dict(artifact.get("ops_verdict"))
    fixed = as_dict(artifact.get("ops_contract", {}))
    prerequisite = as_dict(artifact.get("prerequisite"))
    runtime = as_dict(artifact.get("runtime_activation"))
    review = as_dict(artifact.get("log_review"))
    drill = as_dict(artifact.get("ops_drill", {}))
    summary = as_dict(review.get("summary"))
    production = as_dict(artifact.get("production_unchanged"))

    lines = [
        "# Phase T Release B — Live Micro Manual Purchase Ops",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- handoff: [`phase_t_t6b_handoff_closure_20260608.md`](./phase_t_t6b_handoff_closure_20260608.md)",
        "- readiness: [`phase_t_release_b_live_micro_experiment_readiness_20260608.md`]"
        "(./phase_t_release_b_live_micro_experiment_readiness_20260608.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **live_micro_ops_readiness** | **{verdict.get('live_micro_ops_readiness')}** |",
        f"| **release_b_manual_purchase_ops** | **{verdict.get('release_b_manual_purchase_ops')}** |",
        f"| **real_betting_automation** | **{verdict.get('real_betting_automation')}** |",
        f"| **manual_purchase_logging** | **{fixed.get('manual_purchase_logging')}** |",
        f"| **candidate** | `{fixed.get('candidate')}` |",
        f"| **policy** | `{fixed.get('policy')}` |",
        "",
        "**要点**: evaluate は dry-run 固定。JRA 投票は人手。API は submitted/result の JSONL 記録のみ。",
        "",
        "## 1. 前提ゲート",
        "",
        f"- live micro readiness: **{as_dict(prerequisite.get('checks')).get('live_micro_readiness_ready')}**",
        f"- T6-B handoff closed: **{as_dict(prerequisite.get('checks')).get('t6b_handoff_closed')}**",
        f"- runtime active: **{as_dict(runtime.get('checks')).get('runtime_active')}**",
        "",
        "## 2. 運用ドリル",
        "",
        f"- evaluate races: **{drill.get('evaluate_races', '—')}**",
        f"- manual purchase pairs: **{drill.get('manual_purchase_pairs', '—')}**",
        f"- log path: `{artifact.get('log_path')}`",
        "",
        "## 3. ログ監査",
        "",
        f"- review verdict: **{review.get('verdict')}**",
        f"- event_count: **{summary.get('event_count', review.get('event_count', 0))}**",
        f"- purchase_events: **{summary.get('purchase_events', '—')}**",
        f"- event_types: {summary.get('event_types', {})}",
        "",
        "## 4. 開催日運用チェックリスト",
        "",
        "1. `GET /api/release-b/experimental/status` で rollback / budget を確認",
        "2. `POST /evaluate` (dry-run=true) で候補と skip 理由を確認",
        "3. ガード OK の馬のみ JRA で人手購入",
        "4. `POST /manual-purchase` phase=submitted を記録",
        "5. レース後 phase=result を記録",
        "6. 日次で JSONL 完全性・予算・rollback を確認",
        (
            "7. 実運用後: `uv run task analysis:run-phase-t-release-b-live-micro-ops "
            "-- --mode review --race-date YYYY-MM-DD`"
        ),
        "",
        "## 5. 本番設定の非変更",
        "",
        f"- portfolio TOML sha256: `{str(production.get('production_toml_sha256', ''))[:16]}…`",
        f"- production_activation: **{production.get('production_activation')}**",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_release_b_live_micro_ops(
    *,
    mode: LiveMicroOpsMode = "full",
    json_path: Path | None = None,
    md_path: Path | None = None,
    log_path: Path | None = None,
    state_path: Path | None = None,
    activation_path: Path | None = None,
    archive_existing: bool = False,
    race_date: str | None = None,
    review_latest_json_path: Path = REVIEW_LATEST_JSON,
) -> dict[str, object]:
    """live micro 運用ドリルとログ監査 evidence を生成する."""
    from vanguard.config import settings_api

    log_target = log_path or settings_api.release_b_event_log_path
    state_target = state_path or settings_api.release_b_runtime_state_path
    activation_target = activation_path or settings_api.release_b_live_micro_activation_path

    prerequisite = verify_live_micro_ops_prerequisites()
    if not prerequisite["ok"]:
        msg = f"live micro ops prerequisite failed: {prerequisite.get('violations')}"
        raise RuntimeError(msg)

    drill_summary: dict[str, object] = {}
    if mode in {"drill", "full"}:
        drill_summary = run_live_micro_ops_drill(
            log_path=log_target,
            state_path=state_target,
            activation_path=activation_target,
            archive_existing=archive_existing,
        )

    runtime = verify_live_micro_runtime_active(activation_path=activation_target)
    if mode == "drill":
        return {
            "generated_at": datetime.now(UTC).isoformat(),
            "approach": APPROACH,
            "mode": mode,
            "prerequisite": prerequisite,
            "runtime_activation": runtime,
            "ops_drill": drill_summary,
            "log_path": str(log_target),
        }

    all_events = read_all_events(path=log_target)
    if mode == "full":
        window_race_date = None
        window_kind = "full_log_bootstrap"
        window_events = all_events
    else:
        window_race_date, window_kind, window_events = resolve_ops_review_window(all_events, race_date=race_date)
    activation_artifact = _load_json(DRY_RUN_ACTIVATION_JSON)
    production_snapshot = as_dict(activation_artifact.get("production_unchanged"))
    baseline_sha = str(production_snapshot.get("production_toml_sha256", ""))
    review = run_live_micro_log_review_events(
        window_events,
        baseline_production_toml_sha256=baseline_sha,
        log_path=str(log_target),
        race_date_window=window_race_date,
    )
    production = verify_production_unchanged()
    verdict = evaluate_live_micro_ops_gate(
        prerequisite=prerequisite,
        runtime=runtime,
        review=review,
    )

    if mode == "review":
        if window_race_date is None:
            msg = "review race_date could not be resolved; pass --race-date explicitly"
            raise RuntimeError(msg)
        review_json_path, review_md_path = resolve_review_evidence_paths(race_date=window_race_date)
        output_json = json_path or review_json_path
        output_md = md_path or review_md_path
    else:
        output_json = json_path or DEFAULT_JSON
        output_md = md_path or DEFAULT_MD

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "mode": mode,
        "release_scope": RELEASE_SCOPE,
        "ops_contract": {
            "activation_mode": "live_micro",
            "manual_purchase_logging": True,
            "real_betting_automation": False,
            "candidate": CANDIDATE_ID,
            "policy": POLICY_ID,
            "user_scope": "admin_only",
        },
        "prerequisite": prerequisite,
        "runtime_activation": runtime,
        "ops_drill": drill_summary,
        "ops_window": {
            "race_date": window_race_date,
            "kind": window_kind,
            "event_count": len(window_events),
            "drill_race_ids_excluded": sorted(DRILL_RACE_IDS),
        },
        "full_log_summary": summarize_full_log(all_events),
        "log_review": review,
        "ops_verdict": verdict,
        "production_unchanged": production,
        "log_path": str(log_target),
        "json_path": str(output_json),
        "bootstrap_evidence_md": str(BOOTSTRAP_EVIDENCE_MD),
        "forbidden": [
            "real_betting_automation",
            "auto_purchase",
            "general_user_release",
            "production_toml_change",
            "production_flag_change",
            "release_c_t_g6",
        ],
        "next_actions": [
            "race_day_manual_purchase_ops",
            "daily_jsonl_budget_rollback_review",
        ],
    }

    if mode in {"full", "review"}:
        write_ops_artifact(artifact, json_path=output_json, md_path=output_md)
        if mode == "review":
            write_review_latest_pointer(
                artifact,
                review_json_path=output_json,
                review_md_path=output_md,
                review_latest_json_path=review_latest_json_path,
            )

    logger.info(
        "phase_t_release_b_live_micro_ops_complete",
        mode=mode,
        ops_readiness=verdict.get("live_micro_ops_readiness"),
        manual_ops=verdict.get("release_b_manual_purchase_ops"),
    )
    if verdict.get("release_b_manual_purchase_ops") != "PASS":
        msg = f"live micro ops gate failed: {review.get('checks')}"
        raise RuntimeError(msg)
    return artifact


def summarize_full_log(events: list[dict[str, object]]) -> dict[str, object]:
    """全ログの概要統計を返す."""
    from vanguard.release_b.log_review import summarize_log_events

    return summarize_log_events(events)


def write_review_latest_pointer(
    artifact: dict[str, object],
    *,
    review_json_path: Path,
    review_md_path: Path,
    review_latest_json_path: Path = REVIEW_LATEST_JSON,
) -> None:
    """最新 review evidence へのポインタを書き出す."""
    pointer = {
        "generated_at": artifact.get("generated_at"),
        "race_date": as_dict(artifact.get("ops_window")).get("race_date"),
        "verdict": as_dict(artifact.get("ops_verdict")).get("release_b_manual_purchase_ops"),
        "json_path": str(review_json_path),
        "md_path": str(review_md_path),
    }
    review_latest_json_path.parent.mkdir(parents=True, exist_ok=True)
    review_latest_json_path.write_text(json.dumps(pointer, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
