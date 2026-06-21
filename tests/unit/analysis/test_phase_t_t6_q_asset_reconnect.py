"""Phase T T6 Q 資産再接続の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.phase_t_t6_q_asset_reconnect import (
    PROMOTED_CANDIDATE_ID,
    PROMOTED_OOF_PRO_QUINT_SCORE_COLUMNS,
    RELEASE_C_WINDOW_KEY,
    T_G6_SUBWINDOW_ROI_MIN,
    _normalize_promoted_oof_frame,
    evaluate_t_g6,
)


def _synthetic_oof(*, n_races: int = 5) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 4):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2026-08-01",
                    "odds": 2.0 + horse,
                    "popularity": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "win_payout": 350.0 if horse == 1 else 0.0,
                    "place_payout": 120.0 if horse == 1 else 0.0,
                    "calibrated_score": 0.5 if horse == 1 else 0.1,
                    "pred_proba": 0.9 if horse == 1 else 0.1,
                }
            )
    return pd.DataFrame(rows)


def test_normalize_promoted_oof_prefers_pred_proba_column() -> None:
    """pred_proba 列がある場合は calibrated_score で上書きしないこと."""
    frame = _normalize_promoted_oof_frame(_synthetic_oof())
    raw = _synthetic_oof()
    assert (frame["pred_proba"] == raw["pred_proba"]).all()


def test_normalize_promoted_oof_falls_back_to_calibrated_score() -> None:
    """pred_proba 列が無い場合は calibrated_score を使うこと."""
    frame = _synthetic_oof().drop(columns=["pred_proba"])
    normalized = _normalize_promoted_oof_frame(frame)
    assert (normalized["pred_proba"] == frame["calibrated_score"]).all()


def test_promoted_oof_score_column_priority() -> None:
    """pro_quint スコア列の優先順位が pred_proba → calibrated_score であること."""
    assert PROMOTED_OOF_PRO_QUINT_SCORE_COLUMNS == ("pred_proba", "calibrated_score")


def test_evaluate_t_g6_pending_when_holdout_not_ready() -> None:
    """holdout 未準備時は T-G6 が PENDING になること."""
    result = evaluate_t_g6(
        holdout_artifact={},
        monthly_roi=[],
        holdout_capital=[],
        selection_bias={},
        holdout_oof_ready=False,
    )
    assert result["verdict"] == "PENDING"
    assert result["proceed"] is False


def test_evaluate_t_g6_pass_structure() -> None:
    """T-G6 PASS 判定ブロックが返ること."""
    holdout_artifact = {
        "longterm": {
            "presets": [
                {"key": "standard", "roi": 1.05, "label": "標準"},
            ]
        }
    }
    monthly_roi = [{"preset_key": "standard", "month": "2026-08", "roi": 0.95}]
    holdout_capital = [
        {
            "key": "standard",
            "available": True,
            "constrained": {"bankrupt": False},
            "bankrupt": False,
        }
    ]
    selection_bias = {"deflated_sharpe_ratio": 0.85, "pbo_cscv": 0.3}
    result = evaluate_t_g6(
        holdout_artifact=cast(dict[str, object], holdout_artifact),
        monthly_roi=cast(list[dict[str, object]], monthly_roi),
        holdout_capital=cast(list[dict[str, object]], holdout_capital),
        selection_bias=cast(dict[str, object], selection_bias),
        holdout_oof_ready=True,
    )
    assert result["verdict"] in {"PASS", "NG"}
    assert "checks" in result


def test_release_c_window_key_constant() -> None:
    """Release C 窓キーが T0 設計と一致すること."""
    assert RELEASE_C_WINDOW_KEY == "sealed_2026Q3"
    assert PROMOTED_CANDIDATE_ID.endswith("top2_calibrated_v2c")


def test_t_g6_monthly_threshold_constant() -> None:
    """月別 ROI 閾値が 90% であること."""
    assert T_G6_SUBWINDOW_ROI_MIN == 0.90
