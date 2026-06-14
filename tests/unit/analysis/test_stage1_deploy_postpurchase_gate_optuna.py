"""stage1_deploy_postpurchase_gate_optuna の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    ODDS_BAND_3_5,
    ODDS_BAND_5_10,
    ODDS_BAND_10_20,
    PRESET_PR_REFERENCE_BANDS,
    PresetGateConfig,
    PresetGatedMetrics,
    PresetKey,
    apply_preset_postpurchase_gate,
    assign_adoption_tier,
    baseline_from_gated_metrics,
    cache_filenames_for_profile,
    compute_no_gate_baseline_from_cache,
    compute_trial_objective_score,
    default_cache_root_for_profile,
    evaluate_preset_gated_metrics,
    evaluate_trial_gate_bundle,
    g_band_met,
    g_pr_product_order,
    gate_config_from_trial_params,
    identity_gate_trial_params,
    purchase_rate_band_penalty,
    resolve_cache_paths,
)


def _sample_purchased(preset: str) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "race_id": f"{preset}-1",
                "race_date": "2025-08-15",
                "bet_amount": 2000,
                "payout": 0,
                "profit": -2000,
                "is_hit": 0,
                "odds_band": "10〜20",
            },
            {
                "race_id": f"{preset}-2",
                "race_date": "2025-10-01",
                "bet_amount": 1000,
                "payout": 5000,
                "profit": 4000,
                "is_hit": 1,
                "odds_band": "5.0〜10",
            },
            {
                "race_id": f"{preset}-3",
                "race_date": "2026-03-01",
                "bet_amount": 1500,
                "payout": 3000,
                "profit": 1500,
                "is_hit": 1,
                "odds_band": "10〜20",
            },
        ]
    )


def test_apply_preset_gate_year_2025_only_preserves_2026() -> None:
    """2025 限定ゲートは 2026 行を触らないこと."""
    config = PresetGateConfig(
        exclude_odds_10_20=True,
        apply_mode="year_2025_only",
    )
    gated = apply_preset_postpurchase_gate(_sample_purchased("std"), config)
    assert len(gated) == 2
    assert set(gated["race_id"]) == {"std-2", "std-3"}


def test_evaluate_preset_gated_metrics_purchase_rate() -> None:
    """購入率がユニーク race_id / 母数で算出されること."""
    config = PresetGateConfig()
    metrics = evaluate_preset_gated_metrics(
        _sample_purchased("std"),
        config,
        preset_key="standard",
        n_total_races=100,
    )
    assert metrics.n_bets == 3
    assert metrics.purchase_rate == 0.03
    assert metrics.recovery_pct("overall") is not None


def test_gate_config_from_trial_params_roundtrip() -> None:
    """trial params からゲート設定を復元できること."""
    params = {
        "standard_exclude_odds_5_10": True,
        "standard_exclude_odds_10_20": True,
        "standard_exclude_odds_20_plus": False,
        "standard_halt_month_08": True,
        "standard_halt_month_09": False,
        "standard_stake_scale_month_08": 0.5,
        "standard_stake_scale_month_09": 1.0,
        "standard_apply_mode": "global",
    }
    cfg = gate_config_from_trial_params(params, "standard")
    assert cfg.exclude_odds_5_10
    assert cfg.exclude_odds_10_20
    assert cfg.halt_month_08
    assert cfg.stake_scale_month_08 == 0.5
    assert cfg.apply_mode == "global"
    assert ODDS_BAND_5_10 in cfg.excluded_odds_bands()


def test_apply_preset_gate_q3_only_mode() -> None:
    """2025 Q3 限定は 7〜9 月の 2025 行だけゲートする."""
    config = PresetGateConfig(exclude_odds_10_20=True, apply_mode="year_2025_q3_only")
    gated = apply_preset_postpurchase_gate(_sample_purchased("std"), config)
    assert len(gated) == 2
    assert set(gated["race_id"]) == {"std-2", "std-3"}


def test_stake_scale_zero_excludes_month_from_purchase_rate() -> None:
    """stake_scale=0.0 はその月を買わない扱いで購入率に含めない."""
    config = PresetGateConfig(stake_scale_month_08=0.0)
    gated = apply_preset_postpurchase_gate(_sample_purchased("std"), config)
    assert len(gated) == 2
    assert set(gated["race_id"]) == {"std-2", "std-3"}


def _collapsed_volume_fixture() -> dict[PresetKey, pd.DataFrame]:
    """除外ゲートで標準参戦が潰れる合成購入 CSV を返す."""
    rows: list[dict[str, object]] = []
    for i in range(100):
        band = ODDS_BAND_5_10 if i % 5 == 0 else ODDS_BAND_10_20
        rows.append(
            {
                "race_id": f"std-{i}",
                "race_date": f"2025-{(i % 12) + 1:02d}-15",
                "bet_amount": 1000,
                "payout": 1200,
                "profit": 200,
                "is_hit": 1,
                "odds_band": band,
            }
        )
    rows.append(
        {
            "race_id": "std-keep",
            "race_date": "2025-06-01",
            "bet_amount": 1000,
            "payout": 1200,
            "profit": 200,
            "is_hit": 1,
            "odds_band": ODDS_BAND_3_5,
        }
    )
    standard = pd.DataFrame(rows)
    focus = pd.DataFrame(
        [
            {
                "race_id": f"foc-{i}",
                "race_date": f"2025-{(i % 12) + 1:02d}-01",
                "bet_amount": 1000,
                "payout": 1500,
                "profit": 500,
                "is_hit": 1,
                "odds_band": ODDS_BAND_5_10,
            }
            for i in range(30)
        ]
    )
    defensive = pd.DataFrame(
        [
            {
                "race_id": f"def-{i}",
                "race_date": f"2025-{(i % 12) + 1:02d}-10",
                "bet_amount": 1000,
                "payout": 1100,
                "profit": 100,
                "is_hit": 1,
                "odds_band": ODDS_BAND_10_20,
            }
            for i in range(20)
        ]
    )
    return {"standard": standard, "focus": focus, "defensive": defensive}


def test_volume_penalty_reduces_score_for_collapsed_standard() -> None:
    """標準をほぼ全除外するゲートは購入レースが極端に少ないこと."""
    purchased = _collapsed_volume_fixture()
    collapse = PresetGateConfig(
        exclude_odds_5_10=True,
        exclude_odds_10_20=True,
        exclude_odds_20_plus=True,
        apply_mode="global",
    )
    metrics_c, _, _, _ = evaluate_trial_gate_bundle(
        purchased,
        {key: collapse for key in purchased},
    )
    assert metrics_c["standard"].purchase_rate < 0.01
    assert metrics_c["standard"].slices["overall"]["n_races"] < 20


def test_assign_tier_s_when_all_goals_met() -> None:
    """全ゴール達成時は Tier S であること."""
    row = {
        "bet_amount": 100,
        "payout": 200,
        "profit": 100,
        "is_hit": 1,
    }
    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": pd.DataFrame(
            [
                {"race_id": "s1", "race_date": "2025-06-01", **row},
                {"race_id": "s2", "race_date": "2026-02-01", **row},
            ]
        ),
        "focus": pd.DataFrame(
            [
                {"race_id": "f1", "race_date": "2025-07-01", **row},
                {"race_id": "f2", "race_date": "2026-03-01", **row},
            ]
        ),
        "defensive": pd.DataFrame(
            [
                {"race_id": "d1", "race_date": "2025-08-01", **row},
                {"race_id": "d2", "race_date": "2026-04-01", **row},
            ]
        ),
    }
    configs: dict[PresetKey, PresetGateConfig] = {key: PresetGateConfig() for key in purchased}
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        key: evaluate_preset_gated_metrics(
            purchased[key],
            configs[key],
            preset_key=key,
            n_total_races=10,
        )
        for key in purchased
    }
    # Manually inflate purchase rates for G-PR: foc > std > def
    metrics["standard"] = type(metrics["standard"])(
        preset_key="standard",
        slices=metrics["standard"].slices,
        purchase_rate=0.3,
        n_bets=metrics["standard"].n_bets,
    )
    metrics["focus"] = type(metrics["focus"])(
        preset_key="focus",
        slices=metrics["focus"].slices,
        purchase_rate=0.5,
        n_bets=metrics["focus"].n_bets,
    )
    metrics["defensive"] = type(metrics["defensive"])(
        preset_key="defensive",
        slices=metrics["defensive"].slices,
        purchase_rate=0.1,
        n_bets=metrics["defensive"].n_bets,
    )
    for key in metrics:
        boosted_slices = {
            sid: {**sl, "n_races": 100, "recovery_rate_pct": 150.0} for sid, sl in metrics[key].slices.items()
        }
        metrics[key] = type(metrics[key])(
            preset_key=metrics[key].preset_key,
            slices=boosted_slices,
            purchase_rate=metrics[key].purchase_rate,
            n_bets=metrics[key].n_bets,
        )
    pairwise = [{"return_correlation": 0.1, "overlap_pct_of_a": 0.05}]
    tier = assign_adoption_tier(metrics, pairwise)
    assert tier == "S"
    score = compute_trial_objective_score(metrics, pairwise)
    assert score > 100.0


def _metrics_with_purchase_rates(
    purchased: dict[PresetKey, pd.DataFrame],
    *,
    pr_std: float,
    pr_foc: float,
    pr_def: float,
    roi_pct: float = 150.0,
) -> dict[PresetKey, PresetGatedMetrics]:
    """購入率と ROI を固定した PresetGatedMetrics を組み立てる."""
    configs: dict[PresetKey, PresetGateConfig] = {key: PresetGateConfig() for key in purchased}
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        key: evaluate_preset_gated_metrics(
            purchased[key],
            configs[key],
            preset_key=key,
            n_total_races=10,
        )
        for key in purchased
    }
    pr_map = {"standard": pr_std, "focus": pr_foc, "defensive": pr_def}
    updated: dict[PresetKey, PresetGatedMetrics] = {}
    for key, m in metrics.items():
        boosted_slices = {sid: {**sl, "n_races": 100, "recovery_rate_pct": roi_pct} for sid, sl in m.slices.items()}
        updated[key] = type(m)(
            preset_key=m.preset_key,
            slices=boosted_slices,
            purchase_rate=pr_map[key],
            n_bets=m.n_bets,
        )
    return updated


def test_g_pr_product_order_focus_first() -> None:
    """製品 G-PR 順位は focus > standard > defensive であること."""
    assert g_pr_product_order(0.25, 0.18, 0.12)
    assert not g_pr_product_order(0.18, 0.25, 0.12)


def _single_bet_frame(key: str) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "race_id": f"{key}-1",
                "race_date": "2025-06-01",
                "bet_amount": 100,
                "payout": 200,
                "profit": 100,
                "is_hit": 1,
            }
        ]
    )


def test_preset_pr_reference_bands_focus_relaxed_upper() -> None:
    """利益最大 PRESET 参照帯の上限が 32% であること (2026-06-15 製品緩和)."""
    _low, high = PRESET_PR_REFERENCE_BANDS["focus"]
    assert high == 0.32


def test_g_band_met_all_presets_in_band() -> None:
    """3 系が参照帯内なら g_band_met が True であること."""
    purchased: dict[PresetKey, pd.DataFrame] = {
        key: _single_bet_frame(key) for key in ("standard", "focus", "defensive")
    }
    metrics = _metrics_with_purchase_rates(
        purchased,
        pr_std=0.17,
        pr_foc=0.24,
        pr_def=0.12,
    )
    assert g_band_met(metrics)
    for key in ("standard", "focus", "defensive"):
        low, high = PRESET_PR_REFERENCE_BANDS[key]
        assert low <= metrics[key].purchase_rate <= high


def test_purchase_rate_band_penalty_outside_band() -> None:
    """帯域外はペナルティ、帯域内はボーナスであること."""
    low, high = PRESET_PR_REFERENCE_BANDS["standard"]
    mid = (low + high) / 2.0
    out_pen, out_bon = purchase_rate_band_penalty(low * 0.5, "standard")
    in_pen, in_bon = purchase_rate_band_penalty(mid, "standard")
    assert out_pen > 0.0
    assert out_bon == 0.0
    assert in_pen == 0.0
    assert in_bon > 0.0


def test_v3_scoring_prefers_in_band_over_collapsed_standard() -> None:
    """v3 G-BAND は標準の帯域内配置を v2 より高く評価すること."""
    purchased: dict[PresetKey, pd.DataFrame] = {
        key: _single_bet_frame(key) for key in ("standard", "focus", "defensive")
    }
    pairwise = [{"return_correlation": 0.1, "overlap_pct_of_a": 0.05}]
    in_band = _metrics_with_purchase_rates(purchased, pr_std=0.17, pr_foc=0.24, pr_def=0.12)
    collapsed = _metrics_with_purchase_rates(purchased, pr_std=0.06, pr_foc=0.24, pr_def=0.12)
    score_in = compute_trial_objective_score(in_band, pairwise, objective_mode="v3_g_band")
    score_out = compute_trial_objective_score(collapsed, pairwise, objective_mode="v3_g_band")
    assert score_in > score_out
    assert g_band_met(in_band)
    assert not g_band_met(collapsed)


def test_cache_profile_volume_v2_resolves_filenames_and_root() -> None:
    """volume_v2 プロファイルは PG-8 キャッシュ名と root を解決すること."""
    filenames = cache_filenames_for_profile("volume_v2")
    assert filenames["standard"] == "standard_purchased_volume_v2_cache.csv"
    assert filenames["focus"] == "focus_purchased_volume_v2_cache.csv"
    assert filenames["defensive"] == "defensive_purchased_volume_v2_cache.csv"
    root = default_cache_root_for_profile("volume_v2")
    paths = resolve_cache_paths(cache_root=root, cache_profile="volume_v2")
    assert paths["standard"].name == "standard_purchased_volume_v2_cache.csv"
    assert "volume_v2_purchased_cache" in str(root)


def test_compute_no_gate_baseline_from_sample_cache() -> None:
    """identity ゲート baseline は購入率と ROI を含むこと."""
    purchased: dict[PresetKey, pd.DataFrame] = {
        key: _sample_purchased(key) for key in ("standard", "focus", "defensive")
    }
    baseline = compute_no_gate_baseline_from_cache(purchased, n_total_races=100)
    assert set(baseline.keys()) == {"standard", "focus", "defensive"}
    for key in baseline:
        assert baseline[key]["purchase_rate"] > 0.0
        assert baseline[key]["overall_recovery_rate_pct"] is not None


def test_scoring_baseline_override_changes_pr_ratio_penalty() -> None:
    """baseline 上書きで購入率比ペナルティの基準が変わること."""
    purchased: dict[PresetKey, pd.DataFrame] = {
        key: _single_bet_frame(key) for key in ("standard", "focus", "defensive")
    }
    pairwise = [{"return_correlation": 0.1, "overlap_pct_of_a": 0.05}]
    metrics = _metrics_with_purchase_rates(purchased, pr_std=0.01, pr_foc=0.24, pr_def=0.12)
    fpa009_score = compute_trial_objective_score(metrics, pairwise, objective_mode="v3_g_band")
    custom_baseline = baseline_from_gated_metrics(metrics)
    custom_baseline["standard"]["purchase_rate"] = 0.20
    custom_score = compute_trial_objective_score(
        metrics,
        pairwise,
        objective_mode="v3_g_band",
        scoring_baseline=custom_baseline,
    )
    assert custom_score != fpa009_score


def test_identity_gate_trial_params_roundtrip() -> None:
    """identity params は全プリセット無フィルタ設定に復元できること."""
    params = identity_gate_trial_params()
    for prefix in ("standard", "focus", "defensive"):
        cfg = gate_config_from_trial_params(params, prefix)
        assert cfg.excluded_odds_bands() == frozenset()
        assert cfg.effective_halt_months() == frozenset()
        assert cfg.apply_mode == "global"
