"""runtime profile replay スクリプトのユニットテスト."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        msg = f"モジュールをロードできない: {file_path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_resolve_runtime_adjustments_prefers_band_then_bucket_then_default(tmp_path: Path) -> None:
    """補正係数は band > bucket > default の優先順で解決されること."""
    module = _load_module(
        "runtime_profile_replay_for_test_order",
        Path("scripts/evaluate_runtime_profile_replay.py"),
    )
    profile_path = tmp_path / "profile.toml"
    profile_path.write_text(
        "\n".join(
            [
                "t30_max_minutes = 45",
                "t60_max_minutes = 75",
                "default_odds_factor = 1.1",
                "default_slippage_scale = 1.2",
                "t30_odds_factor = 0.98",
                "t30_slippage_scale = 1.05",
                "t30_odds_factor_band_10_30 = 0.91",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    profile = module._load_profile(profile_path)

    odds_factor, slippage_scale, bucket = module._resolve_runtime_adjustments(
        odds_t30=12.0,
        applied_minutes_before=30,
        profile=profile,
    )
    assert bucket == "t30"
    assert abs(odds_factor - 0.91) < 1e-9
    assert abs(slippage_scale - 1.05) < 1e-9

    odds_factor_2, slippage_scale_2, bucket_2 = module._resolve_runtime_adjustments(
        odds_t30=2.5,
        applied_minutes_before=100,
        profile=profile,
    )
    assert bucket_2 == "default"
    assert abs(odds_factor_2 - 1.1) < 1e-9
    assert abs(slippage_scale_2 - 1.2) < 1e-9


def test_evaluate_week_profile_replays_with_runtime_adjustments(tmp_path: Path) -> None:
    """週次 CSV と補正サマリから replay 指標を計算できること."""
    module = _load_module(
        "runtime_profile_replay_for_test_eval",
        Path("scripts/evaluate_runtime_profile_replay.py"),
    )
    weekly_dir = tmp_path / "weekly"
    weekly_dir.mkdir(parents=True, exist_ok=True)
    week_label = "2026w13"

    correction_summary_path = tmp_path / "correction_summary.json"
    correction_summary_path.write_text(
        json.dumps(
            {
                "threshold": 0.2,
                "trigger_mode": "absolute",
                "trigger_topk": 1,
                "trigger_daily_top_ratio": 0.05,
                "max_bets_per_race": 1,
                "slippage_rate": 0.03,
                "min_odds": 1.1,
                "max_odds": 80.0,
            }
        ),
        encoding="utf-8",
    )
    (weekly_dir / f"{week_label}.json").write_text(
        json.dumps({"correction_summary_path": str(correction_summary_path)}),
        encoding="utf-8",
    )

    pd.DataFrame(
        [
            {
                "race_id": "R1",
                "race_date": "2026-03-29",
                "horse_number": 1,
                "pred_return": 0.35,
                "target_win": 1,
                "odds_t30": 8.0,
                "computed_minutes_before": 31,
                "applied_minutes_before": 31,
            },
            {
                "race_id": "R1",
                "race_date": "2026-03-29",
                "horse_number": 2,
                "pred_return": 0.15,
                "target_win": 0,
                "odds_t30": 20.0,
                "computed_minutes_before": 31,
                "applied_minutes_before": 31,
            },
        ]
    ).to_csv(weekly_dir / f"{week_label}_predictions_meta_week.csv", index=False)

    profile_path = tmp_path / "baseline.toml"
    profile_path.write_text(
        "\n".join(
            [
                "t30_max_minutes = 45",
                "t60_max_minutes = 75",
                "default_odds_factor = 1.0",
                "default_slippage_scale = 1.0",
                "t30_odds_factor = 0.95",
                "t30_slippage_scale = 1.10",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    profile = module._load_profile(profile_path)

    result = module._evaluate_week_profile(
        week_label=week_label,
        profile=profile,
        weekly_dir=weekly_dir,
        fixed_bet_amount=100,
    )
    metrics = result["metrics"]
    assert int(metrics["n_bets"]) == 1
    assert int(metrics["n_hits"]) == 1
    assert float(metrics["roi_runtime"]) > 0.0
    assert abs(float(metrics["mean_runtime_odds_factor"]) - 0.95) < 1e-9


def test_applied_minutes_stratum_bins() -> None:
    """τ ストラットビンが設計どおりであること."""
    module = _load_module(
        "runtime_profile_replay_strata",
        Path("scripts/evaluate_runtime_profile_replay.py"),
    )
    assert module._applied_minutes_stratum(30) == "16_30"
    assert module._applied_minutes_stratum(10) == "le_15"
    assert module._applied_minutes_stratum(0) == "at_or_after_post"
    assert module._applied_minutes_stratum(None) == "unknown"


def test_metrics_by_stratum_splits_bets() -> None:
    """ストラット別に n_bets が分割集計されること."""
    module = _load_module(
        "runtime_profile_replay_strata_metrics",
        Path("scripts/evaluate_runtime_profile_replay.py"),
    )
    bets = pd.DataFrame(
        {
            "runtime_bucket": ["t30", "t60"],
            "target_win": [1, 0],
            "odds_runtime_adj": [3.0, 5.0],
            "pred_return": [0.2, 0.1],
            "raw_return": [2.0, -1.0],
        }
    )
    by_bucket = module._metrics_by_stratum(
        bets,
        column="runtime_bucket",
        label_fn=str,
        fixed_bet_amount=100,
    )
    assert by_bucket["t30"]["n_bets"] == 1
    assert by_bucket["t60"]["n_bets"] == 1
