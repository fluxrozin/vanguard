"""pipeline_deploy_rescore の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.pipeline_deploy_rescore import (
    DEPLOY_PROBA_COLUMN,
    RescoreFailureRow,
    rescore_predictions_meta_dataframe,
)
from vanguard.services.inference_engine import RealtimeMlEngineResult


class TestRescorePredictionsMetaDataframe:
    """rescore_predictions_meta_dataframe のテスト."""

    @staticmethod
    def _sample_input() -> pd.DataFrame:
        return pd.DataFrame(
            {
                "race_id": ["202501010101", "202501010101"],
                "horse_number": [1, 2],
                "pred_proba": [0.4, 0.6],
                "odds_t30": [3.5, 8.0],
            }
        )

    def test_adds_deploy_column_from_predict_fn(self) -> None:
        """推論成功時に pred_proba_deploy 列が付与されること."""

        def predict_fn(race_id: str) -> RealtimeMlEngineResult:
            assert race_id == "202501010101"
            return RealtimeMlEngineResult(
                predictions=[(1, 0.25), (2, 0.75)],
                failure_code=None,
                failure_message=None,
            )

        out, summary = rescore_predictions_meta_dataframe(self._sample_input(), predict_fn=predict_fn)

        assert summary.n_races_scored == 1
        assert summary.n_races_failed == 0
        assert summary.n_rows_with_deploy == 2
        assert list(out[DEPLOY_PROBA_COLUMN]) == pytest.approx([0.25, 0.75])
        assert list(out["pred_proba"]) == pytest.approx([0.4, 0.6])

    def test_records_failure_when_predict_returns_none(self) -> None:
        """推論失敗時に failures に race_id が記録され deploy は欠損のままであること."""

        def predict_fn(_race_id: str) -> RealtimeMlEngineResult:
            return RealtimeMlEngineResult(
                predictions=None,
                failure_code="engine_unavailable",
                failure_message="モデル未配置",
            )

        out, summary = rescore_predictions_meta_dataframe(self._sample_input(), predict_fn=predict_fn)

        assert summary.n_races_scored == 0
        assert summary.n_races_failed == 1
        assert summary.failures == (
            RescoreFailureRow(
                race_id="202501010101",
                failure_code="engine_unavailable",
                failure_message="モデル未配置",
            ),
        )
        assert out[DEPLOY_PROBA_COLUMN].isna().all()

    def test_resume_skips_fully_scored_race(self) -> None:
        """resume 時、deploy 列が全馬埋まっているレースは再推論しないこと."""
        calls: list[str] = []

        def predict_fn(race_id: str) -> RealtimeMlEngineResult:
            calls.append(race_id)
            return RealtimeMlEngineResult(predictions=[(1, 0.1), (2, 0.9)])

        existing_deploy = pd.Series([0.11, 0.89], name=DEPLOY_PROBA_COLUMN)
        _, summary = rescore_predictions_meta_dataframe(
            self._sample_input(),
            predict_fn=predict_fn,
            resume=True,
            existing_deploy=existing_deploy,
        )

        assert calls == []
        assert summary.n_races_skipped_resume == 1
        assert summary.n_races_scored == 0

    def test_raises_when_required_columns_missing(self) -> None:
        """必須列欠損時に ValueError となること."""
        broken = pd.DataFrame({"race_id": ["202501010101"]})
        with pytest.raises(ValueError, match="必須列が不足"):
            rescore_predictions_meta_dataframe(
                broken,
                predict_fn=lambda race_id: RealtimeMlEngineResult(predictions=[]),
            )
