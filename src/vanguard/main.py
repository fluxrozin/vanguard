"""FastAPI エントリーポイント."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from vanguard.api.routes.admin_prediction_history import router as admin_prediction_history_router
from vanguard.api.routes.admin_users import router as admin_users_router
from vanguard.api.routes.dev import router as dev_router
from vanguard.api.routes.internal_auth import router as internal_auth_router
from vanguard.api.routes.me import router as me_router
from vanguard.api.routes.monitoring import router as monitoring_router
from vanguard.api.routes.play_sessions import router as play_sessions_router
from vanguard.api.routes.portfolio import router as portfolio_router
from vanguard.api.routes.predictions import router as predictions_router
from vanguard.api.routes.races import router as races_router
from vanguard.app_db import run_app_db_migrations, seed_bootstrap_admin
from vanguard.config import settings_api, settings_app_db
from vanguard.middleware.auth import AuthMiddleware
from vanguard.middleware.request_logging import RequestLoggingMiddleware
from vanguard.scheduler.auto_predict import start_auto_predict_scheduler, stop_auto_predict_scheduler
from vanguard.services.prediction_storage_bootstrap import ensure_prediction_storage_ready


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """起動時に app-db マイグレーションと bootstrap seed を実行する."""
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
# 本番でフロントと API を別オリジンにする場合は VANGUARD_CORS_EXTRA_ORIGINS にフロントの URL を追加する。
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
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)  # type: ignore[arg-type]
app.add_middleware(AuthMiddleware)  # type: ignore[arg-type]

app.include_router(internal_auth_router, prefix="/api")
app.include_router(admin_users_router, prefix="/api")
app.include_router(admin_prediction_history_router, prefix="/api")
app.include_router(me_router, prefix="/api")
app.include_router(monitoring_router, prefix="/api")
app.include_router(races_router, prefix="/api")
app.include_router(predictions_router, prefix="/api")
app.include_router(portfolio_router, prefix="/api")
app.include_router(play_sessions_router, prefix="/api")
app.include_router(dev_router, prefix="/api")


@app.get("/health")
def health() -> dict[str, str]:
    """ヘルスチェック (認証不要)."""
    return {"status": "ok"}
