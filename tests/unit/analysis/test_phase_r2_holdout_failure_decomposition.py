"""Phase R2 holdout 失敗分解の単体テスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.phase_r2_holdout_failure_decomposition import (
    PhaseR2Artifact,
    _bet_type_breakdown,
    _eri_band_breakdown,
    _monthly_roi_all_presets,
    _skip_metrics_q1_aligned,
    build_failure_hypothesis,
    evaluate_g_r2,
)


def _minimal_bt_artifact() -> dict[str, object]:
    return {
        "longterm": {
            "preset_labels": {"standard": "標準"},
            "presets": [
                {
                    "key": "standard",
                    "label": "標準",
                    "roi": 0.68,
                    "monthly": [
                        {"month": "2026-01", "roi": 0.48, "n_bets": 10, "total_profit": -100},
                        {"month": "2026-02", "roi": 1.33, "n_bets": 10, "total_profit": 200},
                        {"month": "2026-03", "roi": 0.28, "n_bets": 10, "total_profit": -300},
                    ],
                    "by_bet_type": [
                        {
                            "bet_type": "exacta",
                            "bet_type_ja": "馬単",
                            "n_bets": 5,
                            "roi": 0.19,
                            "recovery_rate_pct": 19.0,
                            "total_profit": -150000,
                            "profit_contribution_pct": 58.0,
                            "hit_rate": 0.02,
                        }
                    ],
                }
            ],
        },
        "preset_guide_analysis": {
            "standard": {
                "ev_band_purchased": [{"band": "1.25以上", "n_bets": 1, "recovery_rate_pct": 31.0, "total_profit": -1}],
                "ev_band_skipped_executable": [],
            }
        },
        "skip_metrics": {
            "standard": {
                "oof_race_count": 858,
                "n_bet_races": 521,
                "skipped_races": 337,
                "skip_rate": 0.39,
                "n_below_ev_threshold": 100,
                "n_executable_not_selected": 200,
                "virtual_skipped_executable": {
                    "available": True,
                    "roi": 0.83,
                    "recovery_rate_pct": 83.0,
                    "n_bets": 200,
                },
                "virtual_skipped_below_ev": {
                    "available": True,
                    "roi": 0.86,
                    "recovery_rate_pct": 86.0,
                    "n_bets": 100,
                },
                "by_skip_reason": [
                    {
                        "skip_reason": "選抜未採用",
                        "n_bets": 200,
                        "recovery_rate_pct": 83.0,
                        "roi": 0.83,
                        "total_profit": -1000,
                    },
                    {
                        "skip_reason": "期待値不足",
                        "n_bets": 100,
                        "recovery_rate_pct": 86.0,
                        "roi": 0.86,
                        "total_profit": -500,
                    },
                ],
            }
        },
        "model_metrics": {"horse_level": {"pr_auc_win": 0.25}},
    }


def test_monthly_roi_all_presets_extracts_rows() -> None:
    """月別 ROI 行がプリセット横断で抽出されること."""
    rows = _monthly_roi_all_presets(_minimal_bt_artifact())
    assert len(rows) == 3
    assert rows[0]["preset_key"] == "standard"
    assert rows[2]["month"] == "2026-03"


def test_skip_metrics_q1_codes() -> None:
    """見送り理由が S04/S08 コードにマップされること."""
    block = _skip_metrics_q1_aligned(_minimal_bt_artifact(), "standard")
    reasons = block["by_skip_reason"]
    assert isinstance(reasons, list)
    codes = {str(cast(dict[str, object], r).get("q1_code")) for r in reasons if isinstance(r, dict)}
    assert "executable_not_selected" in codes
    assert "below_ev_threshold" in codes


def test_evaluate_g_r2_pass_with_full_decomposition() -> None:
    """分解表と診断専用フラグが揃えば G-R2 PASS となること."""
    artifact: dict[str, object] = {
        "diagnostic_only": {
            "not_used_for_fit": True,
            "not_used_for_adoption_go": True,
        },
        "decomposition": {
            "monthly": [{"month": "2026-01"}, {"month": "2026-02"}, {"month": "2026-03"}],
            "by_bet_type_standard": [{"bet_type": "win"}],
            "eri_band_standard": {"ev_band_purchased": [{"band": "1.00-1.10"}]},
            "popularity_band_standard": [{"band": "1-3"}],
        },
        "skip_alignment_q1": {"S04_virtual_skipped_executable": {"available": True}},
    }
    g = evaluate_g_r2(cast(PhaseR2Artifact, artifact))
    assert g["verdict"] == "PASS"


def test_evaluate_g_r2_ng_without_diagnostic_flag() -> None:
    """診断専用明記が無い場合は G-R2 NG となること."""
    artifact: dict[str, object] = {
        "diagnostic_only": {"not_used_for_fit": False, "not_used_for_adoption_go": True},
        "decomposition": {
            "monthly": [{}, {}, {}],
            "by_bet_type_standard": [{}],
            "eri_band_standard": {"ev_band_purchased": [{}]},
            "popularity_band_standard": [{}],
        },
        "skip_alignment_q1": {"S04_virtual_skipped_executable": {}},
    }
    g = evaluate_g_r2(cast(PhaseR2Artifact, artifact))
    assert g["verdict"] == "NG"


def test_failure_hypothesis_flags_model_and_execution() -> None:
    """ERI 低回収と馬単赤字が仮説に反映されること."""
    bt = _minimal_bt_artifact()
    lt = cast(dict[str, object], bt["longterm"])
    presets = cast(list[object], lt["presets"])
    standard = cast(dict[str, object], presets[0])
    hyp = build_failure_hypothesis(
        standard_preset=standard,
        eri_bands=_eri_band_breakdown(bt, "standard"),
        skip_q1=_skip_metrics_q1_aligned(bt, "standard"),
        model_metrics=cast(dict[str, object], bt["model_metrics"]),
        popularity_bands=[{"band": "1-3", "recovery_rate_pct": 50.0}],
    )
    contributions = cast(list[object], hyp["contributions"])
    layers = {str(cast(dict[str, object], c).get("layer")) for c in contributions if isinstance(c, dict)}
    assert "model_calibration" in layers
    assert "execution_bet_mix" in layers


def test_bet_type_breakdown_reads_preset() -> None:
    """券種別分解が preset から読めること."""
    bt = _minimal_bt_artifact()
    lt = cast(dict[str, object], bt["longterm"])
    preset = cast(dict[str, object], cast(list[object], lt["presets"])[0])
    rows = _bet_type_breakdown(preset)
    assert rows[0]["bet_type"] == "exacta"
