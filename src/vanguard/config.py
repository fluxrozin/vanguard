"""アプリケーション設定.

pydantic BaseSettings を用いて環境変数および .env ファイルから設定値をロードする。
"""

from pydantic import Field
from pydantic_settings import BaseSettings


class DatabaseSettings(BaseSettings):
    """PostgreSQL 接続設定.

    Attributes:
        host: DB ホスト名.
        port: DB ポート番号.
        name: DB 名.
        user: DB ユーザー名.
        password: DB パスワード.
    """

    host: str = Field(alias="DB_HOST")
    port: int = Field(default=5432, alias="DB_PORT")
    name: str = Field(alias="DB_NAME")
    user: str = Field(alias="DB_USER")
    password: str = Field(alias="DB_PASSWORD")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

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


class ApiSettings(BaseSettings):
    """API サーバー周辺設定.

    Attributes:
        cors_extra_origins: CORS の allow_origins に追加するオリジン(カンマ区切り).
            本番でフロントと API を別ホストにする場合に指定する。
        monitoring_jobs_enabled: true のときのみ、週次パイプライン等のホスト subprocess を
            API から起動できる (既定 false。悪用防止のため本番では原則無効とする)。
    """

    cors_extra_origins: str = Field(
        default="",
        alias="VANGUARD_CORS_EXTRA_ORIGINS",
    )
    monitoring_jobs_enabled: bool = Field(
        default=False,
        alias="VANGUARD_MONITORING_JOBS_ENABLED",
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    def cors_allow_origins_extra(self) -> list[str]:
        """カンマ区切りのオリジン文字列をリストにする."""
        return [x.strip() for x in self.cors_extra_origins.split(",") if x.strip()]


settings_db = DatabaseSettings()  # type: ignore[call-arg]
settings_analysis = AnalysisSettings()
settings_api = ApiSettings()
