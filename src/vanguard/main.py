"""FastAPI エントリーポイント."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from vanguard.api.routes.admin_prediction_history import router as admin_prediction_history_router
from vanguard.api.routes.admin_users import router as admin_users_router
from vanguard.api.routes.dashboard_v2 import router as dashboard_v2_router
from vanguard.api.routes.dev import router as dev_router
from vanguard.api.routes.internal_auth import router as internal_auth_router
from vanguard.api.routes.me import router as me_router
from vanguard.api.routes.monitoring import router as monitoring_router
from vanguard.api.routes.portfolio import router as portfolio_router
from vanguard.api.routes.predictions import router as predictions_router
from vanguard.api.routes.races import router as races_router
from vanguard.api.routes.release_b_experimental import router as release_b_experimental_router
from vanguard.app_db import run_app_db_migrations, seed_bootstrap_admin
from vanguard.auth.context import AUTH_HEADER
from vanguard.config import settings_api, settings_app_auth, settings_app_db
from vanguard.middleware.auth import AuthMiddleware
from vanguard.middleware.request_logging import RequestLoggingMiddleware
from vanguard.scheduler.auto_predict import start_auto_predict_scheduler, stop_auto_predict_scheduler
from vanguard.services.prediction_storage_bootstrap import ensure_prediction_storage_ready

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """起動時に app-db マイグレーションと bootstrap seed を実行する."""
    if settings_app_auth.auth_bypass_enabled and settings_app_auth.is_production:
        msg = "VANGUARD_AUTH_BYPASS は本番環境 (VANGUARD_ENV=production) では使用不可"
        raise RuntimeError(msg)
    if settings_app_db.is_configured:
        run_app_db_migrations()
        seed_bootstrap_admin()
    ensure_prediction_storage_ready()
    start_auto_predict_scheduler()
    try:
        yield
    finally:
        await stop_auto_predict_scheduler()


_docs_enabled = settings_api.api_docs_enabled
app = FastAPI(
    title="Vanguard API",
    description="競馬予測・馬券戦略立案システムの API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if _docs_enabled else None,
    redoc_url="/redoc" if _docs_enabled else None,
    openapi_url="/openapi.json" if _docs_enabled else None,
)

# 開発環境では localhost / 127.0.0.1 / WSL の転送先 IP からのアクセスを許可する。
# 本番 (VANGUARD_ENV=production) では CORS 既定を空とし、VANGUARD_CORS_EXTRA_ORIGINS で明示指定する。
if settings_app_auth.is_production:
    _DEFAULT_CORS_ORIGINS: list[str] = []
else:
    _DEFAULT_CORS_ORIGINS = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://10.255.255.254:3000",
    ]
_ALLOWED_ORIGINS = list(
    dict.fromkeys(_DEFAULT_CORS_ORIGINS + settings_api.cors_allow_origins_extra()),
)

app.add_middleware(
    CORSMiddleware,  # type: ignore[arg-type]
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization", AUTH_HEADER],
)
app.add_middleware(RequestLoggingMiddleware)  # type: ignore[arg-type]
app.add_middleware(AuthMiddleware)  # type: ignore[arg-type]


@app.exception_handler(Exception)
async def _generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """未捕捉例外をログに残し、スタックトレースを露出しない JSON を返す."""
    logger.error("未捕捉例外", path=str(request.url.path), exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "内部エラーが発生した"},
    )


app.include_router(internal_auth_router, prefix="/api")
app.include_router(admin_users_router, prefix="/api")
app.include_router(admin_prediction_history_router, prefix="/api")
app.include_router(me_router, prefix="/api")
app.include_router(monitoring_router, prefix="/api")
app.include_router(dashboard_v2_router, prefix="/api")
app.include_router(races_router, prefix="/api")
app.include_router(predictions_router, prefix="/api")
app.include_router(portfolio_router, prefix="/api")
app.include_router(dev_router, prefix="/api")
app.include_router(release_b_experimental_router, prefix="/api")


@app.get("/health")
def health() -> dict[str, str]:
    """ヘルスチェック (認証不要)."""
    return {"status": "ok"}
