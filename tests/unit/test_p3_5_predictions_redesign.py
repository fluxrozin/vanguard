"""P3-5 predictions 再設計スクリプトのユニットテスト."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        msg = f"モジュールをロードできない: {file_path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_feature_columns_for_teacher_aux_blend() -> None:
    """teacher_aux_blend では teacher 系列を含む特徴量を利用できること."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_teacher_mode",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame(
        [
            {
                "pred_proba": 0.5,
                "pred_proba_raw": 0.48,
                "odds": 12.3,
                "popularity": 7,
            }
        ]
    )
    cols = module._feature_columns_for_mode(df, model_mode="teacher_aux_blend")
    assert "pred_proba" in cols
    assert "odds" in cols


def test_feature_columns_for_pure_student() -> None:
    """pure_student では teacher 系列を使わず市場特徴量のみを使うこと."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_pure_mode",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame(
        [
            {
                "pred_proba": 0.5,
                "pred_proba_raw": 0.48,
                "pred_proba_model_raw": 0.49,
                "pred_proba_rank_aux": 0.52,
                "odds": 8.0,
                "popularity": 3,
            }
        ]
    )
    cols = module._feature_columns_for_mode(df, model_mode="pure_student")
    assert cols == ["odds", "popularity"]


def test_feature_columns_for_teacher_aux_blend_light() -> None:
    """teacher_aux_blend/light では依存を絞った特徴量を使うこと."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_teacher_light_mode",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame(
        [
            {
                "pred_proba": 0.5,
                "pred_proba_raw": 0.48,
                "pred_proba_model_raw": 0.49,
                "pred_proba_rank_aux": 0.52,
                "odds": 8.0,
                "popularity": 3,
            }
        ]
    )
    cols = module._feature_columns_for_mode(
        df,
        model_mode="teacher_aux_blend",
        aux_feature_profile="light",
    )
    assert cols == ["pred_proba", "odds", "popularity"]


def test_feature_columns_for_teacher_aux_blend_invalid_profile() -> None:
    """未知の aux_feature_profile では例外になること."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_teacher_invalid_profile",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame([{"pred_proba": 0.5, "odds": 8.0, "popularity": 3}])
    with pytest.raises(ValueError, match="未知の aux_feature_profile"):
        module._feature_columns_for_mode(
            df,
            model_mode="teacher_aux_blend",
            aux_feature_profile="invalid",
        )


def test_build_feature_frame_for_pure_student_plus() -> None:
    """pure_student_plus で race 内派生特徴が生成されること."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_pure_plus_mode",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame(
        [
            {"race_id": "R1", "horse_number": 1, "odds": 2.0, "popularity": 1},
            {"race_id": "R1", "horse_number": 2, "odds": 5.0, "popularity": 2},
            {"race_id": "R2", "horse_number": 1, "odds": 3.0, "popularity": 1},
            {"race_id": "R2", "horse_number": 2, "odds": 9.0, "popularity": 3},
        ]
    )
    frame, features = module._build_feature_frame(df, model_mode="pure_student_plus")
    assert "odds_z_in_race" in features
    assert "odds_pct_in_race" in features
    assert frame.shape[0] == 4
    assert frame[features].isna().sum().sum() == 0


def test_evaluate_grid_respects_max_total_bets() -> None:
    """max_total_bets 指定時に採択件数上限を超えないこと."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_cap",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame(
        [
            {"race_id": "R1", "horse_number": 1, "race_date": "2026-01-01", "pred": 0.9, "odds": 10.0, "target_win": 1},
            {"race_id": "R1", "horse_number": 2, "race_date": "2026-01-01", "pred": 0.8, "odds": 9.0, "target_win": 0},
            {"race_id": "R2", "horse_number": 1, "race_date": "2026-01-02", "pred": 0.85, "odds": 8.0, "target_win": 0},
            {"race_id": "R2", "horse_number": 2, "race_date": "2026-01-02", "pred": 0.75, "odds": 7.0, "target_win": 0},
            {"race_id": "R3", "horse_number": 1, "race_date": "2026-01-03", "pred": 0.7, "odds": 6.0, "target_win": 0},
        ]
    )
    best, _rows = module._evaluate_grid(
        df,
        proba_col="pred",
        ev_thresholds=[0.0],
        slippage_rates=[0.0],
        min_odds=1.0,
        max_odds=100.0,
        max_bets_per_race=2,
        max_total_bets=2,
    )
    assert best.n_bets == 2


def test_select_best_scenario_risk_adjusted_penalizes_overbet() -> None:
    """risk_adjusted では過剰件数シナリオが不利になること."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_objective",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    teacher = module.ScenarioMetrics(
        ev_threshold=0.0,
        slippage_rate=0.0,
        n_bets=100,
        roi_proxy_corrected=1.0,
        max_drawdown=-0.02,
        p10_race_roi=0.0,
        total_profit=0.0,
    )
    conservative = module.ScenarioMetrics(
        ev_threshold=0.05,
        slippage_rate=0.0,
        n_bets=120,
        roi_proxy_corrected=0.95,
        max_drawdown=-0.02,
        p10_race_roi=0.0,
        total_profit=0.0,
    )
    aggressive = module.ScenarioMetrics(
        ev_threshold=0.01,
        slippage_rate=0.0,
        n_bets=280,
        roi_proxy_corrected=1.00,
        max_drawdown=-0.03,
        p10_race_roi=0.0,
        total_profit=0.0,
    )
    best, _score = module._select_best_scenario(
        scenarios=[conservative, aggressive],
        teacher_best=teacher,
        objective_mode="risk_adjusted",
        overbet_lambda=0.2,
        overbet_target_ratio=1.2,
        dd_lambda=0.0,
    )
    assert best.ev_threshold == conservative.ev_threshold


def test_build_student_target_and_ev_to_proba() -> None:
    """ev_proxy target 構築と proba 復元が成立すること."""
    module = _load_module(
        "run_p3_5_predictions_redesign_for_test_ev_target",
        Path("scripts/run_p3_5_predictions_redesign.py"),
    )
    df = pd.DataFrame(
        [
            {"odds": 5.0, "target_win": 1},
            {"odds": 10.0, "target_win": 0},
        ]
    )
    y_train, learner_task = module._build_student_target(df, target_mode="ev_proxy", train_ev_clip_max=0.0)
    assert learner_task == "regression"
    assert list(y_train) == [4.0, -1.0]

    proba = module._ev_to_proba(y_train, df["odds"])
    assert list(proba) == [1.0, 0.0]
