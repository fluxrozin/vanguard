"""Phase R4 L1 校正第3ラウンドの単体テスト."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_r4_l1_rebuild import (
    _apply_favorite1_band_scale_holdout,
    build_feature_audit_section,
    build_lineage_section,
    build_r1_remediation_section,
    evaluate_g_r4,
)


def _mini_pool() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2", "r2"],
            "pred_proba_raw": [0.4, 0.6, 0.3, 0.7],
            "target_win": [1, 0, 0, 1],
            "popularity": [1, 2, 1, 3],
            "window": ["2023_2024", "2023_2024", "2024_2025", "2024_2025"],
        }
    )


def test_favorite1_band_scale_returns_clipped_proba() -> None:
    pool = _mini_pool()
    raw = pool["pred_proba_raw"].to_numpy(dtype=float)
    out = _apply_favorite1_band_scale_holdout(pool, pool, raw)
    assert len(out) == len(pool)
    assert np.all(out >= 0.0)
    assert np.all(out <= 1.0)


def test_build_lineage_includes_q2_c8_and_r4_round() -> None:
    lineage = build_lineage_section()
    q = as_dict(lineage.get("phase_q"))
    assert q.get("q2_adopted_method") == "c8_race_wise_popularity_band"
    r = as_dict(lineage.get("phase_r"))
    assert r.get("r4_round") == 3


def test_build_feature_audit_lists_t6_native_features() -> None:
    audit = build_feature_audit_section()
    assert as_dict(audit).get("t6_native_feature_count", 0) != 0
    assert isinstance(audit["t6_native_features"], list)


def test_r1_remediation_excludes_sealed_holdouts() -> None:
    rem = build_r1_remediation_section(r1_json=__import__("pathlib").Path("/nonexistent/r1.json"))
    assert rem["eval_2026H1_in_fit_pool"] is False
    assert rem["sealed_2026Q2_in_fit_pool"] is False


def test_evaluate_g_r4_pass_when_ece_and_low_bins_improve() -> None:
    c8_bins: dict[str, object] = {"ece": 0.02, "low_bins_mean_abs_gap_pct": 2.0}
    cand_bins: dict[str, object] = {"ece": 0.01, "low_bins_mean_abs_gap_pct": 1.0}
    result = evaluate_g_r4(
        c8_bins=c8_bins,
        candidate_bins=cand_bins,
        c8_eri_125_pct=80.0,
        candidate_eri_125_pct=79.5,
        c8_ev_monotonic=False,
        candidate_ev_monotonic=False,
    )
    assert result["verdict"] == "PASS"
    assert result["adopt_for_r5"] is True


def test_evaluate_g_r4_ng_when_eri_degrades() -> None:
    c8_bins: dict[str, object] = {"ece": 0.02, "low_bins_mean_abs_gap_pct": 2.0}
    cand_bins: dict[str, object] = {"ece": 0.01, "low_bins_mean_abs_gap_pct": 1.0}
    result = evaluate_g_r4(
        c8_bins=c8_bins,
        candidate_bins=cand_bins,
        c8_eri_125_pct=80.0,
        candidate_eri_125_pct=70.0,
        c8_ev_monotonic=False,
        candidate_ev_monotonic=False,
    )
    assert result["verdict"] == "NG"
