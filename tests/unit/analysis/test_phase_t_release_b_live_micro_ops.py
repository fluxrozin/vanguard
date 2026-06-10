"""Phase T Release B live micro ops の単体テスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from pytest_mock import MockerFixture
from tests.unit.release_b.toml_sha_support import (
    DRY_RUN_ACTIVATION_JSON,
    dry_run_activation_json_with_current_toml,
)

import vanguard.analysis.phase_t_release_b_live_micro_ops as live_micro_ops_module
from vanguard.analysis.phase_t_release_b_live_micro_ops import (
    evaluate_live_micro_ops_gate,
    infer_ops_race_date,
    resolve_ops_review_window,
    resolve_review_evidence_paths,
    run_live_micro_ops_drill,
    run_phase_t_release_b_live_micro_ops,
    verify_live_micro_ops_prerequisites,
)


def _patch_activation_toml_sha(mocker: MockerFixture) -> None:
    original_load = live_micro_ops_module._load_json

    def _patched_load(path: Path) -> dict[str, object]:
        if path == DRY_RUN_ACTIVATION_JSON:
            return dry_run_activation_json_with_current_toml()
        return original_load(path)

    mocker.patch.object(live_micro_ops_module, "_load_json", side_effect=_patched_load)


def test_verify_live_micro_ops_prerequisites_ok() -> None:
    """前提 artifact が揃っていること."""
    result = verify_live_micro_ops_prerequisites()
    assert result["ok"] is True


def test_run_live_micro_ops_drill_writes_events(tmp_path: Path) -> None:
    """ドリルが evaluate と manual purchase ログを書くこと."""
    log_path = tmp_path / "events.jsonl"
    state_path = tmp_path / "state.json"
    activation_path = tmp_path / "live_micro.json"
    summary = run_live_micro_ops_drill(
        log_path=log_path,
        state_path=state_path,
        activation_path=activation_path,
    )
    assert summary["manual_purchase_pairs"] == 1
    assert log_path.is_file()
    assert activation_path.is_file()


def test_run_phase_t_release_b_live_micro_ops_full_writes_artifact(tmp_path: Path, mocker: MockerFixture) -> None:
    """full モードで evidence が生成されること."""
    _patch_activation_toml_sha(mocker)
    log_path = tmp_path / "events.jsonl"
    state_path = tmp_path / "state.json"
    activation_path = tmp_path / "live_micro.json"
    json_path = tmp_path / "artifact.json"
    md_path = tmp_path / "artifact.md"
    artifact = run_phase_t_release_b_live_micro_ops(
        mode="full",
        json_path=json_path,
        md_path=md_path,
        log_path=log_path,
        state_path=state_path,
        activation_path=activation_path,
    )
    verdict = cast(dict[str, object], artifact["ops_verdict"])
    assert verdict["release_b_manual_purchase_ops"] == "PASS"
    assert json_path.is_file()
    assert md_path.is_file()


def test_resolve_review_evidence_paths_uses_race_date_stamp() -> None:
    """review evidence パスが開催日スタンプになること."""
    json_path, md_path = resolve_review_evidence_paths(race_date="2026-06-15")
    assert json_path.name == "phase_t_release_b_live_micro_ops_review_20260615.json"
    assert md_path.name == "phase_t_release_b_live_micro_ops_review_20260615.md"


def test_infer_ops_race_date_skips_drill_ids() -> None:
    """ドリル race_id を除外して開催日を推定すること."""
    events: list[dict[str, object]] = [
        {"event_type": "purchase_submitted", "race_id": "202606080511", "race_date": "2026-06-08"},
        {"event_type": "purchase_submitted", "race_id": "202606150511", "race_date": "2026-06-15"},
    ]
    assert infer_ops_race_date(events) == "2026-06-15"


def test_resolve_ops_review_window_filters_explicit_date() -> None:
    """明示 race_date でイベントが絞られること."""
    events: list[dict[str, object]] = [
        {"race_date": "2026-06-08", "event_type": "purchase_submitted"},
        {"race_date": "2026-06-15", "event_type": "purchase_submitted"},
    ]
    race_date, kind, window = resolve_ops_review_window(events, race_date="2026-06-15")
    assert race_date == "2026-06-15"
    assert kind == "race_date_explicit"
    assert len(window) == 1


def test_run_phase_t_release_b_live_micro_ops_review_writes_dated_artifact(
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """review モードで開催日別 evidence が生成されること."""
    _patch_activation_toml_sha(mocker)
    log_path = tmp_path / "events.jsonl"
    state_path = tmp_path / "state.json"
    activation_path = tmp_path / "live_micro.json"
    run_live_micro_ops_drill(
        log_path=log_path,
        state_path=state_path,
        activation_path=activation_path,
    )
    review_json = tmp_path / "review.json"
    review_md = tmp_path / "review.md"
    artifact = run_phase_t_release_b_live_micro_ops(
        mode="review",
        json_path=review_json,
        md_path=review_md,
        log_path=log_path,
        state_path=state_path,
        activation_path=activation_path,
        race_date="2026-06-08",
        review_latest_json_path=tmp_path / "review_latest.json",
    )
    assert artifact["mode"] == "review"
    assert review_json.is_file()
    assert review_md.is_file()
    assert "Live Micro Ops Review" in review_md.read_text(encoding="utf-8")


def test_evaluate_live_micro_ops_gate_blocked_on_ng() -> None:
    """review NG なら ops は blocked."""
    gate = evaluate_live_micro_ops_gate(
        prerequisite={"ok": True},
        runtime={"ok": True},
        review={"verdict": "NG"},
    )
    assert gate["live_micro_ops_readiness"] == "blocked"
