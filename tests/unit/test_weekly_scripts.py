"""週次運用スクリプトのユニットテスト."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        msg = f"モジュールをロードできない: {file_path}"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_extract_weekly_metrics_uses_metrics_t30_first() -> None:
    """週次メトリクスが correction_summary.metrics_t30 を最優先すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_meta = {
        "best_scenario": {"n_bets": 999, "max_drawdown": -0.99},
        "best_roi_proxy_corrected": 9.99,
    }
    correction_summary = {
        "metrics_t30": {"n_bets": 12, "max_drawdown": -0.02, "roi": 1.2},
        "roi_t30_overlap": 0.5,
    }

    n_bets, roi_proxy_corrected, max_drawdown, source = module._extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=1.1,
    )

    assert n_bets == 12
    assert max_drawdown == -0.02
    assert roi_proxy_corrected == 1.2 * 1.1
    assert source == "correction_summary.metrics_t30"


def test_extract_weekly_metrics_falls_back_to_overlap_roi() -> None:
    """metrics_t30 がない場合は roi_t30_overlap を使うこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_fallback",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_meta = {
        "best_scenario": {"n_bets": 30, "max_drawdown": -0.2},
        "best_roi_proxy_corrected": 1.5,
    }
    correction_summary = {"roi_t30_overlap": 0.8}

    n_bets, roi_proxy_corrected, max_drawdown, source = module._extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=1.25,
    )

    assert n_bets == 30
    assert max_drawdown == -0.2
    assert roi_proxy_corrected == 1.0
    assert source == "correction_summary.roi_t30_overlap"


def test_filter_predictions_by_week_infers_iso_range() -> None:
    """週ラベルから ISO 週の開始・終了日を推定できること."""
    module = _load_module(
        "filter_predictions_by_week_for_test",
        Path("scripts/filter_predictions_by_week.py"),
    )
    week_start, week_end = module._infer_target_week_range("2026w10")

    assert week_start.isoformat() == "2026-03-02"
    assert week_end.isoformat() == "2026-03-08"


def test_build_confirmed_odds_source_fills_from_predictions(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """確定オッズが欠損したキーを predictions 側オッズで補完できること."""
    module = _load_module(
        "build_confirmed_odds_source_for_test",
        Path("scripts/build_confirmed_odds_source.py"),
    )
    pred_path = tmp_path / "predictions_week.csv"
    base_path = tmp_path / "confirmed_base.csv"
    out_path = tmp_path / "confirmed_out.csv"

    pd.DataFrame(
        [
            {"race_id": "R1", "horse_number": 1, "odds_t30": 3.2},
            {"race_id": "R1", "horse_number": 2, "odds_t30": 4.5},
        ]
    ).to_csv(pred_path, index=False)
    pd.DataFrame(
        [
            {"race_id": "R1", "horse_number": 1, "odds": 3.0},
        ]
    ).to_csv(base_path, index=False)

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_confirmed_odds_source.py",
            "--predictions-path",
            str(pred_path),
            "--base-confirmed-odds-source",
            str(base_path),
            "--output-path",
            str(out_path),
        ],
    )
    module.main()

    out = pd.read_csv(out_path).sort_values(["race_id", "horse_number"]).reset_index(drop=True)
    assert len(out) == 2
    assert out.loc[0, "odds"] == 3.0
    assert out.loc[1, "odds"] == 4.5


def test_slippage_band_monitoring_warns_on_low_real_confirmed_ratio() -> None:
    """real_confirmed_ratio が閾値未満の場合に warn フラグが立つこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_ratio_warn",
        Path("scripts/mvp_weekly_summary.py"),
    )
    correction_summary = {
        "slippage_band_audit": [
            {"band": "3.5-10", "n_bets": 100, "slippage_impact_band": 0.0, "real_confirmed_ratio": 0.5},
            {"band": "10-30", "n_bets": 50, "slippage_impact_band": 0.0, "real_confirmed_ratio": 0.6},
        ],
    }
    result = module._extract_slippage_band_monitoring(correction_summary)
    assert result is not None
    assert result["real_confirmed_ratio_warn"] is True
    expected_ratio = (0.5 * 100 + 0.6 * 50) / 150
    assert abs(result["overall_real_confirmed_ratio"] - expected_ratio) < 1e-6


def test_slippage_band_monitoring_no_warn_on_high_ratio() -> None:
    """real_confirmed_ratio が閾値以上の場合に warn フラグが立たないこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_ratio_ok",
        Path("scripts/mvp_weekly_summary.py"),
    )
    correction_summary = {
        "slippage_band_audit": [
            {"band": "3.5-10", "n_bets": 100, "slippage_impact_band": 0.0, "real_confirmed_ratio": 1.0},
            {"band": "10-30", "n_bets": 50, "slippage_impact_band": 0.0, "real_confirmed_ratio": 0.9},
        ],
    }
    result = module._extract_slippage_band_monitoring(correction_summary)
    assert result is not None
    assert result["real_confirmed_ratio_warn"] is False


def test_build_weekly_comparison_report_outputs_files(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """progress.json から比較 CSV/Markdown を生成できること."""
    module = _load_module(
        "build_weekly_comparison_report_for_test",
        Path("scripts/build_weekly_comparison_report.py"),
    )
    progress_path = tmp_path / "progress.json"
    output_csv = tmp_path / "weekly_comparison.csv"
    output_md = tmp_path / "weekly_comparison.md"
    progress_path.write_text(
        (
            '{"entries": ['
            '{"week_label":"2026w08","n_bets":10,"roi_proxy_corrected":1.1,"max_drawdown":-0.1,'
            '"cf_drift_status":"warn","cf_drift_rate":0.11,"cg1_count_eligible":false,'
            '"traceability":{"data_range":{"data_range_start":"2026-02-21","data_range_end":"2026-02-22"}},'
            '"operation_recommendation":{"action":"shrink","recommended_bet_size_scale":0.5}},'
            '{"week_label":"note_ignore"}'
            "]}"
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_weekly_comparison_report.py",
            "--progress-path",
            str(progress_path),
            "--output-csv-path",
            str(output_csv),
            "--output-md-path",
            str(output_md),
        ],
    )
    module.main()

    df = pd.read_csv(output_csv)
    assert list(df["week_label"]) == ["2026w08"]
    assert output_md.exists()
