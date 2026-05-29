#!/usr/bin/env python3
"""マルチユーザー Phase 5 切替スモーク — 認証 fail-closed と公開経路の確認."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

import structlog

logger = structlog.get_logger()

DEFAULT_API_BASE = "http://127.0.0.1:8000"
DEFAULT_FRONTEND_BASE = "http://127.0.0.1:3000"


@dataclass(frozen=True, slots=True)
class SmokeResult:
    """1 チェック項目の結果."""

    name: str
    passed: bool
    detail: str


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """リダイレクトを追従せず、307/302 をそのまま返す."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> urllib.request.Request | None:
        return None


def _fetch_status(
    *,
    url: str,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, str]:
    """HTTP ステータスと Location ヘッダを返す."""
    req_headers = dict(headers or {})
    if body is not None and "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=req_headers)
    opener = urllib.request.build_opener(_NoRedirectHandler)
    try:
        with opener.open(req, timeout=15) as resp:
            location = resp.headers.get("Location", "")
            return resp.status, location
    except urllib.error.HTTPError as exc:
        location = exc.headers.get("Location", "") if exc.headers else ""
        return exc.code, location


def run_smoke(*, api_base: str, frontend_base: str | None) -> list[SmokeResult]:
    """API / フロントの切替スモークを実行する."""
    api_base = api_base.rstrip("/")
    results: list[SmokeResult] = []

    health_code, _ = _fetch_status(url=f"{api_base}/health")
    results.append(
        SmokeResult(
            name="api_health",
            passed=health_code == 200,
            detail=f"GET /health -> {health_code}",
        )
    )

    races_code, _ = _fetch_status(url=f"{api_base}/api/races/dates")
    results.append(
        SmokeResult(
            name="api_unauthenticated_401",
            passed=races_code == 401,
            detail=f"GET /api/races/dates (no auth) -> {races_code} (expect 401)",
        )
    )

    internal_body = json.dumps(
        {"email": "smoke@example.com", "display_name": "Smoke"},
    ).encode()
    internal_code, _ = _fetch_status(
        url=f"{api_base}/api/internal/auth/upsert-on-login",
        method="POST",
        body=internal_body,
    )
    results.append(
        SmokeResult(
            name="internal_auth_rejects_unsigned",
            passed=internal_code == 401,
            detail=f"POST /api/internal/auth/upsert-on-login (no secret) -> {internal_code}",
        )
    )

    if frontend_base is not None:
        frontend_base = frontend_base.rstrip("/")
        pro_code, location = _fetch_status(url=f"{frontend_base}/pro")
        login_redirect = pro_code in (301, 302, 307, 308) and "/login" in location
        results.append(
            SmokeResult(
                name="frontend_pro_redirects_login",
                passed=login_redirect,
                detail=f"GET /pro -> {pro_code} Location={location!r}",
            )
        )

        proxy_code, _ = _fetch_status(url=f"{frontend_base}/api/races/dates")
        results.append(
            SmokeResult(
                name="frontend_api_unauthenticated_401",
                passed=proxy_code == 401,
                detail=f"GET /api/races/dates (no auth) -> {proxy_code} (expect 401)",
            )
        )

    return results


def main() -> None:
    """CLI エントリポイント."""
    parser = argparse.ArgumentParser(description="マルチユーザー Phase 5 切替スモーク")
    parser.add_argument(
        "--api-base",
        default=DEFAULT_API_BASE,
        help=f"FastAPI ベース URL (default: {DEFAULT_API_BASE})",
    )
    parser.add_argument(
        "--frontend-base",
        default=DEFAULT_FRONTEND_BASE,
        help=f"Next.js ベース URL (省略時 skip: {DEFAULT_FRONTEND_BASE})",
    )
    parser.add_argument(
        "--api-only",
        action="store_true",
        help="フロントチェックをスキップ",
    )
    args = parser.parse_args()

    frontend = None if args.api_only else args.frontend_base
    results = run_smoke(api_base=args.api_base, frontend_base=frontend)

    failed = [item for item in results if not item.passed]
    for item in results:
        level = "info" if item.passed else "error"
        getattr(logger, level)(item.name, detail=item.detail, passed=item.passed)

    if failed:
        names = ", ".join(item.name for item in failed)
        msg = f"スモーク失敗: {names}"
        raise SystemExit(msg)

    logger.info("マルチユーザー切替スモーク PASS", count=len(results))


if __name__ == "__main__":
    main()
