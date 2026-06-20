"""アプリケーション設定.

pydantic BaseSettings を用いて環境変数および .env ファイルから設定値をロードする。
"""

import os
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings


def _parse_database_url(url: str) -> dict[str, Any]:
    """``postgresql://`` / ``postgres://`` URL を ``DB_*`` フラット辞書に変換する."""
    raw = url.strip().replace("postgresql+psycopg2://", "postgresql://", 1)
    if not raw.startswith(("postgresql://", "postgres://")):
        msg = f"DATABASE_URL は postgresql:// または postgres:// で始まる必要がある: {url[:32]}..."
        raise ValueError(msg)
    parsed = urlparse(raw)
    if not parsed.hostname:
        msg = "DATABASE_URL にホスト名がない"
        raise ValueError(msg)
    path = (parsed.path or "").lstrip("/")
    if not path:
        msg = "DATABASE_URL にデータベース名 (パス) がない"
        raise ValueError(msg)
    user = unquote(parsed.username or "")
    password = unquote(parsed.password or "")
    port = int(parsed.port) if parsed.port is not None else 5432
    return {
        "DB_HOST": parsed.hostname,
        "DB_PORT": port,
        "DB_NAME": path,
        "DB_USER": user,
        "DB_PASSWORD": password,
    }


class DatabaseSettings(BaseSettings):
    """PostgreSQL 接続設定.

    Attributes:
        host: DB ホスト名.
        port: DB ポート番号.
        name: DB 名.
        user: DB ユーザー名.
        password: DB パスワード.

    ``DATABASE_URL`` または ``VANGUARD_DATABASE_URL`` が非空のときは
    それを解析し、同じキーの ``DB_*`` より優先する。
    """

    host: str = Field(alias="DB_HOST")
    port: int = Field(default=5432, alias="DB_PORT")
    name: str = Field(alias="DB_NAME")
    user: str = Field(alias="DB_USER")
    password: str = Field(alias="DB_PASSWORD")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @model_validator(mode="before")
    @classmethod
    def _merge_database_url(cls, data: Any) -> Any:
        d = dict(data) if isinstance(data, dict) else {}
        url = ""
        for key in ("DATABASE_URL", "VANGUARD_DATABASE_URL"):
            raw = d.get(key)
            if isinstance(raw, str) and raw.strip():
                url = raw.strip()
                break
        if not url:
            url = (os.environ.get("DATABASE_URL") or os.environ.get("VANGUARD_DATABASE_URL") or "").strip()
        if not url:
            env_path = Path(".env")
            if env_path.is_file():
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    s = line.strip()
                    if not s or s.startswith("#"):
                        continue
                    for prefix in ("DATABASE_URL=", "VANGUARD_DATABASE_URL="):
                        if s.startswith(prefix):
                            url = s[len(prefix) :].strip().strip('"').strip("'")
                            break
                    if url:
                        break
        if url:
            d.update(_parse_database_url(url))
        return d

    @property
    def dsn(self) -> str:
        """libpq 形式の接続文字列を返す."""
        return f"host={self.host} port={self.port} dbname={self.name} user={self.user} password={self.password}"


class AnalysisSettings(BaseSettings):
    """バックテスト分析の設定.

    Attributes:
        odds_cap: 大穴キャップ値(この値を超えるオッズは切り詰められる).
        alpha_strict: エッジ認定基準のオッズ係数(保守的).
        alpha_standard: 標準的なオッズ係数(参考値).
        min_bets_for_edge: エッジ認定に必要な最小賭け回数.
        p_value_threshold: エッジ認定の p 値閾値.
        kelly_fraction: Kelly Criterion の端数(1/4 Kelly).
        base_bet_amount: 均等賭けの基本金額(円).
    """

    odds_cap: float = 50.0
    alpha_strict: float = 0.85
    alpha_standard: float = 0.90
    min_bets_for_edge: int = 50
    p_value_threshold: float = 0.05
    kelly_fraction: float = 0.25
    base_bet_amount: int = 100

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


