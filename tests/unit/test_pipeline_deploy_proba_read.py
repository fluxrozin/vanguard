"""DL-C1 Phase 2: deploy 列読取とパイプライン候補切替."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.pipeline_deploy_rescore import (
    DEPLOY_PROBA_COLUMN,
    apply_weekly_stage1_proba_to_dataframe,
    pipeline_stage1_scores_for_race_rows,
    weekly_use_deploy_proba_enabled,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services import prediction_service
from vanguard.services.prediction_service import (
    pipeline_win_probabilities_from_dataset,
    read_pipeline_predictions_csv,
)


def _sample_race_rows(*, deploy: list[float | None] | None = None) -> pd.DataFrame:
    data: dict[str, object] = {
        "race_id": ["202501010101", "202501010101"],
        "horse_number": [1, 2],
        "pred_proba": [0.2, 0.8],
        "odds_t30": [3.0, 5.0],
    }
    if deploy is not None:
        data[DEPLOY_PROBA_COLUMN] = deploy
    return pd.DataFrame(data)


def test_pipeline_stage1_scores_prefers_deploy_when_enabled() -> None:
    rows = _sample_race_rows(deploy=[0.9, 0.1])
    scores = pipeline_stage1_scores_for_race_rows(rows, prefer_deploy=True)
    assert scores.tolist() == pytest.approx([0.9, 0.1])


def test_pipeline_stage1_scores_falls_back_to_oof_on_deploy_na() -> None:
    rows = _sample_race_rows(deploy=[0.9, None])
    scores = pipeline_stage1_scores_for_race_rows(rows, prefer_deploy=True)
    assert scores.tolist() == pytest.approx([0.9, 0.8])


def test_read_pipeline_predictions_csv_merges_sibling_deploy_when_enabled(tmp_path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    meta_path = run_dir / "predictions_meta.csv"
    meta_path.write_text(
        "race_id,horse_number,pred_proba,odds_t30\n202501010101,1,0.2,3.0\n202501010101,2,0.8,5.0\n",
        encoding="utf-8",
    )
    deploy_path = run_dir / "predictions_meta_deploy.csv"
    deploy_path.write_text(
        "race_id,horse_number,pred_proba_deploy\n202501010101,1,0.7\n202501010101,2,0.3\n",
        encoding="utf-8",
    )

    loaded = read_pipeline_predictions_csv(meta_path, merge_sibling_deploy=True)
    assert loaded is not None
    assert DEPLOY_PROBA_COLUMN in loaded.columns
    assert loaded[DEPLOY_PROBA_COLUMN].tolist() == pytest.approx([0.7, 0.3])


def test_read_pipeline_predictions_csv_skips_sibling_merge_by_default(tmp_path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    meta_path = run_dir / "predictions_meta.csv"
    meta_path.write_text(
        "race_id,horse_number,pred_proba,odds_t30\n202501010101,1,0.2,3.0\n202501010101,2,0.8,5.0\n",
        encoding="utf-8",
    )
    deploy_path = run_dir / "predictions_meta_deploy.csv"
    deploy_path.write_text(
        "race_id,horse_number,pred_proba_deploy\n202501010101,1,0.7\n202501010101,2,0.3\n",
        encoding="utf-8",
    )

    loaded = read_pipeline_predictions_csv(meta_path)
    assert loaded is not None
    assert DEPLOY_PROBA_COLUMN not in loaded.columns


def test_build_pipeline_candidates_uses_deploy_when_flag_on(
    mocker: MockerFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VANGUARD_PIPELINE_USE_DEPLOY_PROBA", "1")
    detail = mocker.Mock()
    detail.race_id = "202501010101"
    detail.entries = [
        mocker.Mock(horse_number=1, horse_name="A", odds=3.0, popularity=1),
        mocker.Mock(horse_number=2, horse_name="B", odds=5.0, popularity=2),
    ]
    dataset = _sample_race_rows(deploy=[0.9, 0.1])
    mocker.patch.object(prediction_service, "_load_pipeline_predictions", return_value=dataset)
    captured_runners: list[tuple[int, str, float, float, float | None]] = []

    def _capture_runners(**kwargs: object) -> list[object]:
        runners = kwargs.get("runners")
        if isinstance(runners, list):
            for runner in runners:
                if isinstance(runner, tuple) and len(runner) == 5:
                    captured_runners.append(
                        cast("tuple[int, str, float, float, float | None]", runner),
                    )
        return []

    mocker.patch.object(prediction_service, "_build_ticket_candidates", side_effect=_capture_runners)

    prediction_service._build_pipeline_candidates(detail, params=PortfolioParams())

    win_probs = {hn: wp for hn, _name, wp, _odds, _pop in captured_runners}
    assert win_probs[1] == pytest.approx(0.9)
    assert win_probs[2] == pytest.approx(0.1)


def test_build_pipeline_candidates_uses_oof_when_flag_off(
    mocker: MockerFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VANGUARD_PIPELINE_USE_DEPLOY_PROBA", "0")
    detail = mocker.Mock()
    detail.race_id = "202501010101"
    detail.entries = [
        mocker.Mock(horse_number=1, horse_name="A", odds=3.0, popularity=1),
        mocker.Mock(horse_number=2, horse_name="B", odds=5.0, popularity=2),
    ]
    dataset = _sample_race_rows(deploy=[0.9, 0.1])
    mocker.patch.object(prediction_service, "_load_pipeline_predictions", return_value=dataset)
    captured_runners: list[tuple[int, str, float, float, float | None]] = []

    def _capture_runners(**kwargs: object) -> list[object]:
        runners = kwargs.get("runners")
        if isinstance(runners, list):
            for runner in runners:
                if isinstance(runner, tuple) and len(runner) == 5:
                    captured_runners.append(
                        cast("tuple[int, str, float, float, float | None]", runner),
                    )
        return []

    mocker.patch.object(prediction_service, "_build_ticket_candidates", side_effect=_capture_runners)

    prediction_service._build_pipeline_candidates(detail, params=PortfolioParams())

    win_probs = {hn: wp for hn, _name, wp, _odds, _pop in captured_runners}
    assert win_probs[1] == pytest.approx(0.2)
    assert win_probs[2] == pytest.approx(0.8)


def test_pipeline_win_probabilities_from_dataset_prefers_deploy() -> None:
    dataset = _sample_race_rows(deploy=[0.75, 0.25])
    probs = pipeline_win_probabilities_from_dataset(
        dataset,
        "202501010101",
        prefer_deploy=True,
    )
    assert probs[1] == pytest.approx(0.75)
    assert probs[2] == pytest.approx(0.25)


def test_pipeline_use_deploy_proba_default_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VANGUARD_PIPELINE_USE_DEPLOY_PROBA", raising=False)
    assert prediction_service._pipeline_use_deploy_proba_enabled() is True


def test_weekly_use_deploy_proba_default_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VANGUARD_WEEKLY_USE_DEPLOY_PROBA", raising=False)
    assert weekly_use_deploy_proba_enabled() is True


def test_apply_weekly_stage1_proba_replaces_pred_proba(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_WEEKLY_USE_DEPLOY_PROBA", "1")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    meta_path = run_dir / "predictions_meta.csv"
    meta_path.write_text(
        "race_id,horse_number,pred_proba\n202501010101,1,0.2\n202501010101,2,0.8\n",
        encoding="utf-8",
    )
    deploy_path = run_dir / "predictions_meta_deploy.csv"
    deploy_path.write_text(
        "race_id,horse_number,pred_proba_deploy\n202501010101,1,0.9\n202501010101,2,0.1\n",
        encoding="utf-8",
    )

    df = pd.read_csv(meta_path)
    out = apply_weekly_stage1_proba_to_dataframe(df, meta_csv_path=meta_path)

    assert out["pred_proba"].tolist() == pytest.approx([0.9, 0.1])


def test_apply_weekly_stage1_proba_keeps_oof_when_flag_off(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("VANGUARD_WEEKLY_USE_DEPLOY_PROBA", "0")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    meta_path = run_dir / "predictions_meta.csv"
    meta_path.write_text(
        "race_id,horse_number,pred_proba\n202501010101,1,0.2\n202501010101,2,0.8\n",
        encoding="utf-8",
    )
    deploy_path = run_dir / "predictions_meta_deploy.csv"
    deploy_path.write_text(
        "race_id,horse_number,pred_proba_deploy\n202501010101,1,0.9\n202501010101,2,0.1\n",
        encoding="utf-8",
    )

    df = pd.read_csv(meta_path)
    out = apply_weekly_stage1_proba_to_dataframe(df, meta_csv_path=meta_path)

    assert out["pred_proba"].tolist() == pytest.approx([0.2, 0.8])


def test_pipeline_win_probabilities_by_horse_uses_weekly_deploy(
    mocker: MockerFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VANGUARD_WEEKLY_USE_DEPLOY_PROBA", "1")
    detail = mocker.Mock()
    detail.race_id = "202501010101"
    dataset = _sample_race_rows(deploy=[0.75, 0.25])
    mocker.patch.object(prediction_service, "_load_pipeline_predictions", return_value=dataset)

    probs = prediction_service._pipeline_win_probabilities_by_horse(detail)

    assert probs is not None
    assert probs[1] == pytest.approx(0.75)
    assert probs[2] == pytest.approx(0.25)
