"""bankroll 月次更新ロジックの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.bankroll_update import (
    append_bankroll_log_entry,
    compute_kelly_bankroll_update,
    load_initial_kelly_bankroll_from_log,
    write_kelly_bankroll_to_toml,
)


class TestComputeKellyBankrollUpdate:
    def test_increase_reflects_50_percent(self) -> None:
        result = compute_kelly_bankroll_update(
            current_kelly_bankroll=857_000,
            initial_kelly_bankroll=857_000,
            month_end_net_worth=957_000,
        )
        assert result.new_kelly_bankroll == 907_000
        assert result.delta_applied == 50_000
        assert result.update_reason == "increase_50pct_reflect"
        assert result.staking_mode_recommendation == "unchanged"

    def test_decrease_reflects_100_percent(self) -> None:
        result = compute_kelly_bankroll_update(
            current_kelly_bankroll=857_000,
            initial_kelly_bankroll=857_000,
            month_end_net_worth=800_000,
        )
        assert result.new_kelly_bankroll == 800_000
        assert result.delta_applied == -57_000
        assert result.update_reason == "decrease_100pct_reflect"

    def test_unchanged_when_equal(self) -> None:
        result = compute_kelly_bankroll_update(
            current_kelly_bankroll=857_000,
            initial_kelly_bankroll=857_000,
            month_end_net_worth=857_000,
        )
        assert result.changed is False
        assert result.new_kelly_bankroll == 857_000

    def test_fallback_when_below_floor(self) -> None:
        result = compute_kelly_bankroll_update(
            current_kelly_bankroll=857_000,
            initial_kelly_bankroll=857_000,
            month_end_net_worth=400_000,
        )
        assert result.new_kelly_bankroll == 400_000
        assert result.staking_mode_recommendation == "fixed_halt"


class TestBankrollLogIo:
    def test_append_and_load_initial(self, tmp_path: Path) -> None:
        log_path = tmp_path / "bankroll_log.jsonl"
        append_bankroll_log_entry(
            log_path=log_path,
            entry={
                "updated_at": "2026-05-01T00:00:00+00:00",
                "month_label": "2026-04",
                "month_end_net_worth": 900_000,
                "previous_kelly_bankroll": 857_000,
                "new_kelly_bankroll": 878_500,
                "initial_kelly_bankroll": 857_000,
                "floor_kelly_bankroll": 428_500,
                "delta_applied": 21_500,
                "update_reason": "increase_50pct_reflect",
                "staking_mode_recommendation": "unchanged",
                "portfolio_toml_path": "configs/portfolio/budget_profile_5000_180000.toml",
            },
        )
        assert load_initial_kelly_bankroll_from_log(log_path) == 857_000
        lines = log_path.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 1
        assert json.loads(lines[0])["month_label"] == "2026-04"


class TestWriteKellyBankrollToToml:
    def test_replaces_single_line(self, tmp_path: Path) -> None:
        toml_path = tmp_path / "profile.toml"
        toml_path.write_text(
            'staking_mode = "fixed"\nkelly_bankroll = 857000\nkelly_fraction = 0.25\n',
            encoding="utf-8",
        )
        write_kelly_bankroll_to_toml(toml_path=toml_path, new_kelly_bankroll=900_000)
        text = toml_path.read_text(encoding="utf-8")
        assert "kelly_bankroll = 900000" in text
        assert "857000" not in text

    def test_raises_when_line_missing(self, tmp_path: Path) -> None:
        toml_path = tmp_path / "empty.toml"
        toml_path.write_text('staking_mode = "fixed"\n', encoding="utf-8")
        with pytest.raises(ValueError, match="kelly_bankroll"):
            write_kelly_bankroll_to_toml(toml_path=toml_path, new_kelly_bankroll=100)
