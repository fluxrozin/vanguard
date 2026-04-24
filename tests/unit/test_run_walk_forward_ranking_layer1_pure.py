"""run_walk_forward_ranking の layer1_pure ガード."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import lightgbm as lgb
import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.model import run_walk_forward_ranking


def _minimal_ranking_frame(*, n_days: int, rows_per_day: int) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    rows: list[dict[str, object]] = []
    base = pd.Timestamp("2024-01-01")
    for d in range(n_days):
        day = base + pd.Timedelta(days=d)
        for h in range(rows_per_day):
            rows.append(
                {
                    "race_date": day,
                    "race_id": f"R{d:04d}",
                    "horse_number": h + 1,
                    "target_win": int(rng.random() > 0.7),
                    "f1": float(rng.standard_normal()),
                    "f2": float(rng.standard_normal()),
                    "odds": 3.0 + float(rng.random() * 5),
                    "popularity": h + 1,
                    "post_final_position": h + 1,
                    "win_payout": 0.0,
                    "place_payout": 0.0,
                }
            )
    return pd.DataFrame(rows)


def _small_lgbm_ranker(*, random_state: int = 42) -> lgb.LGBMRanker:
    return lgb.LGBMRanker(
        objective="lambdarank",
        metric="ndcg",
        verbosity=-1,
        n_estimators=24,
        learning_rate=0.1,
        max_depth=4,
        num_leaves=15,
        min_child_samples=5,
        subsample=0.9,
        colsample_bytree=0.9,
        reg_alpha=0.05,
        reg_lambda=0.5,
        random_state=random_state,
        n_jobs=1,
        label_gain=[0, 1],
    )


class TestRunWalkForwardRankingLayer1Pure:
    def test_get_feature_columns_receives_layer1_pure(self, tmp_path: Path) -> None:
        df = _minimal_ranking_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["log_odds"], "prefixes": ["implied_"]}), encoding="utf-8")
        calls: list[dict[str, object]] = []

        def _capture(**kwargs: object) -> list[str]:
            calls.append(dict(kwargs))
            return ["f1", "f2"]

        with (
            patch("vanguard.analysis.model.get_feature_columns", side_effect=_capture),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            patch(
                "vanguard.analysis.model._build_lgbm_ranker",
                side_effect=_small_lgbm_ranker,
            ),
        ):
            run_walk_forward_ranking(
                df,
                fold_size_days=5,
                layer1_pure=True,
                layer1_banned_features_json=ban,
            )
        assert len(calls) >= 1
        assert calls[0].get("layer1_pure") is True
        assert calls[0].get("include_odds") is False

    def test_layer1_pure_requires_ban_json_path(self) -> None:
        df = _minimal_ranking_frame(n_days=40, rows_per_day=4)
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="layer1_banned_features_json"),
        ):
            run_walk_forward_ranking(df, fold_size_days=5, layer1_pure=True, layer1_banned_features_json=None)

    def test_layer1_pure_raises_on_banned_column(self, tmp_path: Path) -> None:
        df = _minimal_ranking_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["f1"], "prefixes": []}), encoding="utf-8")
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            pytest.raises(ValueError, match="layer1_pure"),
        ):
            run_walk_forward_ranking(
                df,
                fold_size_days=5,
                layer1_pure=True,
                layer1_banned_features_json=ban,
            )

    def test_layer1_pure_completes_when_clean(self, tmp_path: Path) -> None:
        df = _minimal_ranking_frame(n_days=40, rows_per_day=4)
        ban = tmp_path / "b.json"
        ban.write_text(json.dumps({"exact": ["log_odds"], "prefixes": ["implied_"]}), encoding="utf-8")
        with (
            patch("vanguard.analysis.model.get_feature_columns", return_value=["f1", "f2"]),
            patch("vanguard.analysis.model.get_target_encoding_columns", return_value=[]),
            patch(
                "vanguard.analysis.model._build_lgbm_ranker",
                side_effect=_small_lgbm_ranker,
            ),
        ):
            wf = run_walk_forward_ranking(
                df,
                fold_size_days=5,
                layer1_pure=True,
                layer1_banned_features_json=ban,
            )
        assert not wf.predictions.empty