class AppDatabaseSettings(BaseSettings):
    """vanguard_app PostgreSQL 接続設定 (JVStable DB_* とは別).

    Attributes:
        database_url: ``VANGUARD_APP_DATABASE_URL`` — compose 内 ``app-db:5432`` 等.
    """

    database_url: str = Field(default="", alias="VANGUARD_APP_DATABASE_URL")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @property
    def is_configured(self) -> bool:
        """接続 URL が設定されているか."""
        return bool(self.database_url.strip())

    @property
    def host(self) -> str:
        """DB ホスト名."""
        if not self.is_configured:
            return ""
        return str(_parse_database_url(self.database_url)["DB_HOST"])

    @property
    def port(self) -> int:
        """DB ポート番号."""
        if not self.is_configured:
            return 5432
        return int(_parse_database_url(self.database_url)["DB_PORT"])

    @property
    def name(self) -> str:
        """DB 名."""
        if not self.is_configured:
            return ""
        return str(_parse_database_url(self.database_url)["DB_NAME"])

    @property
    def user(self) -> str:
        """DB ユーザー名."""
        if not self.is_configured:
            return ""
        return str(_parse_database_url(self.database_url)["DB_USER"])

    @property
    def password(self) -> str:
        """DB パスワード."""
        if not self.is_configured:
            return ""
        return str(_parse_database_url(self.database_url)["DB_PASSWORD"])

    @property
    def dsn(self) -> str:
        """libpq 形式の接続文字列を返す."""
        if not self.is_configured:
            return ""
        p = _parse_database_url(self.database_url)
        return (
            f"host={p['DB_HOST']} port={p['DB_PORT']} dbname={p['DB_NAME']} "
            f"user={p['DB_USER']} password={p['DB_PASSWORD']}"
        )


class UserBudgetDefaults(BaseSettings):
    """pending ユーザー作成時・bootstrap admin の既定予算."""

    kelly_bankroll_jpy: int = Field(default=857_000, alias="VANGUARD_USER_BUDGET_DEFAULT_KELLY_BANKROLL_JPY")
    max_bet_per_race_jpy: int = Field(default=5_000, alias="VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_RACE_JPY")
    max_bet_per_day_jpy: int = Field(default=180_000, alias="VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_DAY_JPY")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


