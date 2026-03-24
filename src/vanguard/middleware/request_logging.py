"""HTTP リクエストを structlog で記録するミドルウェア."""

from __future__ import annotations

import time

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger()

# クエリ文字列のログ上限。長大な URL 対策。
_MAX_QUERY_LOG_LEN = 256


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """メソッド・パス・ステータス・処理時間・クライアントを 1 行で記録する."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = time.perf_counter()
        client_host = request.client.host if request.client else None
        path = request.url.path
        method = request.method
        raw_query = request.url.query
        query_logged: str | None
        if not raw_query:
            query_logged = None
        elif len(raw_query) <= _MAX_QUERY_LOG_LEN:
            query_logged = raw_query
        else:
            query_logged = f"{raw_query[:_MAX_QUERY_LOG_LEN]}..."

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.exception(
                "HTTP リクエスト処理中に未捕捉例外",
                method=method,
                path=path,
                query=query_logged,
                client_host=client_host,
                duration_ms=duration_ms,
            )
            raise

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "HTTP リクエスト",
            method=method,
            path=path,
            query=query_logged,
            status_code=response.status_code,
            client_host=client_host,
            duration_ms=duration_ms,
        )
        return response
