"""P4-OPT-1: holdout 窓結合の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from vanguard.analysis.p4_holdout_window import (
    DEFAULT_HOLDOUT_WEEKS,
    HOLDOUT_WINDOW_LABEL,
    build_holdout_predictions_csv,
    normalize_mvp_weekly_for_portfolio_sim,
    predictions_path_for_week,
    resolve_holdout_predictions_path,
)


def _write_week_csv(*, path: Path, race_id: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "race_id": [race_id, race_id],
            "horse_number": [1, 2],
            "race_date": ["2026-03-10", "2026-03-10"],
            "pred_proba": [0.1, 0.2],
            "odds": [3.5, 8.0],
            "post_final_position": [1, 3],
            "target_win": [1, 0],
        }
    ).to_csv(path, index=False)


class TestHoldoutWindow:
    def test_default_holdout_weeks_match_layer_b_mid4(self) -> None:
        assert DEFAULT_HOLDOUT_WEEKS == ("2026w10", "2026w11", "2026w12", "2026w13")
        assert HOLDOUT_WINDOW_LABEL == "holdout_mid4"

    def test_build_holdout_predictions_csv_concat_and_dedup(self, tmp_path: Path) -> None:
        mvp_dir = tmp_path / "mvp_weekly"
        for week, race_id in (("2026w10", "202603100601"), ("2026w11", "202603110601")):
            _write_week_csv(
                path=mvp_dir / f"{week}_predictions_meta_week.csv",
                race_id=race_id,
            )
        output = tmp_path / "holdout.csv"
        result = build_holdout_predictions_csv(
            week_labels=["2026w10", "2026w11"],
            output_path=output,
            mvp_weekly_dir=mvp_dir,
        )
        assert result == output
        df = pd.read_csv(output)
        assert len(df) == 4
        assert {str(x) for x in df["race_id"]} == {"202603100601", "202603110601"}

    def test_resolve_holdout_predictions_path_uses_cache(self, tmp_path: Path) -> None:
        mvp_dir = tmp_path / "mvp_weekly"
        week_csv = mvp_dir / "2026w10_predictions_meta_week.csv"
        _write_week_csv(path=week_csv, race_id="202603100601")
        cache_dir = tmp_path / "cache"
        first = resolve_holdout_predictions_path(
            week_labels=["2026w10"],
            cache_dir=cache_dir,
            mvp_weekly_dir=mvp_dir,
        )
        week_csv.unlink()
        second = resolve_holdout_predictions_path(
            week_labels=["2026w10"],
            cache_dir=cache_dir,
            mvp_weekly_dir=mvp_dir,
        )
        assert first == second
        assert first.is_file()

    def test_predictions_path_for_week_missing_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="週次予測 CSV が存在しない"):
            predictions_path_for_week(week_label="2099w99", mvp_weekly_dir=tmp_path)


class TestNormalizeMvpWeekly:
    def test_maps_odds_t30_and_target_win_fallback(self) -> None:
        df = pd.DataFrame(
            {
                "race_id": ["r1", "r1"],
                "horse_number": [1, 2],
                "race_date": ["2026-03-10", "2026-03-10"],
                "pred_proba": [0.2, 0.1],
                "odds_t30": [4.0, 10.0],
                "target_win": [1, 0],
            }
        )
        out = normalize_mvp_weekly_for_portfolio_sim(df)
        assert list(out["odds"]) == pytest.approx([4.0, 10.0])
        assert int(out.loc[0, "post_final_position"]) == 1
        assert int(out.loc[1, "post_final_position"]) == 99
