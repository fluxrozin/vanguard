"""horse_pagerank モジュールの単体テスト (EXP-AI-PR-01 Phase 1)."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.horse_pagerank import (
    attach_horse_pagerank_features,
    build_loss_edges,
    build_pagerank_snapshot,
    compute_pagerank_scores,
    filter_finishes_before,
)


def _finish_row(
    *,
    race_id: str,
    race_date: str,
    horse_cd: str,
    position: int,
) -> dict[str, object]:
    return {
        "race_id": race_id,
        "race_date": pd.Timestamp(race_date),
        "horse_cd": horse_cd,
        "post_final_position": position,
    }


class TestBuildLossEdges:
    def test_loser_points_to_winner(self) -> None:
        """着順が悪い馬から良い馬へエッジが張られること."""
        finishes = pd.DataFrame(
            [
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=2),
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="B", position=1),
            ]
        )
        edges = build_loss_edges(finishes)
        assert ("A", "B") in edges
        assert ("B", "A") not in edges

    def test_tie_positions_produce_no_edge(self) -> None:
        """同着のペアにはエッジが無いこと."""
        finishes = pd.DataFrame(
            [
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="B", position=1),
            ]
        )
        assert build_loss_edges(finishes) == []


class TestComputePagerankScores:
    def test_chain_ranking(self) -> None:
        """A>B, B>C の鎖で A が最も高い PageRank になること."""
        edges = [("B", "A"), ("C", "B")]
        scores = compute_pagerank_scores(edges, horse_ids=["A", "B", "C"])
        assert scores["A"] > scores["B"] > scores["C"]

    def test_empty_graph_returns_empty(self) -> None:
        """エッジが無いとき空 dict を返すこと."""
        assert compute_pagerank_scores([]) == {}


class TestTemporalCutoff:
    def test_filter_finishes_before_excludes_same_day(self) -> None:
        """as_of 当日のレースは履歴から除外されること."""
        finishes = pd.DataFrame(
            [
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
                _finish_row(race_id="R2", race_date="2024-01-02", horse_cd="B", position=1),
            ]
        )
        hist = filter_finishes_before(finishes, "2024-01-02")
        assert set(hist["race_id"]) == {"R1"}

    def test_future_race_does_not_change_past_snapshot(self) -> None:
        """未来レース追加後も過去日の PageRank が変わらないこと(リーク防止)."""
        base = pd.DataFrame(
            [
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="B", position=2),
            ]
        )
        extended = pd.concat(
            [
                base,
                pd.DataFrame(
                    [
                        _finish_row(race_id="R2", race_date="2024-01-03", horse_cd="C", position=1),
                        _finish_row(race_id="R2", race_date="2024-01-03", horse_cd="A", position=2),
                    ]
                ),
            ],
            ignore_index=True,
        )
        snap_before = build_pagerank_snapshot(base, "2024-01-02")
        snap_after = build_pagerank_snapshot(extended, "2024-01-02")
        assert snap_before["A"] == pytest.approx(snap_after["A"])
        assert snap_before["B"] == pytest.approx(snap_after["B"])


class TestAttachHorsePagerankFeatures:
    def test_attach_uses_only_prior_history(self) -> None:
        """各行の race_date より前の成績だけで特徴が付くこと."""
        history = pd.DataFrame(
            [
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="A", position=1),
                _finish_row(race_id="R1", race_date="2024-01-01", horse_cd="B", position=2),
                _finish_row(race_id="R2", race_date="2024-01-02", horse_cd="A", position=2),
                _finish_row(race_id="R2", race_date="2024-01-02", horse_cd="C", position=1),
            ]
        )
        target = pd.DataFrame(
            [
                {"race_date": pd.Timestamp("2024-01-01"), "horse_cd": "A", "race_id": "R1"},
                {"race_date": pd.Timestamp("2024-01-02"), "horse_cd": "C", "race_id": "R2"},
            ]
        )
        enriched = attach_horse_pagerank_features(target, history)
        assert "horse_pagerank_raw" in enriched.columns
        assert "horse_pagerank_log1p" in enriched.columns
        day1_raw = enriched.loc[0, "horse_pagerank_raw"]
        day2_raw = enriched.loc[1, "horse_pagerank_raw"]
        assert day1_raw == pytest.approx(0.0)
        assert day2_raw > day1_raw
