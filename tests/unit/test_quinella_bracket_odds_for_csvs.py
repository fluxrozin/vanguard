"""load_quinella_bracket_odds_for_prediction_csvs のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from vanguard.analysis import data_loader


def test_load_quinella_bracket_odds_for_prediction_csvs_returns_none_without_race_date(
    tmp_path: Path,
) -> None:
    p = tmp_path / "pred.csv"
    p.write_text("race_id,horse_number\n1,1\n", encoding="utf-8")
    assert data_loader.load_quinella_bracket_odds_for_prediction_csvs((p,)) is None


def test_load_quinella_bracket_odds_for_prediction_dataframe_returns_none_without_dates() -> None:
    df = pd.DataFrame({"race_id": ["a"]})
    assert data_loader.load_quinella_bracket_odds_for_prediction_dataframe(df) is None


def test_load_quinella_bracket_odds_for_prediction_dataframe_passes_date_range(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str | None, str | None]] = []

    def fake_load(
        *,
        start_date: str | None = None,
        end_date: str | None = None,
        statement_timeout_ms: int | None = None,
    ) -> pd.DataFrame:
        calls.append((start_date, end_date))
        return pd.DataFrame()

    monkeypatch.setattr(data_loader, "load_quinella_bracket_odds", fake_load)
    df = pd.DataFrame({"race_date": ["2024-02-01", "2024-01-05"]})
    out = data_loader.load_quinella_bracket_odds_for_prediction_dataframe(df, statement_timeout_ms=50_000)
    assert isinstance(out, pd.DataFrame)
    assert calls == [("2024-01-05", "2024-02-01")]


def test_load_quinella_bracket_odds_for_prediction_csvs_passes_merged_date_range(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls: list[tuple[str | None, str | None]] = []

    def fake_load(
        *,
        start_date: str | None = None,
        end_date: str | None = None,
        statement_timeout_ms: int | None = None,
    ) -> pd.DataFrame:
        calls.append((start_date, end_date))
        return pd.DataFrame()

    monkeypatch.setattr(data_loader, "load_quinella_bracket_odds", fake_load)

    a = tmp_path / "a.csv"
    b = tmp_path / "b.csv"
    a.write_text("race_date\n2024-06-01\n", encoding="utf-8")
    b.write_text("race_date\n2024-01-02\n2024-03-15\n", encoding="utf-8")

    out = data_loader.load_quinella_bracket_odds_for_prediction_csvs((a, b), statement_timeout_ms=99_000)
    assert isinstance(out, pd.DataFrame)
    assert calls == [("2024-01-02", "2024-06-01")]
