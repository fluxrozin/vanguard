"""screening_ensemble.py の T1-5 グリッドフィルタと `scripts` のシナリオ名の整合."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from vanguard.analysis.model import _ensemble_tree_weights

_ROOT = Path(__file__).resolve().parents[2]


def _load_screening_module():  # pragma: no cover - single import path for tests
    path = _ROOT / "scripts" / "screening_ensemble.py"
    spec = importlib.util.spec_from_file_location("screening_ensemble_under_test", path)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_se = _load_screening_module()


def _t1_5_reference(*, w_lgb: float, share: float, include_xgb: bool) -> bool:
    """`profitability_runner.ModelConfig` と同値の判定."""
    w_lgb_f, w_cat, w_xgb = _ensemble_tree_weights(
        ensemble_lgbm_weight=w_lgb,
        ensemble_catboost_share_of_secondary=share,
        ensemble_include_xgboost=include_xgb,
    )
    tol = 1e-9
    cat_ok = not (w_cat > tol and w_lgb_f + tol < w_cat)
    xgb_ok = not (w_xgb > tol and w_lgb_f + tol < w_xgb)
    return cat_ok and xgb_ok


@pytest.mark.parametrize(
    ("w_lgb", "share", "include_xgb"),
    [
        (0.9, 0.5, True),
        (0.5, 0.5, True),
        (0.98, 0.3, True),
        (0.6, 0.5, False),
    ],
)
def test_t1_5_script_matches_reference(w_lgb: float, share: float, include_xgb: bool) -> None:
    assert _se._t1_5_allows_blend(w_lgb=w_lgb, share=share, include_xgb=include_xgb) == _t1_5_reference(
        w_lgb=w_lgb, share=share, include_xgb=include_xgb
    )


@pytest.mark.parametrize(
    ("w_lgb", "share"),
    [
        (0.35, 0.9),
        (0.4, 0.85),
    ],
)
def test_t1_5_rejects_cat_heavier_than_lgb(w_lgb: float, share: float) -> None:
    assert not _se._t1_5_allows_blend(w_lgb=w_lgb, share=share, include_xgb=True)
    assert not _t1_5_reference(w_lgb=w_lgb, share=share, include_xgb=True)


def test_scenario_name_two_leg() -> None:
    assert _se._scenario_name(w_lgb=0.3, share=None, three_leg=False) == "ensemble_w0.3"


def test_scenario_name_three_leg() -> None:
    assert _se._scenario_name(w_lgb=0.9, share=0.5, three_leg=True) == "ensemble_3leg_w090_s050"
