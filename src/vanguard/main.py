"""FastAPI エントリーポイント."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from vanguard.api.routes.monitoring import router as monitoring_router
from vanguard.api.routes.play_sessions import router as play_sessions_router
from vanguard.api.routes.portfolio import router as portfolio_router
from vanguard.api.routes.predictions import router as predictions_router
from vanguard.api.routes.races import router as races_router
from vanguard.config import settings_api
from vanguard.middleware.request_logging import RequestLoggingMiddleware

app = FastAPI(
    title="Vanguard API",
    description="競馬予測・馬券戦略立案システムの API",
    version="0.1.0",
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

app.include_router(monitoring_router, prefix="/api")
app.include_router(races_router, prefix="/api")
app.include_router(predictions_router, prefix="/api")
app.include_router(portfolio_router, prefix="/api")
app.include_router(play_sessions_router, prefix="/api")