class AppAuthSettings(BaseSettings):
    """マルチユーザー認証・内部 API 設定."""

    internal_auth_secret: str = Field(default="", alias="VANGUARD_INTERNAL_AUTH_SECRET")
    auth_bypass: bool = Field(default=False, alias="VANGUARD_AUTH_BYPASS")
    bootstrap_admin_email: str = Field(default="", alias="VANGUARD_BOOTSTRAP_ADMIN_EMAIL")
    vanguard_env: str = Field(default="development", alias="VANGUARD_ENV")
    auth_jti_store_path: Path | None = Field(
        default=None,
        alias="VANGUARD_AUTH_JTI_STORE_PATH",
        description="HMAC jti リプレイ防止の共有 JSON ストア。未設定時はプロセス内メモリのみ。",
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @property
    def auth_bypass_enabled(self) -> bool:
        """開発用 auth bypass が有効か (``VANGUARD_AUTH_BYPASS=1``)."""
        return self.auth_bypass

    @property
    def is_production(self) -> bool:
        """本番環境か (``VANGUARD_ENV=production``)."""
        return self.vanguard_env.strip().lower() == "production"


class AutoPredictSettings(BaseSettings):
    """PRO 自動予測スケジューラ設定 (Phase 4 以降で利用)."""

    enabled: bool = Field(default=True, alias="VANGUARD_AUTO_PREDICT_ENABLED")
    poll_seconds: int = Field(default=300, alias="VANGUARD_AUTO_PREDICT_POLL_SECONDS")
    minutes_before: int = Field(default=30, alias="VANGUARD_AUTO_PREDICT_MINUTES_BEFORE")
    minutes_retry_until: int = Field(default=5, alias="VANGUARD_AUTO_PREDICT_MINUTES_RETRY_UNTIL")
    t6_coverage_ratio: float = Field(default=0.8, alias="VANGUARD_AUTO_PREDICT_T6_COVERAGE_RATIO")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


class ApiSettings(BaseSettings):
    """API サーバー周辺設定.

    Attributes:
        cors_extra_origins: CORS の allow_origins に追加するオリジン(カンマ区切り).
            本番でフロントと API を別ホストにする場合に指定する。
    """

    cors_extra_origins: str = Field(
        default="",
        alias="VANGUARD_CORS_EXTRA_ORIGINS",
    )
    prediction_snapshots_dir: Path = Field(
        default_factory=lambda: Path("var/predictions"),
        alias="VANGUARD_PREDICTION_SNAPSHOTS_DIR",
        description="レース別予測スナップショット JSON を置くディレクトリ。再起動後も履歴取得に用いる。",
    )
    play_mode_dir: Path = Field(
        default_factory=lambda: Path("var/play_mode"),
        alias="VANGUARD_PLAY_MODE_DIR",
        description=(
            "PLAY mode セッション状態・予測スナップショットの保存先。Docker では書き込み可能な var 配下を推奨。"
        ),
    )
    portfolio_runtime_override_path: Path = Field(
        default_factory=lambda: Path("var/portfolio_runtime/active_overrides.toml"),
        alias="VANGUARD_PORTFOLIO_RUNTIME_OVERRIDE_PATH",
        description=(
            "PRO 設定 UI commit 先の runtime override TOML。Docker では artifacts が ro のため var 配下を推奨。"
        ),
    )
    portfolio_mutation_preview_dir: Path = Field(
        default_factory=lambda: Path("var/portfolio_mutation_previews"),
        alias="VANGUARD_PORTFOLIO_MUTATION_PREVIEW_DIR",
        description="mutation preview_hash の一時保存先。Docker では var 配下を推奨。",
    )
    auto_halt_release_log_path: Path = Field(
        default_factory=lambda: Path("var/monitoring/auto_halt_releases.jsonl"),
        alias="VANGUARD_AUTO_HALT_RELEASE_LOG_PATH",
        description="auto-halt 手動解除記録 (JSONL)。監査・運用正本。",
    )
    circuit_breaker_audit_log_path: Path = Field(
        default_factory=lambda: Path("var/monitoring/circuit_breaker_audit.jsonl"),
        alias="VANGUARD_CIRCUIT_BREAKER_AUDIT_LOG_PATH",
        description="サーキットブレーカー monitor_only 監査ログ (JSONL)。",
    )
    discretionary_budget_dir: Path = Field(
        default_factory=lambda: Path("var/discretionary_budget"),
        alias="VANGUARD_DISCRETIONARY_BUDGET_DIR",
        description="裁量枠隔離 vessel (週次 1% 上限 · 本格統計から除外)。",
    )
    pipeline_predictions_path: Path | None = Field(
        default=None,
        alias="VANGUARD_PIPELINE_PREDICTIONS_PATH",
        description=(
            "第2段パイプライン用 predictions_meta.csv をファイルパスで固定する。"
            "未設定時は pipeline_predictions_meta_run_name 配下の最新 Run を採用する。"
        ),
    )
    pipeline_predictions_meta_run_name: str = Field(
        default="meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13",
        alias="VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME",
        description=(
            "パイプライン CSV 自動解決時に探索する meta_model_runner の run 名 (artifacts/meta_model/<name>/ 以下の"
            " タイムスタンプ Run のうち predictions_meta.csv の mtime が最新のもの)。"
            "空文字にすると artifacts/meta_model 全体を探索する旧挙動に戻す。"
        ),
    )
    dev_ui_enabled: bool = Field(
        default=False,
        alias="VANGUARD_DEV_UI_ENABLED",
        description="1 のとき Dev UI 向け debug フィールド付与 API ゲートを有効化する (§9.11.4)。",
    )
    api_docs_enabled: bool = Field(
        default=True,
        alias="VANGUARD_API_DOCS_ENABLED",
        description="0 のとき /docs・/redoc・/openapi.json を無効化する (本番推奨)。",
    )
    bet_type_spec: bool = Field(
        default=False,
        alias="VANGUARD_BET_TYPE_SPEC",
        description="1 のとき BetTypeSpec (券種別相対1点掛け金 · C#25) を適用する。",
    )
    bet_type_spec_budget_neutral: bool = Field(
        default=False,
        alias="VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL",
        description="1 のとき BetTypeSpec 適用後にレース合計を OFF 水準へ再スケールする (案 C · SPEC=1 必須)。",
    )
    release_b_experimental_enabled: bool = Field(
        default=False,
        alias="VANGUARD_RELEASE_B_EXPERIMENTAL_ENABLED",
        description="1 のとき Release B admin-only experimental API/UI を有効化する (本番 TOML/flag とは独立)。",
    )
    release_b_runtime_state_path: Path = Field(
        default_factory=lambda: Path("var/release_b/runtime_state.json"),
        alias="VANGUARD_RELEASE_B_RUNTIME_STATE_PATH",
        description="Release B 予算・停止・rollback 状態 JSON。",
    )
    release_b_event_log_path: Path = Field(
        default_factory=lambda: Path("var/release_b/experimental_events.jsonl"),
        alias="VANGUARD_RELEASE_B_EVENT_LOG_PATH",
        description="Release B experimental イベント JSONL。",
    )
    release_b_dry_run_activation_path: Path = Field(
        default_factory=lambda: Path("var/release_b/dry_run_activation.json"),
        alias="VANGUARD_RELEASE_B_DRY_RUN_ACTIVATION_PATH",
        description="Release B dry-run activation 状態 JSON。",
    )
    release_b_live_micro_activation_path: Path = Field(
        default_factory=lambda: Path("var/release_b/live_micro_activation.json"),
        alias="VANGUARD_RELEASE_B_LIVE_MICRO_ACTIVATION_PATH",
        description="Release B live micro 実験 activation 状態 JSON。",
    )
    live_guardrail_enabled: bool = Field(
        default=False,
        alias="VANGUARD_LIVE_GUARDRAIL_ENABLED",
        description=(
            "1 のとき週次 operation_recommendation / auto-halt を本番予測の賭け金へ適用する。"
            "0 (既定) では監視のみ (ダッシュボード・週次 JSON) で本番購入は止めない。"
        ),
    )
    trial_preset_api_enabled: bool = Field(
        default=False,
        alias="VANGUARD_TRIAL_PRESET_API",
        description="1 のとき trial_presets (steady / l4_participation) を predict API で受け付ける (開発 Shadow)。",
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    def cors_allow_origins_extra(self) -> list[str]:
        """カンマ区切りのオリジン文字列をリストにする."""
        return [x.strip() for x in self.cors_extra_origins.split(",") if x.strip()]


if TYPE_CHECKING:
    settings_db = DatabaseSettings(DB_HOST="", DB_NAME="", DB_USER="", DB_PASSWORD="")
    settings_app_db = AppDatabaseSettings()
    settings_app_auth = AppAuthSettings()
    settings_user_budget_defaults = UserBudgetDefaults()
else:
    settings_db = DatabaseSettings()
    settings_app_db = AppDatabaseSettings()
    settings_app_auth = AppAuthSettings()
    settings_user_budget_defaults = UserBudgetDefaults()
settings_analysis = AnalysisSettings()
settings_api = ApiSettings()
settings_auto_predict = AutoPredictSettings()
