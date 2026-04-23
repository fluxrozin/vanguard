"""Unit tests for stratification helpers in analyze_intraday_race_card_performance."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "analyze_intraday_race_card_performance.py"


@pytest.fixture(scope="module")
def intraday_mod():
    spec = importlib.util.spec_from_file_location("intraday_race_card", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_surface_bucket_series(intraday_mod):
    s = pd.Series(["10", "51", "35", None])
    out = intraday_mod._surface_bucket_series(s)
    assert list(out) == ["芝", "ダート", "障害", "不明"]


def test_calendar_quarter_label_series(intraday_mod):
    s = pd.Series(["2024-01-15", "2024-07-01", "bad"])
    out = intraday_mod._calendar_quarter_label_series(s)
    assert out.iloc[0] == "Q1"
    assert out.iloc[1] == "Q3"
    assert out.iloc[2] == "不明"


def test_benjamini_hochberg_q_three_pvalues(intraday_mod):
    # Order (0.04, 0.01, 0.03): BH adjusted for sorted 0.01, 0.03, 0.04 -> 0.03, 0.04, 0.04 mapped back
    p = [0.04, 0.01, 0.03]
    q = intraday_mod._benjamini_hochberg_q(p)
    assert q == [0.04, 0.03, 0.04]


def test_benjamini_hochberg_q_preserves_none(intraday_mod):
    q = intraday_mod._benjamini_hochberg_q([0.05, None, 0.10])
    assert q[1] is None
    assert q[0] is not None
    assert q[2] is not None


def test_load_m2_ticket_csv_bet_type_filter(intraday_mod, tmp_path):
    p = tmp_path / "t.csv"
    p.write_text(
        "race_id,bet_amount,profit,is_hit,bet_type\n202301010101,100,0,0,win\n202301010102,100,0,0,exacta\n",
        encoding="utf-8",
    )
    full = intraday_mod._load_m2_ticket_csv(p, bet_type_filter=None)
    assert len(full) == 2
    win_only = intraday_mod._load_m2_ticket_csv(p, bet_type_filter=frozenset({"win"}))
    assert len(win_only) == 1
    assert win_only.iloc[0]["bet_type"] == "win"


def test_m2_aggregate_by_grade_only(intraday_mod):
    bets = pd.DataFrame(
        {
            "grade_label": ["未勝利", "未勝利", "新馬"],
            "bet_amount": [100, 100, 100],
            "profit": [50.0, -100.0, 0.0],
            "is_hit": [1, 0, 0],
        }
    )
    out = intraday_mod._m2_aggregate_by_grade_only(bets)
    out = out.set_index("grade_label")
    assert int(out.loc["未勝利", "n_bets"]) == 2
    assert out.loc["未勝利", "roi_on_stake"] == pytest.approx(-0.25)
    assert out.loc["未勝利", "hit_rate"] == pytest.approx(0.5)


def test_m2_aggregate_by_grade_and_stratum_min_n(intraday_mod):
    rows = []
    for _ in range(14):
        rows.append({"grade_label": "未勝利", "stratum_surface": "芝", "bet_amount": 100, "profit": -10, "is_hit": 0})
    rows.append({"grade_label": "未勝利", "stratum_surface": "芝", "bet_amount": 100, "profit": 0, "is_hit": 0})  # 15th
    bets = pd.DataFrame(rows)
    out = intraday_mod._m2_aggregate_by_grade_and_stratum(bets, "stratum_surface", min_n_bets=15)
    assert len(out) == 1
    assert out.iloc[0]["n_bets"] == 15
