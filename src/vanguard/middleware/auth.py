"""FastAPI 認証ミドルウェア — HMAC identity ヘッダ検証."""

from __future__ import annotations

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from vanguard.app_db.users import refresh_user_status
from vanguard.auth.context import AUTH_HEADER, DevBypassUser, UserContext
from vanguard.auth.hmac import AuthTokenError, verify_auth_token
from vanguard.config import settings_api, settings_app_auth
from vanguard.exceptions import DbConnectionError, VanguardError

logger = structlog.get_logger()


def _json_error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": code, "message": message})


def _is_public_path(path: str) -> bool:
    if path == "/health":
        return True
    if not settings_api.api_docs_enabled:
        return False
    if path in {"/openapi.json", "/docs", "/redoc"}:
        return True
    return path.startswith("/docs/")


def _is_internal_api_path(path: str) -> bool:
    return path.startswith("/api/internal/")


def _is_unlisted_path(path: str) -> bool:
    """許可リスト外のパス (deny-by-default). ``/api/*`` と公開パス以外を拒否する."""
    if _is_public_path(path):
        return False
    if _is_internal_api_path(path):
        return False
    return not path.startswith("/api/")


def _auth_not_configured() -> bool:
    return not settings_app_auth.internal_auth_secret.strip() and not settings_app_auth.auth_bypass_enabled


class AuthMiddleware(BaseHTTPMiddleware):
    """``X-Vanguard-Auth`` HMAC を検証し ``request.state.user`` を設定する."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path

        if _is_public_path(path):
            return await call_next(request)

        # /api/internal/ は HMAC ミドルウェアをバイパスする。
        # 各ルートハンドラが X-Vanguard-Internal-Secret ヘッダを
        # _verify_internal_secret() で独自検証すること (internal_auth.py 参照)。
        if _is_internal_api_path(path):
            return await call_next(request)

        if _is_unlisted_path(path):
            return _json_error(404, "NOT_FOUND", "Not Found")

        if _auth_not_configured():
            logger.error("認証 secret 未設定のため API を拒否", path=path)
            return _json_error(
                503,
                "AUTH_NOT_CONFIGURED",
                "認証が設定されていないため API を利用できない",
            )

        if settings_app_auth.auth_bypass_enabled:
            if settings_app_auth.is_production:
                logger.error("本番環境で VANGUARD_AUTH_BYPASS が有効")
                return _json_error(
                    503,
                    "AUTH_BYPASS_FORBIDDEN",
                    "認証バイパスは本番環境では使用不可",
                )
            request.state.user = DevBypassUser().to_context()
            return await call_next(request)

        token = request.headers.get(AUTH_HEADER)
        if not token:
            return _json_error(401, "AUTH_REQUIRED", "認証ヘッダが必要")

        try:
            user = verify_auth_token(
                token,
                secret=settings_app_auth.internal_auth_secret,
                jti_store_path=settings_app_auth.auth_jti_store_path,
            )
        except AuthTokenError as e:
            logger.warning("認証トークン検証失敗", error=str(e), path=path)
            return _json_error(401, "AUTH_INVALID", str(e))

        try:
            record = refresh_user_status(user)
        except DbConnectionError as e:
            logger.error("認証サービス DB 接続失敗", error=str(e), user_id=user.user_id)
            return _json_error(503, "SERVICE_UNAVAILABLE", "認証サービスが一時的に利用できない")
        except VanguardError:
            return _json_error(401, "AUTH_INVALID", "ユーザーが存在しない")
        except Exception as e:
            logger.error("ユーザー再読込失敗", error=str(e), user_id=user.user_id)
            return _json_error(401, "AUTH_INVALID", "ユーザーが存在しない")

        if record.status == "disabled":
            return _json_error(403, "USER_DISABLED", "ユーザーは無効化されている")

        request.state.user = UserContext(
            user_id=record.user_id,
            email=record.email,
            role=record.role,
            status=record.status,
        )

        if self._requires_active_user(path, request.method) and record.status != "active":
            return _json_error(403, "USER_PENDING", "承認待ちのため利用不可")

        return await call_next(request)

    @staticmethod
    def _requires_active_user(path: str, method: str) -> bool:
        return not (path == "/api/me" and method in ("GET", "PATCH"))
