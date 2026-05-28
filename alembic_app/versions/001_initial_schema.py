"""vanguard_app 初期スキーマ

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-05-28

"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE users (
          user_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
          email           TEXT NOT NULL UNIQUE,
          display_name    TEXT NOT NULL DEFAULT '',
          role            TEXT NOT NULL DEFAULT 'member'
                            CHECK (role IN ('admin', 'member')),
          status          TEXT NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending', 'active', 'disabled')),
          kelly_bankroll_jpy      INTEGER NOT NULL DEFAULT 100000
                            CHECK (kelly_bankroll_jpy >= 1),
          max_bet_per_race_jpy    INTEGER NOT NULL DEFAULT 5000
                            CHECK (max_bet_per_race_jpy >= 100),
          max_bet_per_day_jpy     INTEGER NOT NULL DEFAULT 180000
                            CHECK (max_bet_per_day_jpy >= 100),
          created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
          updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
          last_login_at   TIMESTAMPTZ
        )
        """
    )
    op.execute("CREATE INDEX users_status_idx ON users (status) WHERE status = 'active'")
    op.execute("CREATE INDEX users_pending_idx ON users (status, created_at) WHERE status = 'pending'")

    op.execute(
        """
        CREATE TABLE user_daily_spend (
          user_id     UUID NOT NULL REFERENCES users(user_id),
          race_date   DATE NOT NULL,
          spent_jpy   INTEGER NOT NULL DEFAULT 0 CHECK (spent_jpy >= 0),
          PRIMARY KEY (user_id, race_date)
        )
        """
    )

    op.execute(
        """
        CREATE TABLE race_inference_cache (
          race_id           TEXT NOT NULL,
          race_date         DATE NOT NULL,
          data_version      TEXT NOT NULL,
          inference_json    JSONB NOT NULL,
          created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
          PRIMARY KEY (race_id, race_date)
        )
        """
    )

    op.execute(
        """
        CREATE TABLE auto_predict_runs (
          race_id       TEXT NOT NULL,
          race_date     DATE NOT NULL,
          user_id       UUID NOT NULL REFERENCES users(user_id),
          status        TEXT NOT NULL CHECK (status IN (
            'pending', 'running', 'success', 'skipped', 'failed'
          )),
          skip_reason   TEXT,
          job_id        TEXT,
          triggered_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
          finished_at   TIMESTAMPTZ,
          error_message TEXT,
          PRIMARY KEY (race_id, race_date, user_id)
        )
        """
    )

    op.execute(
        """
        CREATE TABLE user_race_manual_lock (
          user_id     UUID NOT NULL REFERENCES users(user_id),
          race_id     TEXT NOT NULL,
          race_date   DATE NOT NULL,
          locked_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
          PRIMARY KEY (user_id, race_id, race_date)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS user_race_manual_lock")
    op.execute("DROP TABLE IF EXISTS auto_predict_runs")
    op.execute("DROP TABLE IF EXISTS race_inference_cache")
    op.execute("DROP TABLE IF EXISTS user_daily_spend")
    op.execute("DROP TABLE IF EXISTS users")
