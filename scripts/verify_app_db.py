#!/usr/bin/env python3
"""app-db 基盤検証 — Phase 0 Gate 0."""

from __future__ import annotations

import argparse
import csv
import json
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.app_db.auto_predict_runs import list_auto_predict_runs
from vanguard.app_db.connection import dict_cursor, get_app_connection
from vanguard.app_db.migrate import run_app_db_migrations
from vanguard.app_db.users import list_admin_users
from vanguard.config import settings_app_db, settings_db

logger = structlog.get_logger()

EXPECTED_ALEMBIC_HEAD = "001_initial_schema"
REQUIRED_TABLES = (
    "users",
    "user_daily_spend",
    "race_inference_cache",
    "auto_predict_runs",
    "user_race_manual_lock",
)


@dataclass(frozen=True, slots=True)
class VerifyResult:
    """1 チェック項目の結果."""

    name: str
    passed: bool
    detail: str


def _check_url_configured() -> VerifyResult:
    configured = settings_app_db.is_configured
    host = settings_app_db.host
    dbname = settings_app_db.name
    return VerifyResult(
        name="app_db_url_configured",
        passed=configured,
        detail=f"VANGUARD_APP_DATABASE_URL configured={configured} host={host!r} db={dbname!r}",
    )


def _check_connect() -> VerifyResult:
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute("SELECT 1 AS ok")
            row = cur.fetchone()
            ok = row is not None and row["ok"] == 1
    except Exception as exc:
        return VerifyResult(name="app_db_connect", passed=False, detail=str(exc))
    return VerifyResult(name="app_db_connect", passed=ok, detail="SELECT 1 OK")


def _check_alembic_head() -> VerifyResult:
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute("SELECT version_num FROM alembic_version LIMIT 1")
            row = cur.fetchone()
    except Exception as exc:
        return VerifyResult(name="alembic_at_head", passed=False, detail=str(exc))
    if row is None:
        return VerifyResult(
            name="alembic_at_head",
            passed=False,
            detail="alembic_version が空",
        )
    version = str(row["version_num"])
    passed = version == EXPECTED_ALEMBIC_HEAD
    return VerifyResult(
        name="alembic_at_head",
        passed=passed,
        detail=f"version_num={version!r} (expect {EXPECTED_ALEMBIC_HEAD!r})",
    )


def _check_required_tables() -> VerifyResult:
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                """
            )
            existing = {str(row["table_name"]) for row in cur.fetchall()}
    except Exception as exc:
        return VerifyResult(name="required_tables", passed=False, detail=str(exc))
    missing = [name for name in REQUIRED_TABLES if name not in existing]
    passed = not missing
    detail = "all present" if passed else f"missing={missing}"
    return VerifyResult(name="required_tables", passed=passed, detail=detail)


def _check_jvstable_separation() -> VerifyResult:
    if not settings_app_db.is_configured:
        return VerifyResult(
            name="jvstable_separation",
            passed=False,
            detail="app-db URL 未設定",
        )
    if settings_app_db.name != "vanguard_app":
        return VerifyResult(
            name="jvstable_separation",
            passed=False,
            detail=f"app dbname={settings_app_db.name!r} (expect vanguard_app)",
        )
    jv_host = settings_db.host.strip()
    jv_name = settings_db.name.strip()
    if not jv_host:
        return VerifyResult(
            name="jvstable_separation",
            passed=True,
            detail="JVStable DB_HOST 未設定 — compose 単体検証として PASS",
        )
    same_endpoint = (
        settings_app_db.host == jv_host and settings_app_db.port == settings_db.port and settings_app_db.name == jv_name
    )
    passed = not same_endpoint
    detail = (
        f"app={settings_app_db.host}:{settings_app_db.port}/{settings_app_db.name} "
        f"jv={jv_host}:{settings_db.port}/{jv_name}"
    )
    return VerifyResult(name="jvstable_separation", passed=passed, detail=detail)


def _check_migration_idempotent() -> VerifyResult:
    try:
        run_app_db_migrations()
        run_app_db_migrations()
    except Exception as exc:
        return VerifyResult(name="migration_idempotent", passed=False, detail=str(exc))
    return VerifyResult(
        name="migration_idempotent",
        passed=True,
        detail="run_app_db_migrations x2 OK",
    )


def _write_users_export(*, output_dir: Path) -> Path:
    """users を JSON export しパスを返す."""
    rows = list_admin_users(status=None)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    out_path = output_dir / f"users_{stamp}.json"
    payload = [{"user_id": row.user_id, "email": row.email} for row in rows]
    out_path.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


def _write_auto_predict_runs_export(*, output_dir: Path) -> Path:
    """auto_predict_runs を CSV export しパスを返す."""
    rows = list_auto_predict_runs()
    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    out_path = output_dir / f"auto_predict_{stamp}.csv"
    fieldnames = ["race_id", "race_date", "user_id", "status"]
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "race_id": row.race_id,
                    "race_date": row.race_date.isoformat(),
                    "user_id": row.user_id,
                    "status": row.status,
                }
            )
    return out_path


def _check_export_users(*, output_dir: Path) -> VerifyResult:
    try:
        path = _write_users_export(output_dir=output_dir)
    except Exception as exc:
        return VerifyResult(name="export_users", passed=False, detail=str(exc))
    passed = path.is_file()
    return VerifyResult(
        name="export_users",
        passed=passed,
        detail=f"wrote {path.name}" if passed else "file missing",
    )


def _check_export_auto_predict_runs(*, output_dir: Path) -> VerifyResult:
    try:
        path = _write_auto_predict_runs_export(output_dir=output_dir)
    except Exception as exc:
        return VerifyResult(name="export_auto_predict_runs", passed=False, detail=str(exc))
    passed = path.is_file()
    return VerifyResult(
        name="export_auto_predict_runs",
        passed=passed,
        detail=f"wrote {path.name}" if passed else "file missing",
    )


def run_verify(*, skip_migration_rerun: bool = False) -> list[VerifyResult]:
    """app-db Gate 0 検証を実行する."""
    results: list[VerifyResult] = [
        _check_url_configured(),
    ]
    if not results[0].passed:
        return results

    results.extend(
        [
            _check_connect(),
            _check_alembic_head(),
            _check_required_tables(),
            _check_jvstable_separation(),
        ]
    )
    if not skip_migration_rerun:
        results.append(_check_migration_idempotent())

    with tempfile.TemporaryDirectory(prefix="verify_app_db_") as tmp:
        export_dir = Path(tmp)
        results.extend(
            [
                _check_export_users(output_dir=export_dir),
                _check_export_auto_predict_runs(output_dir=export_dir),
            ]
        )
    return results


def main() -> None:
    """CLI エントリポイント."""
    parser = argparse.ArgumentParser(description="app-db 基盤検証 (Phase 0 Gate 0)")
    parser.add_argument(
        "--skip-migration-rerun",
        action="store_true",
        help="Alembic 再実行チェックをスキップ",
    )
    args = parser.parse_args()

    results = run_verify(skip_migration_rerun=args.skip_migration_rerun)
    failed = [item for item in results if not item.passed]
    for item in results:
        level = "info" if item.passed else "error"
        getattr(logger, level)(item.name, detail=item.detail, passed=item.passed)

    if failed:
        names = ", ".join(item.name for item in failed)
        msg = f"app-db 検証失敗: {names}"
        raise SystemExit(msg)

    logger.info("app-db 基盤検証 PASS", count=len(results))


if __name__ == "__main__":
    main()
