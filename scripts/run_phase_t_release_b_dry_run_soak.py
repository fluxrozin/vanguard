"""Release B dry-run 運用ログ soak — log review ゲート向け."""

from __future__ import annotations

import argparse
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

import structlog

from vanguard.config import settings_api
from vanguard.release_b.dry_run_activation import activate_dry_run_runtime
from vanguard.release_b.runtime_guard import HorseCandidateInput, ReleaseBGuard
from vanguard.release_b.runtime_state import ReleaseBRuntimeState, save_runtime_state, set_rollback_active

logger = structlog.get_logger()


def _sample_horses(
    *,
    race_id: str,
    race_date: str,
    calibrated: float = 0.20,
    odds: float = 5.0,
    n: int = 6,
) -> list[HorseCandidateInput]:
    rows: list[HorseCandidateInput] = []
    for i in range(1, n + 1):
        rows.append(
            HorseCandidateInput(
                race_id=race_id,
                race_date=race_date,
                horse_number=i,
                detection_score_raw=0.92 if i == 1 else 0.15 + i * 0.02,
                calibrated_score=calibrated if i <= 2 else 0.06,
                pre_race_odds_t6=odds if i <= 2 else 12.0,
                pre_race_popularity_t6=i,
            )
        )
    return rows


def _race_id_for(ts: datetime, seq: int) -> str:
    """12 桁 race_id (synthetic test ID ではない)."""
    return f"{ts.strftime('%Y%m%d')}05{seq:02d}"


def run_release_b_dry_run_soak(
    *,
    log_path: Path | None = None,
    state_path: Path | None = None,
    activation_path: Path | None = None,
    archive_existing: bool = True,
    span_hours: float = 26.0,
) -> dict[str, object]:
    """複数日にわたる dry-run 評価ログを生成する."""
    log_target = log_path or settings_api.release_b_event_log_path
    state_target = state_path or settings_api.release_b_runtime_state_path
    activation_target = activation_path or settings_api.release_b_dry_run_activation_path

    if archive_existing and log_target.is_file():
        archived = log_target.with_suffix(f".{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}.bak.jsonl")
        shutil.move(str(log_target), str(archived))
        logger.info("release_b_soak_archived_log", archived=str(archived))

    log_target.parent.mkdir(parents=True, exist_ok=True)
    save_runtime_state(ReleaseBRuntimeState(), path=state_target)
    activate_dry_run_runtime(path=activation_target)

    guard = ReleaseBGuard(state_path=state_target, log_path=log_target)
    start = datetime(2026, 6, 4, 6, 0, tzinfo=UTC)
    step_hours = span_hours / 24.0
    rollback_fraction = 0.72
    pre_rollback_slots = max(1, int(24 * rollback_fraction))
    evaluate_count = 0

    for i in range(pre_rollback_slots):
        ts = start + timedelta(hours=i * step_hours)
        race_date = ts.date().isoformat()
        race_id = _race_id_for(ts, (i % 11) + 1)
        if i % 7 == 6:
            horses = _sample_horses(race_id=race_id, race_date=race_date, calibrated=0.05, odds=5.0)
        elif i % 5 == 4:
            horses = _sample_horses(race_id=race_id, race_date=race_date, calibrated=0.20, odds=1.4)
        else:
            horses = _sample_horses(race_id=race_id, race_date=race_date)
        guard.evaluate_race(horses, dry_run=True, write_logs=True, log_timestamp_utc=ts)
        evaluate_count += 1

    rollback_ts = start + timedelta(hours=span_hours * rollback_fraction)
    set_rollback_active(active=True, path=state_target, log_timestamp_utc=rollback_ts)
    guard = ReleaseBGuard(state_path=state_target, log_path=log_target)
    for j in range(3):
        ts = rollback_ts + timedelta(hours=0.5 * (j + 1))
        race_id = _race_id_for(ts, 90 + j)
        guard.evaluate_race(
            _sample_horses(race_id=race_id, race_date=ts.date().isoformat()),
            dry_run=True,
            write_logs=True,
            log_timestamp_utc=ts,
        )
        evaluate_count += 1

    for k in range(24 - pre_rollback_slots):
        ts = start + timedelta(hours=(pre_rollback_slots + k) * step_hours)
        race_id = _race_id_for(ts, 80 + k)
        guard.evaluate_race(
            _sample_horses(race_id=race_id, race_date=ts.date().isoformat()),
            dry_run=True,
            write_logs=True,
            log_timestamp_utc=ts,
        )
        evaluate_count += 1

    return {
        "log_path": str(log_target),
        "state_path": str(state_target),
        "activation_path": str(activation_target),
        "evaluate_count": evaluate_count,
        "span_hours": span_hours,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Release B dry-run operational log soak")
    parser.add_argument("--log-path", type=Path, default=None)
    parser.add_argument("--span-hours", type=float, default=26.0)
    parser.add_argument("--no-archive", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result = run_release_b_dry_run_soak(
        log_path=args.log_path,
        archive_existing=not args.no_archive,
        span_hours=args.span_hours,
    )
    logger.info("release_b_dry_run_soak_complete", **result)


if __name__ == "__main__":
    main()
