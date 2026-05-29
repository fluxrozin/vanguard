#!/usr/bin/env python3
"""app-db / var から分析用 export を生成する (Phase 3 正本)."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, date, datetime
from pathlib import Path

import structlog

from vanguard.app_db.auto_predict_runs import list_auto_predict_runs
from vanguard.app_db.users import list_admin_users
from vanguard.config import settings_api
from vanguard.exceptions import DbConnectionError
from vanguard.services.prediction_snapshot_store import list_prediction_snapshots

logger = structlog.get_logger()

DEFAULT_EXPORT_DIR = Path("work/exports")


def export_users(*, output_dir: Path) -> Path:
    """users テーブルを JSON export する."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    out_path = output_dir / f"users_{stamp}.json"
    try:
        rows = list_admin_users(status=None)
    except DbConnectionError as exc:
        msg = f"app-db 未接続のため users export 不可: {exc}"
        raise SystemExit(msg) from exc
    payload = [
        {
            "user_id": row.user_id,
            "email": row.email,
            "display_name": row.display_name,
            "role": row.role,
            "status": row.status,
            "kelly_bankroll_jpy": row.kelly_bankroll_jpy,
            "max_bet_per_race_jpy": row.max_bet_per_race_jpy,
            "max_bet_per_day_jpy": row.max_bet_per_day_jpy,
            "created_at": row.created_at.isoformat(),
            "last_login_at": row.last_login_at.isoformat() if row.last_login_at else None,
        }
        for row in rows
    ]
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("users export 完了", path=str(out_path), count=len(payload))
    return out_path


def export_predictions_for_user(*, user_id: str, output_dir: Path) -> Path:
    """var/predictions/{user_id}/ を JSONL export する."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    out_path = output_dir / f"predictions_{user_id}_{stamp}.jsonl"
    base = settings_api.prediction_snapshots_dir / user_id
    if not base.is_dir():
        out_path.write_text("", encoding="utf-8")
        logger.info("predictions export 完了 (0 件)", path=str(out_path), user_id=user_id)
        return out_path

    lines: list[str] = []
    for race_dir in sorted(base.iterdir()):
        if not race_dir.is_dir():
            continue
        race_id = race_dir.name
        for item in list_prediction_snapshots(user_id=user_id, race_id=race_id):
            lines.append(
                json.dumps(
                    {
                        "user_id": user_id,
                        "race_id": race_id,
                        "prediction_version": item.prediction_version,
                        "generated_at": item.generated_at,
                        "decision": item.decision,
                        "total_recommended_bet": item.total_recommended_bet,
                        "ticket_count": item.ticket_count,
                    },
                    ensure_ascii=False,
                )
            )
    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    logger.info("predictions export 完了", path=str(out_path), user_id=user_id, rows=len(lines))
    return out_path


def export_auto_predict_runs(*, output_dir: Path, race_date: date | None = None) -> Path:
    """auto_predict_runs テーブルを CSV export する."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    out_path = output_dir / f"auto_predict_{stamp}.csv"
    try:
        rows = list_auto_predict_runs(race_date=race_date)
    except DbConnectionError as exc:
        msg = f"app-db 未接続のため auto_predict_runs export 不可: {exc}"
        raise SystemExit(msg) from exc

    fieldnames = [
        "race_id",
        "race_date",
        "user_id",
        "status",
        "skip_reason",
        "job_id",
        "triggered_at",
        "finished_at",
        "error_message",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "race_id": row.race_id,
                    "race_date": row.race_date.isoformat(),
                    "user_id": row.user_id,
                    "status": row.status,
                    "skip_reason": row.skip_reason or "",
                    "job_id": row.job_id or "",
                    "triggered_at": row.triggered_at.isoformat(),
                    "finished_at": row.finished_at.isoformat() if row.finished_at else "",
                    "error_message": row.error_message or "",
                }
            )
    logger.info("auto_predict_runs export 完了", path=str(out_path), count=len(rows))
    return out_path


def main() -> None:
    """CLI エントリポイント."""
    parser = argparse.ArgumentParser(description="Vanguard app データ export")
    parser.add_argument(
        "--target",
        choices=("users", "predictions", "auto-predict-runs", "all"),
        default="all",
        help="export 対象",
    )
    parser.add_argument("--user-id", default="", help="predictions export 対象 user_id (省略時は全 UUID ディレクトリ)")
    parser.add_argument("--race-date", default="", help="auto-predict-runs export の race_date (YYYY-MM-DD)")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    args = parser.parse_args()

    race_date: date | None = None
    if args.race_date:
        race_date = date.fromisoformat(args.race_date)

    if args.target in ("users", "all"):
        export_users(output_dir=args.output_dir)

    if args.target in ("auto-predict-runs", "all"):
        export_auto_predict_runs(output_dir=args.output_dir, race_date=race_date)

    if args.target in ("predictions", "all"):
        base = settings_api.prediction_snapshots_dir
        if args.user_id:
            export_predictions_for_user(user_id=args.user_id, output_dir=args.output_dir)
        elif base.is_dir():
            for child in sorted(base.iterdir()):
                if child.is_dir() and len(child.name) == 36:
                    export_predictions_for_user(user_id=child.name, output_dir=args.output_dir)


if __name__ == "__main__":
    main()
