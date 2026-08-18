"""週次運用スクリプトのユニットテスト."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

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


def test_extract_progress_entries_by_week_filters(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """週範囲で entries が抽出されること."""
    module = _load_module(
        "extract_progress_entries_for_test",
        Path("scripts/extract_progress_entries_by_week.py"),
    )
    inp = tmp_path / "progress_in.json"
    out = tmp_path / "progress_out.json"
    inp.write_text(
        json.dumps(
            {
                "entries": [
                    {"week_label": "2026w10", "n_bets": 1},
                    {"week_label": "2026w12", "n_bets": 2},
                    {"week_label": "2026w14", "n_bets": 3},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "extract_progress_entries_by_week.py",
            "--input-path",
            str(inp),
            "--output-path",
            str(out),
            "--week-from",
            "2026w11",
            "--week-to",
            "2026w13",
        ],
    )
    module.main()
    data = json.loads(out.read_text(encoding="utf-8"))
    labels = [e["week_label"] for e in data["entries"]]
    assert labels == ["2026w12"]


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


def test_filter_predictions_by_week_fills_runtime_minutes_when_missing() -> None:
    """runtime 分前列が欠損している入力でも週次出力へ補完されること."""
    module = _load_module(
        "filter_predictions_by_week_for_test_runtime_fill",
        Path("scripts/filter_predictions_by_week.py"),
    )
    source = pd.DataFrame(
        [
            {"race_id": "r1", "race_date": "2026-03-28", "odds_t30": 3.4},
            {"race_id": "r2", "race_date": "2026-03-29", "odds_t30": 10.0},
        ]
    )

    out = module._ensure_runtime_minute_columns(source)

    assert "computed_minutes_before" in out.columns
    assert "applied_minutes_before" in out.columns
    assert int(out.loc[0, "computed_minutes_before"]) == 30
    assert int(out.loc[1, "applied_minutes_before"]) == 30


def test_filter_predictions_by_week_keeps_existing_runtime_minutes() -> None:
    """既存 runtime 分前列がある場合は値を上書きしないこと."""
    module = _load_module(
        "filter_predictions_by_week_for_test_runtime_keep",
        Path("scripts/filter_predictions_by_week.py"),
    )
    source = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2026-03-28",
                "odds_t30": 3.4,
                "computed_minutes_before": 12,
                "applied_minutes_before": 15,
            }
        ]
    )

    out = module._ensure_runtime_minute_columns(source)

    assert int(out.loc[0, "computed_minutes_before"]) == 12
    assert int(out.loc[0, "applied_minutes_before"]) == 15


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


def test_extract_no_bet_monitoring_from_race_decision_csv(tmp_path: Path) -> None:
    """race_decision.csv から見送り監査値を抽出できること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_no_bet",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_dir = tmp_path / "meta_run"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_meta.json").write_text("{}", encoding="utf-8")
    pd.DataFrame(
        [
            {"race_date": "2026-03-14", "race_id": "R1", "decision": "NO_BET", "no_bet_reason": "no_candidate"},
            {"race_date": "2026-03-14", "race_id": "R2", "decision": "NO_BET", "no_bet_reason": "max_bet_per_day"},
            {"race_date": "2026-03-15", "race_id": "R3", "decision": "BET", "no_bet_reason": ""},
            {"race_date": "2026-03-15", "race_id": "R4", "decision": "NO_BET", "no_bet_reason": "no_candidate"},
        ]
    ).to_csv(run_dir / "race_decision.csv", index=False)

    result = module._extract_no_bet_monitoring(
        run_meta_path=run_dir / "run_meta.json",
        week_label="2026w13",
        output_dir=tmp_path,
    )
    assert int(result["total_races"]) == 4
    assert int(result["no_bet_races"]) == 3
    assert abs(float(result["no_bet_rate"]) - 0.75) < 1e-9
    assert str(result["no_bet_reason_top"]) == "no_candidate"
    assert int(result["consecutive_no_bet_races"]) == 2
    assert result["no_bet_reason_distribution_by_bet_type"] == {"unknown": {"no_candidate": 2, "max_bet_per_day": 1}}
    assert str(result["no_bet_reason_primary_race_level"]) in {"no_candidate", "max_bet_per_day", "BET"}
    assert int(result["no_bet_reason_primary_race_level_distribution"]["BET"]) == 1
    assert int(result["no_bet_reason_primary_race_level_distribution"]["no_candidate"]) == 2
    assert int(result["no_bet_reason_primary_race_level_distribution"]["max_bet_per_day"]) == 1


def test_extract_no_bet_monitoring_parses_reason_by_bet_type(tmp_path: Path) -> None:
    """bet_type:reason 形式を券種別分布として集計できること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_no_bet_by_type",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_dir = tmp_path / "meta_run_by_type"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_meta.json").write_text("{}", encoding="utf-8")
    pd.DataFrame(
        [
            {
                "race_date": "2026-03-14",
                "race_id": "R1",
                "decision": "NO_BET",
                "no_bet_reason": "win:min_race_ev|wide:pair_unavailable",
            },
            {
                "race_date": "2026-03-15",
                "race_id": "R2",
                "decision": "NO_BET",
                "no_bet_reason": "show:min_confidence_gap",
            },
        ]
    ).to_csv(run_dir / "race_decision.csv", index=False)

    result = module._extract_no_bet_monitoring(
        run_meta_path=run_dir / "run_meta.json",
        week_label="2026w13",
        output_dir=tmp_path,
    )
    assert result["no_bet_races_by_bet_type"] == {
        "win": 1,
        "show": 1,
        "wide": 1,
        "frame_quinella": 0,
        "quinella": 0,
        "exacta": 0,
        "trio": 0,
        "trifecta": 0,
    }
    assert result["no_bet_rate_by_bet_type"] == {
        "win": 0.5,
        "show": 0.5,
        "wide": 0.5,
        "frame_quinella": 0.0,
        "quinella": 0.0,
        "exacta": 0.0,
        "trio": 0.0,
        "trifecta": 0.0,
    }
    assert result["no_bet_reason_distribution_by_bet_type"] == {
        "win": {"min_race_ev": 1},
        "wide": {"pair_unavailable": 1},
        "show": {"min_confidence_gap": 1},
    }


def test_extract_no_bet_monitoring_includes_grade_special_metrics(tmp_path: Path) -> None:
    """重賞特例の見送り率/賭け額比率が集計されること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_grade_special_metrics",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_dir = tmp_path / "meta_run_grade_special"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_meta.json").write_text("{}", encoding="utf-8")
    pd.DataFrame(
        [
            {
                "race_date": "2026-03-14",
                "race_id": "R1",
                "decision": "NO_BET",
                "no_bet_reason": "win:min_race_ev",
                "grade_cd": "A",
                "grade_special_applied": "false",
            },
            {
                "race_date": "2026-03-14",
                "race_id": "R2",
                "decision": "BET",
                "no_bet_reason": "",
                "grade_cd": "B",
                "grade_special_applied": "true",
            },
            {
                "race_date": "2026-03-15",
                "race_id": "R3",
                "decision": "BET",
                "no_bet_reason": "",
                "grade_cd": "",
                "grade_special_applied": "false",
            },
        ]
    ).to_csv(run_dir / "race_decision.csv", index=False)

    pd.DataFrame(
        [
            {"race_id": "R2", "bet_amount": 150, "grade_cd": "B", "grade_special_applied": "true"},
            {"race_id": "R3", "bet_amount": 50, "grade_cd": "", "grade_special_applied": "false"},
        ]
    ).to_csv(tmp_path / "2026w13_portfolio_bets.csv", index=False)

    result = module._extract_no_bet_monitoring(
        run_meta_path=run_dir / "run_meta.json",
        week_label="2026w13",
        output_dir=tmp_path,
    )
    grade = result["grade_special_monitoring"]
    assert grade["grade_target_total_races"] == 2
    assert grade["grade_target_no_bet_races"] == 1
    assert abs(float(grade["grade_target_no_bet_rate"]) - 0.5) < 1e-9
    assert grade["grade_special_applied_races"] == 1
    assert grade["total_bet_amount"] == 200
    assert grade["grade_target_total_bet_amount"] == 150
    assert abs(float(grade["grade_target_bet_amount_share"]) - 0.75) < 1e-9
    assert grade["grade_special_applied_total_bet_amount"] == 150
    assert abs(float(grade["grade_special_applied_bet_amount_share"]) - 0.75) < 1e-9


def test_extract_no_bet_monitoring_returns_default_when_missing(tmp_path: Path) -> None:
    """race_decision.csv がない場合はデフォルト監査値を返すこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_no_bet_default",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_dir = tmp_path / "meta_run_missing"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_meta.json").write_text("{}", encoding="utf-8")

    result = module._extract_no_bet_monitoring(
        run_meta_path=run_dir / "run_meta.json",
        week_label="2026w13",
        output_dir=tmp_path,
    )
    assert int(result["total_races"]) == 0
    assert int(result["no_bet_races"]) == 0
    assert float(result["no_bet_rate"]) == 0.0
    assert result["no_bet_races_by_bet_type"] == {
        "win": 0,
        "show": 0,
        "wide": 0,
        "frame_quinella": 0,
        "quinella": 0,
        "exacta": 0,
        "trio": 0,
        "trifecta": 0,
    }
    assert result["no_bet_rate_by_bet_type"] == {
        "win": 0.0,
        "show": 0.0,
        "wide": 0.0,
        "frame_quinella": 0.0,
        "quinella": 0.0,
        "exacta": 0.0,
        "trio": 0.0,
        "trifecta": 0.0,
    }
    assert str(result["no_bet_reason_top"]) == "race_decision_not_found"
    assert result["no_bet_reason_distribution_by_bet_type"] == {
        "win": {"race_decision_not_found": 0},
        "show": {"race_decision_not_found": 0},
        "wide": {"race_decision_not_found": 0},
        "frame_quinella": {"race_decision_not_found": 0},
        "quinella": {"race_decision_not_found": 0},
        "exacta": {"race_decision_not_found": 0},
        "trio": {"race_decision_not_found": 0},
        "trifecta": {"race_decision_not_found": 0},
    }
    assert int(result["consecutive_no_bet_races"]) == 0


def test_extract_realized_pnl_decomposition_from_portfolio_bets(tmp_path: Path) -> None:
    """portfolio_bets.csv から実現PnL分解を集計できること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_realized_pnl",
        Path("scripts/mvp_weekly_summary.py"),
    )
    portfolio_bets = tmp_path / "2026w13_portfolio_bets.csv"
    pd.DataFrame(
        [
            {
                "bet_amount": 100,
                "profit": 20,
                "ev_adj": 1.1,
                "p_hit": 0.2,
                "odds_raw": 5.0,
                "odds_adj": 4.5,
            },
            {
                "bet_amount": 200,
                "profit": -200,
                "ev_adj": 0.8,
                "p_hit": 0.1,
                "odds_raw": 10.0,
                "odds_adj": 9.0,
            },
        ]
    ).to_csv(portfolio_bets, index=False)
    result = module._extract_realized_pnl_decomposition(week_label="2026w13", output_dir=tmp_path)
    assert result["available"] is True
    assert result["total_bet_amount"] == 300
    assert result["realized_profit"] == -180.0
    assert result["rows_with_ev_adj"] == 2
    assert result["rows_with_slippage_fields"] == 2
    assert result["expected_slippage_loss_model"] == pytest.approx(30.0)
    assert result["realized_roi"] == pytest.approx(0.4)


def test_extract_realized_pnl_decomposition_returns_unavailable_when_missing(tmp_path: Path) -> None:
    """portfolio_bets.csv がない場合は unavailable を返すこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_realized_pnl_missing",
        Path("scripts/mvp_weekly_summary.py"),
    )
    result = module._extract_realized_pnl_decomposition(week_label="2026w13", output_dir=tmp_path)
    assert result["available"] is False
    assert result["reason"] == "portfolio_bets_not_found"


def test_load_pro_mode_portfolio_bet_rows_excludes_play(tmp_path: Path) -> None:
    """PLAY mode 行が PRO 集計用 portfolio_bets 読込から除外されること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_pro_mode_filter",
        Path("scripts/mvp_weekly_summary.py"),
    )
    portfolio_bets = tmp_path / "2026w13_portfolio_bets.csv"
    pd.DataFrame(
        [
            {"session_mode": "pro", "bet_amount": 100, "race_id": "R1"},
            {"session_mode": "play", "bet_amount": 999, "race_id": "R2"},
            {"bet_amount": 50, "race_id": "R3"},
        ]
    ).to_csv(portfolio_bets, index=False)

    rows = module._load_pro_mode_portfolio_bet_rows(portfolio_bets_path=portfolio_bets)
    assert len(rows) == 2
    assert {row["race_id"] for row in rows} == {"R1", "R3"}
    assert all(row.get("session_mode", "pro") != "play" for row in rows)


def test_extract_realized_pnl_decomposition_excludes_play_mode_rows(tmp_path: Path) -> None:
    """実現PnL分解が PLAY mode 行を集計から除外すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_realized_pnl_play_filter",
        Path("scripts/mvp_weekly_summary.py"),
    )
    portfolio_bets = tmp_path / "2026w13_portfolio_bets.csv"
    pd.DataFrame(
        [
            {
                "session_mode": "pro",
                "bet_amount": 100,
                "profit": 20,
                "ev_adj": 1.1,
                "p_hit": 0.2,
                "odds_raw": 5.0,
                "odds_adj": 4.5,
            },
            {
                "session_mode": "play",
                "bet_amount": 900,
                "profit": -900,
                "ev_adj": 0.5,
                "p_hit": 0.1,
                "odds_raw": 10.0,
                "odds_adj": 9.0,
            },
        ]
    ).to_csv(portfolio_bets, index=False)

    result = module._extract_realized_pnl_decomposition(week_label="2026w13", output_dir=tmp_path)
    assert result["available"] is True
    assert result["total_bet_amount"] == 100
    assert result["realized_profit"] == 20.0
    assert result["rows_total"] == 1


def test_extract_grade_special_bet_amount_monitoring_excludes_play_mode_rows(tmp_path: Path) -> None:
    """重賞賭け額監視が PLAY mode 行を集計から除外すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_grade_special_play_filter",
        Path("scripts/mvp_weekly_summary.py"),
    )
    portfolio_bets = tmp_path / "2026w13_portfolio_bets.csv"
    pd.DataFrame(
        [
            {
                "session_mode": "pro",
                "bet_amount": 200,
                "grade_cd": "A",
                "grade_special_applied": "true",
            },
            {
                "session_mode": "play",
                "bet_amount": 800,
                "grade_cd": "A",
                "grade_special_applied": "true",
            },
        ]
    ).to_csv(portfolio_bets, index=False)

    result = module._extract_grade_special_bet_amount_monitoring(week_label="2026w13", output_dir=tmp_path)
    assert result["bet_amount_monitoring_status"] == "ok"
    assert result["total_bet_amount"] == 200
    assert result["grade_target_total_bet_amount"] == 200
    assert result["grade_special_applied_total_bet_amount"] == 200


def test_extract_doctrine_alignment_excludes_play_mode_rows(tmp_path: Path) -> None:
    """doctrine_alignment が PLAY mode 行を集計から除外すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_doctrine_alignment_play_filter",
        Path("scripts/mvp_weekly_summary.py"),
    )
    portfolio_bets = tmp_path / "2026w13_portfolio_bets.csv"
    pd.DataFrame(
        [
            {
                "session_mode": "pro",
                "bet_amount": 1000,
                "profit": 500,
                "is_hit": 1,
                "zone": "A",
                "popularity": 1,
            },
            {
                "session_mode": "play",
                "bet_amount": 1000,
                "profit": -1000,
                "is_hit": 0,
                "zone": "C",
                "popularity": 10,
            },
        ]
    ).to_csv(portfolio_bets, index=False)

    result = module._extract_doctrine_alignment(
        week_label="2026w13",
        output_dir=tmp_path,
        weekly_roi=1.05,
    )
    assert result["available"] is True
    assert result["zone_share"]["A"] == pytest.approx(1.0)
    assert result["zone_share"]["B"] == pytest.approx(0.0)
    assert result["zone_share"]["C"] == pytest.approx(0.0)
    assert result["hit_rate"] == pytest.approx(1.0)


def test_extract_doctrine_alignment_from_portfolio_bets(tmp_path: Path) -> None:
    """portfolio_bets.csv から doctrine_alignment ブロックを構築できること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_doctrine_alignment",
        Path("scripts/mvp_weekly_summary.py"),
    )
    portfolio_bets = tmp_path / "2026w13_portfolio_bets.csv"
    pd.DataFrame(
        [
            {"bet_amount": 1000, "profit": 500, "is_hit": 1, "zone": "A", "popularity": 1},
            {"bet_amount": 1000, "profit": -1000, "is_hit": 0, "zone": "B", "popularity": 5},
        ]
    ).to_csv(portfolio_bets, index=False)
    result = module._extract_doctrine_alignment(
        week_label="2026w13",
        output_dir=tmp_path,
        weekly_roi=1.05,
    )
    assert result["available"] is True
    assert result["zone_share"]["A"] == pytest.approx(0.5)
    assert result["zone_share"]["B"] == pytest.approx(0.5)
    assert result["doctrine_penalty_alpha"] == 0.0
    assert result["auto_halt_status"] in {"active", "warn", "halt"}
    assert "hit_rate_context" in result
    assert result["hit_rate_context"]["verdict"] in {"normal", "above_high", "below_low"}
    assert result["tactic_switch_count"] == 0


def test_extract_staking_mode_shadow_diff_from_weekly_json(tmp_path: Path) -> None:
    """prod / shadow 週次 JSON から staking_mode_shadow_diff を構築できること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_shadow_diff",
        Path("scripts/mvp_weekly_summary.py"),
    )
    prod_summary = {
        "week_label": "2026w13",
        "roi_proxy_corrected": 1.0,
        "max_drawdown": -0.05,
        "n_bets": 100,
    }
    shadow_path = tmp_path / "2026w13_shadow.json"
    shadow_path.write_text(
        json.dumps(
            {
                "week_label": "2026w13",
                "roi_proxy_corrected": 1.05,
                "max_drawdown": -0.04,
                "n_bets": 95,
            }
        ),
        encoding="utf-8",
    )
    result = module._extract_staking_mode_shadow_diff(
        prod_summary=prod_summary,
        shadow_weekly_path=shadow_path,
    )
    assert result["available"] is True
    assert result["roi_proxy_diff_pct"] == pytest.approx(5.0)
    assert result["n_bets_diff_pct"] == pytest.approx(-5.0)


def test_build_no_bet_recommendation_warns_on_streak() -> None:
    """見送り率の連続超過で warn 判定になること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_no_bet_warn",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {"week_label": "2026w10", "no_bet_rate": 0.21},
        {"week_label": "2026w11", "no_bet_rate": 0.22},
        {"week_label": "2026w12", "no_bet_rate": 0.24},
    ]
    weekly_summary = {"consecutive_no_bet_races": 5}
    result = module._build_no_bet_recommendation(entries_sorted=entries_sorted, weekly_summary=weekly_summary)
    assert result["status"] == "warn"
    assert result["reason"] == "no_bet_rate_warn_streak"


def test_build_no_bet_recommendation_stops_on_high_streak() -> None:
    """見送り率の高止まり連続で stop 判定になること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_no_bet_stop",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {"week_label": "2026w11", "no_bet_rate": 0.97},
        {"week_label": "2026w12", "no_bet_rate": 0.96},
    ]
    weekly_summary = {"consecutive_no_bet_races": 20}
    result = module._build_no_bet_recommendation(entries_sorted=entries_sorted, weekly_summary=weekly_summary)
    assert result["status"] == "stop"
    assert result["reason"] == "no_bet_rate_stop_streak"


def test_merge_operation_recommendation_respects_no_bet_stop() -> None:
    """cf が ok でも no_bet stop なら stop を返すこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_merge_recommendation",
        Path("scripts/mvp_weekly_summary.py"),
    )
    merged = module._merge_operation_recommendation(
        drift_recommendation={"action": "continue", "recommended_bet_size_scale": 1.0, "reason": "cf_drift_status_ok"},
        rollback_recommendation={"status": "ok", "reason": "rollback_status_ok"},
        no_bet_recommendation={"status": "stop", "reason": "no_bet_rate_stop_streak"},
    )
    assert merged["action"] == "stop"
    assert float(merged["recommended_bet_size_scale"]) == 0.0


def test_build_rollback_recommendation_uses_fast_r3_scope() -> None:
    """rollback 判定は count_for_cg1=true の fast-r3 系列を優先すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_rollback_scope",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {
            "week_label": "2026w10",
            "count_for_cg1": True,
            "roi_proxy_corrected": 1.2,
            "guardrail_triggered": True,
        },
        {
            "week_label": "2026w11",
            "count_for_cg1": False,
            "roi_proxy_corrected": 0.8,
            "guardrail_triggered": False,
        },
        {
            "week_label": "2026w12",
            "count_for_cg1": True,
            "roi_proxy_corrected": 1.1,
            "guardrail_triggered": True,
        },
    ]
    result = module._build_rollback_recommendation(entries_sorted=entries_sorted)
    assert result["status"] == "warn"
    assert result["reason"] == "rollback_guardrail_streak_warn"
    assert int(result["consecutive_guardrail_weeks"]) == 2


def test_filter_entries_up_to_target_week_excludes_future_weeks() -> None:
    """対象週以前に絞るフィルタが future week を除外すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_filter_entries_by_week",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {"week_label": "2026w11", "guardrail_triggered": True},
        {"week_label": "2026w12", "guardrail_triggered": True},
        {"week_label": "2026w13", "guardrail_triggered": True},
    ]
    filtered = module._filter_entries_up_to_target_week(
        entries_sorted=entries_sorted,
        target_week_label="2026w12",
    )
    assert [str(entry["week_label"]) for entry in filtered] == ["2026w11", "2026w12"]


def test_future_week_does_not_inflate_w12_rollback_streak() -> None:
    """future week が存在しても w12 の rollback streak は過大計上しないこと."""
    module = _load_module(
        "mvp_weekly_summary_for_test_future_week_rollback",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {
            "week_label": "2026w11",
            "count_for_cg1": True,
            "roi_proxy_corrected": 1.05,
            "guardrail_triggered": True,
        },
        {
            "week_label": "2026w12",
            "count_for_cg1": True,
            "roi_proxy_corrected": 0.95,
            "guardrail_triggered": True,
        },
        {
            "week_label": "2026w13",
            "count_for_cg1": True,
            "roi_proxy_corrected": 1.10,
            "guardrail_triggered": True,
        },
    ]
    filtered = module._filter_entries_up_to_target_week(
        entries_sorted=entries_sorted,
        target_week_label="2026w12",
    )
    rollback = module._build_rollback_recommendation(entries_sorted=filtered)
    assert int(rollback["consecutive_guardrail_weeks"]) == 2
    assert rollback["status"] == "warn"
    assert rollback["reason"] == "rollback_guardrail_streak_warn"


def test_build_rollback_recommendation_stops_on_three_week_guardrail_streak() -> None:
    """guardrail 3 連続で stop 判定になること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_three_week_guardrail_stop",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {"week_label": "2026w11", "count_for_cg1": True, "roi_proxy_corrected": 1.02, "guardrail_triggered": True},
        {"week_label": "2026w12", "count_for_cg1": True, "roi_proxy_corrected": 1.01, "guardrail_triggered": True},
        {"week_label": "2026w13", "count_for_cg1": True, "roi_proxy_corrected": 1.00, "guardrail_triggered": True},
    ]
    result = module._build_rollback_recommendation(entries_sorted=entries_sorted)
    assert result["status"] == "stop"
    assert result["reason"] == "rollback_guardrail_streak"
    assert int(result["consecutive_guardrail_weeks"]) == 3


def test_build_rollback_recommendation_roi_only_three_weeks_stays_warn() -> None:
    """ROI 低下のみ 3 連続では stop せず warn を維持すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_three_week_roi_warn",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {"week_label": "2026w11", "count_for_cg1": True, "roi_proxy_corrected": 0.92, "guardrail_triggered": False},
        {"week_label": "2026w12", "count_for_cg1": True, "roi_proxy_corrected": 0.88, "guardrail_triggered": False},
        {"week_label": "2026w13", "count_for_cg1": True, "roi_proxy_corrected": 0.95, "guardrail_triggered": False},
    ]
    result = module._build_rollback_recommendation(entries_sorted=entries_sorted)
    assert result["status"] == "warn"
    assert result["reason"] == "rollback_roi_streak_warn"
    assert int(result["consecutive_roi_lt_1_weeks"]) == 3


def test_merge_operation_recommendation_rollbacks_warn_to_shrink() -> None:
    """rollback が warn の場合は shrink 推奨にすること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_merge_rollback_warn",
        Path("scripts/mvp_weekly_summary.py"),
    )
    merged = module._merge_operation_recommendation(
        drift_recommendation={"action": "continue", "recommended_bet_size_scale": 1.0, "reason": "cf_drift_status_ok"},
        rollback_recommendation={"status": "warn", "reason": "rollback_guardrail_streak_warn"},
        no_bet_recommendation={"status": "ok", "reason": "no_bet_status_ok"},
    )
    assert merged["action"] == "shrink"
    assert float(merged["recommended_bet_size_scale"]) == 0.5
    assert "rollback_guardrail_streak_warn" in str(merged["reason"])


def test_build_no_bet_recommendation_warns_on_bet_type_streak() -> None:
    """全体は閾値未満でも券種別高止まりで warn 判定になること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_no_bet_warn_by_type",
        Path("scripts/mvp_weekly_summary.py"),
    )
    entries_sorted = [
        {
            "week_label": "2026w10",
            "no_bet_rate": 0.1,
            "no_bet_rate_by_bet_type": {"win": 0.21, "show": 0.1, "wide": 0.1},
        },
        {
            "week_label": "2026w11",
            "no_bet_rate": 0.1,
            "no_bet_rate_by_bet_type": {"win": 0.24, "show": 0.1, "wide": 0.1},
        },
        {
            "week_label": "2026w12",
            "no_bet_rate": 0.1,
            "no_bet_rate_by_bet_type": {"win": 0.22, "show": 0.1, "wide": 0.1},
        },
    ]
    result = module._build_no_bet_recommendation(
        entries_sorted=entries_sorted,
        weekly_summary={"consecutive_no_bet_races": 4},
    )
    assert result["status"] == "warn"
    assert str(result["reason"]).startswith("no_bet_rate_warn_streak_by_bet_type:")
    assert result["warn_bet_types"] == ["win"]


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
    output_detail_csv = tmp_path / "no_bet_reason_by_type_detail.csv"
    progress_path.write_text(
        (
            '{"entries": ['
            '{"week_label":"2026w08","n_bets":10,"roi_proxy_corrected":1.1,"max_drawdown":-0.1,'
            '"cf_drift_status":"warn","cf_drift_rate":0.11,"cg1_count_eligible":false,'
            '"no_bet_rate_by_bet_type":{"win":0.7,"show":0.4,"wide":0.2},'
            '"no_bet_warn_bet_types":["win"],"no_bet_stop_bet_types":[],'
            '"no_bet_rate":0.7,"no_bet_reason_top":"no_candidate","consecutive_no_bet_races":4,'
            '"no_bet_monitoring":{"no_bet_reason_distribution_by_bet_type":{"win":{"min_race_ev":2},"wide":{"pair_unavailable":1}}},'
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
            "--output-no-bet-detail-csv-path",
            str(output_detail_csv),
        ],
    )
    module.main()

    df = pd.read_csv(output_csv)
    assert list(df["week_label"]) == ["2026w08"]
    assert abs(float(df.loc[0, "no_bet_rate"]) - 0.7) < 1e-9
    assert str(df.loc[0, "no_bet_reason_top"]) == "no_candidate"
    assert int(df.loc[0, "consecutive_no_bet_races"]) == 4
    assert '"win": 0.7' in str(df.loc[0, "no_bet_rate_by_bet_type"])
    assert "win" in str(df.loc[0, "no_bet_warn_bet_types"])
    assert output_md.exists()
    detail_df = pd.read_csv(output_detail_csv)
    assert len(detail_df) == 2
    assert set(detail_df["bet_type"]) == {"win", "wide"}
    assert set(detail_df["reason"]) == {"min_race_ev", "pair_unavailable"}


def test_run_weekly_pipeline_extract_weekly_metrics_prefers_metrics_t30() -> None:
    """run_weekly_pipeline の週次メトリクス抽出が metrics_t30 を優先すること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_metrics",
        Path("scripts/run_weekly_pipeline.py"),
    )
    run_meta = {
        "best_scenario": {"n_bets": 99, "max_drawdown": -0.9},
        "best_roi_proxy_corrected": 9.9,
    }
    correction_summary = {
        "metrics_t30": {"n_bets": 15, "max_drawdown": -0.04, "roi": 1.1},
        "roi_t30_overlap": 0.7,
    }
    n_bets, roi_proxy_corrected, max_drawdown = module._extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=1.2,
    )
    assert n_bets == 15
    assert roi_proxy_corrected == 1.1 * 1.2
    assert max_drawdown == -0.04


def test_run_weekly_pipeline_resolve_period_test_end(tmp_path: Path) -> None:
    """run config から period.test_end を解決できること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_period_test_end",
        Path("scripts/run_weekly_pipeline.py"),
    )
    run_config_path = tmp_path / "run_config.toml"
    run_config_path.write_text(
        (f'[data]\ninput_path = "{(tmp_path / "meta.csv").as_posix()}"\n[period]\ntest_end = "2026-03-29"\n'),
        encoding="utf-8",
    )

    resolved = module._resolve_period_test_end(run_config_path)
    assert resolved is not None
    assert resolved.isoformat() == "2026-03-29"


def test_run_weekly_pipeline_assert_week_data_exists_rejects_out_of_range_period(tmp_path: Path) -> None:
    """period.test_end が対象週より前なら fail-fast で停止すること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_period_guard",
        Path("scripts/run_weekly_pipeline.py"),
    )
    input_path = tmp_path / "meta_dataset.csv"
    pd.DataFrame([{"race_date": "2026-03-29"}]).to_csv(input_path, index=False)
    run_config_path = tmp_path / "run_config.toml"
    run_config_path.write_text(
        (f'[data]\ninput_path = "{input_path.as_posix()}"\n[period]\ntest_end = "2026-03-15"\n'),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=r"period\.test_end") as exc_info:
        module._assert_week_data_exists_for_config(
            week_label="2026w13",
            run_config_path=run_config_path,
        )
    assert "period.test_end" in str(exc_info.value)
    assert "2026-03-15" in str(exc_info.value)
    assert "2026w13" in str(exc_info.value)


def test_check_p0a_l1_profile_resolves_two_configs() -> None:
    """L1 profile は stage1 + primary meta の 2 TOML を返すこと."""
    module = _load_module(
        "check_p0a_preflight_for_test_l1_profile",
        Path("scripts/check_p0a_preflight.py"),
    )
    paths = module._resolve_config_paths("l1")
    labels = [label for label, _ in paths]
    assert labels == ["stage1_l1", "meta_primary_l1"]
    assert len(paths) == 2


def test_check_p0a_preflight_passes_when_configs_aligned(tmp_path: Path) -> None:
    """4 TOML の test_end が一致し週末日以上なら ready=true となること."""
    module = _load_module(
        "check_p0a_preflight_for_test_pass",
        Path("scripts/check_p0a_preflight.py"),
    )
    configs: list[tuple[str, Path]] = []
    for label in ("stage1_c02", "stage1_stepe", "meta_primary", "meta_shadow"):
        path = tmp_path / f"{label}.toml"
        path.write_text('[period]\ntest_end = "2026-05-31"\n', encoding="utf-8")
        configs.append((label, path))

    payload = module.run_preflight(
        week_label="2026w22",
        expected_test_end="2026-05-31",
        config_paths=tuple(configs),
    )
    assert payload["ready"] is True
    assert payload["unified_test_end"] == "2026-05-31"


def test_check_p0a_preflight_fails_when_test_end_before_week_end(tmp_path: Path) -> None:
    """test_end が週末日未満なら ready=false となること."""
    module = _load_module(
        "check_p0a_preflight_for_test_fail_week",
        Path("scripts/check_p0a_preflight.py"),
    )
    configs: list[tuple[str, Path]] = []
    for label in ("stage1_c02", "stage1_stepe", "meta_primary", "meta_shadow"):
        path = tmp_path / f"{label}.toml"
        path.write_text('[period]\ntest_end = "2026-05-24"\n', encoding="utf-8")
        configs.append((label, path))

    payload = module.run_preflight(
        week_label="2026w22",
        expected_test_end="2026-05-24",
        config_paths=tuple(configs),
    )
    assert payload["ready"] is False


def test_check_p0a_preflight_fails_when_expected_test_end_mismatch(tmp_path: Path) -> None:
    """TEST_END と TOML test_end が不一致なら ready=false となること."""
    module = _load_module(
        "check_p0a_preflight_for_test_fail_env",
        Path("scripts/check_p0a_preflight.py"),
    )
    configs: list[tuple[str, Path]] = []
    for label in ("stage1_c02", "stage1_stepe", "meta_primary", "meta_shadow"):
        path = tmp_path / f"{label}.toml"
        path.write_text('[period]\ntest_end = "2026-05-24"\n', encoding="utf-8")
        configs.append((label, path))

    payload = module.run_preflight(
        week_label="2026w21",
        expected_test_end="2026-05-31",
        config_paths=tuple(configs),
    )
    assert payload["ready"] is False
    checks = {item["name"]: item for item in payload["checks"]}  # type: ignore[index]
    assert checks["expected_test_end_matches_toml"]["ok"] is False


def test_run_weekly_pipeline_builds_shadow_comparison_report(tmp_path: Path, monkeypatch) -> None:
    """shadow 比較レポートを CSV/Markdown で生成できること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_shadow",
        Path("scripts/run_weekly_pipeline.py"),
    )
    monkeypatch.chdir(tmp_path)
    primary = module.WeeklyRunArtifacts(
        variant_label="primary",
        config_path=Path("configs/backtest/base.toml"),
        run_name="base_run",
        run_meta_path=Path("artifacts/meta_model/base/run_meta.json"),
        predictions_week_path=Path("artifacts/monitoring/mvp_weekly/2026w12_predictions_meta_week.csv"),
        confirmed_week_path=Path("artifacts/correction_factor/weekly/confirmed_source_2026w12_auto.csv"),
        correction_summary_path=Path("artifacts/correction_factor/base/summary.json"),
        n_bets=20,
        roi_proxy_corrected=1.10,
        max_drawdown=-0.05,
    )
    shadow = module.WeeklyRunArtifacts(
        variant_label="shadow_drop_domain_guard",
        config_path=Path("configs/backtest/shadow.toml"),
        run_name="shadow_run",
        run_meta_path=Path("artifacts/meta_model/shadow/run_meta.json"),
        predictions_week_path=Path("artifacts/monitoring/mvp_weekly/2026w12_predictions_meta_week_shadow.csv"),
        confirmed_week_path=Path("artifacts/correction_factor/weekly/confirmed_source_2026w12_auto_shadow.csv"),
        correction_summary_path=Path("artifacts/correction_factor/shadow/summary.json"),
        n_bets=22,
        roi_proxy_corrected=1.03,
        max_drawdown=-0.06,
    )
    out_csv, out_md = module._build_shadow_comparison_report(
        week_label="2026w12",
        runs=[primary, shadow],
    )
    assert out_csv.exists()
    assert out_md.exists()
    df = pd.read_csv(out_csv)
    assert set(df["variant_label"]) == {"primary", "shadow_drop_domain_guard"}
    shadow_row = df[df["variant_label"] == "shadow_drop_domain_guard"].iloc[0]
    assert int(shadow_row["delta_n_bets_vs_primary"]) == 2


def test_run_weekly_pipeline_builds_shadow_comparison_report_custom_output_dir(tmp_path: Path, monkeypatch) -> None:
    """_build_shadow_comparison_report の output_dir が反映されること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_shadow_outdir",
        Path("scripts/run_weekly_pipeline.py"),
    )
    monkeypatch.chdir(tmp_path)
    primary = module.WeeklyRunArtifacts(
        variant_label="primary",
        config_path=Path("configs/backtest/base.toml"),
        run_name="base_run",
        run_meta_path=Path("artifacts/meta_model/base/run_meta.json"),
        predictions_week_path=Path("artifacts/monitoring/mvp_weekly/2026w12_predictions_meta_week.csv"),
        confirmed_week_path=Path("artifacts/correction_factor/weekly/confirmed_source_2026w12_auto.csv"),
        correction_summary_path=Path("artifacts/correction_factor/base/summary.json"),
        n_bets=20,
        roi_proxy_corrected=1.10,
        max_drawdown=-0.05,
    )
    shadow = module.WeeklyRunArtifacts(
        variant_label="shadow_x",
        config_path=Path("configs/backtest/shadow.toml"),
        run_name="shadow_run",
        run_meta_path=Path("artifacts/meta_model/shadow/run_meta.json"),
        predictions_week_path=Path("artifacts/monitoring/mvp_weekly/2026w12_predictions_meta_week_shadow.csv"),
        confirmed_week_path=Path("artifacts/correction_factor/weekly/confirmed_source_2026w12_auto_shadow.csv"),
        correction_summary_path=Path("artifacts/correction_factor/shadow/summary.json"),
        n_bets=22,
        roi_proxy_corrected=1.03,
        max_drawdown=-0.06,
    )
    out_dir = tmp_path / "shadow_runs" / "batch_a"
    out_csv, out_md = module._build_shadow_comparison_report(
        week_label="2026w12",
        runs=[primary, shadow],
        output_dir=out_dir,
    )
    assert out_csv.parent == out_dir
    assert out_md.parent == out_dir
    assert out_csv.name == "2026w12_shadow_comparison.csv"


def test_run_weekly_pipeline_assert_operation_not_stopped_allows_continue(tmp_path: Path) -> None:
    """運用推奨が continue の場合は停止しないこと."""
    module = _load_module(
        "run_weekly_pipeline_for_test_operation_continue",
        Path("scripts/run_weekly_pipeline.py"),
    )
    weekly_summary_path = tmp_path / "2026w11-fast-r3.json"
    weekly_summary_path.write_text(
        (
            '{"operation_recommendation":{"action":"continue","reason":"cf_drift_status_ok"},'
            '"rollback_status":"ok","rollback_reason":"rollback_status_ok"}'
        ),
        encoding="utf-8",
    )
    module._assert_operation_not_stopped(weekly_summary_path=weekly_summary_path)


def test_run_weekly_pipeline_assert_operation_not_stopped_raises_on_stop(tmp_path: Path) -> None:
    """運用推奨が stop の場合は RuntimeError を送出すること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_operation_stop",
        Path("scripts/run_weekly_pipeline.py"),
    )
    weekly_summary_path = tmp_path / "2026w11-fast-r3.json"
    weekly_summary_path.write_text(
        (
            '{"operation_recommendation":{"action":"stop","reason":"rollback_guardrail_streak"},'
            '"rollback_status":"stop","rollback_reason":"rollback_guardrail_streak"}'
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError) as exc_info:
        module._assert_operation_not_stopped(weekly_summary_path=weekly_summary_path)
    assert "運用推奨が stop のため停止" in str(exc_info.value)
    assert "rollback_guardrail_streak" in str(exc_info.value)


def test_expand_iso_week_labels_basic() -> None:
    """ISO 週ラベル展開が 2 桁ゼロ埋めであること."""
    module = _load_module(
        "run_weekly_shadow_batch_for_test_expand",
        Path("scripts/run_weekly_shadow_batch.py"),
    )
    assert module.expand_iso_week_labels(iso_year=2026, week_from=1, week_to=3) == [
        "2026w01",
        "2026w02",
        "2026w03",
    ]
    assert module.expand_iso_week_labels(iso_year=2025, week_from=52, week_to=52) == ["2025w52"]


def test_run_weekly_shadow_batch_default_week_range_2026w06_w14() -> None:
    """週範囲省略時の既定が判定評価標準 (2026w06〜w14) であること."""
    module = _load_module(
        "run_weekly_shadow_batch_for_test_default_weeks",
        Path("scripts/run_weekly_shadow_batch.py"),
    )
    argv = [
        "run_weekly_shadow_batch.py",
        "--run-config-path",
        "configs/backtest/primary.toml",
        "--shadow-config-path",
        "configs/backtest/shadow.toml",
    ]
    old = sys.argv
    try:
        sys.argv = argv
        args = module._parse_args()
    finally:
        sys.argv = old
    assert args.iso_year == 2026
    assert args.week_from == 6
    assert args.week_to == 14


def test_run_weekly_shadow_batch_assert_batch_week_coverage_calls_all_variants() -> None:
    """batch 事前検証で primary/shadow の全週チェックを呼び出すこと."""
    module = _load_module(
        "run_weekly_shadow_batch_for_test_coverage_calls",
        Path("scripts/run_weekly_shadow_batch.py"),
    )

    class DummyPipeline:
        def __init__(self) -> None:
            self.calls: list[tuple[str, Path]] = []

        def _assert_week_data_exists_for_config(self, *, week_label: str, run_config_path: Path) -> None:
            self.calls.append((week_label, run_config_path))

    pipeline = DummyPipeline()
    run_config_path = Path("configs/backtest/primary.toml")
    shadow_paths = [Path("configs/backtest/shadow_a.toml"), Path("configs/backtest/shadow_b.toml")]
    week_labels = ["2026w12", "2026w13"]

    module._assert_batch_week_coverage(
        week_labels=week_labels,
        run_config_path=run_config_path,
        shadow_paths=shadow_paths,
        pipeline=pipeline,
    )

    assert len(pipeline.calls) == 6
    assert ("2026w12", run_config_path) in pipeline.calls
    assert ("2026w13", run_config_path) in pipeline.calls
    assert ("2026w12", shadow_paths[0]) in pipeline.calls
    assert ("2026w12", shadow_paths[1]) in pipeline.calls
    assert ("2026w13", shadow_paths[0]) in pipeline.calls
    assert ("2026w13", shadow_paths[1]) in pipeline.calls


def test_run_weekly_shadow_batch_assert_batch_week_coverage_raises_on_mismatch() -> None:
    """batch 事前検証で variant の期間不整合を検出したら例外を送出すること."""
    module = _load_module(
        "run_weekly_shadow_batch_for_test_coverage_raise",
        Path("scripts/run_weekly_shadow_batch.py"),
    )

    class DummyPipeline:
        def _assert_week_data_exists_for_config(self, *, week_label: str, run_config_path: Path) -> None:
            if run_config_path.name == "shadow_bad.toml":
                msg = f"period.test_end mismatch for {week_label}"
                raise ValueError(msg)

    with pytest.raises(ValueError, match=r"period\.test_end mismatch"):
        module._assert_batch_week_coverage(
            week_labels=["2026w13"],
            run_config_path=Path("configs/backtest/primary.toml"),
            shadow_paths=[Path("configs/backtest/shadow_bad.toml")],
            pipeline=DummyPipeline(),
        )


def test_run_weekly_shadow_batch_parse_args_with_operation_gates() -> None:
    """shadow batch の運用ゲート関連オプションを解釈できること."""
    module = _load_module(
        "run_weekly_shadow_batch_for_test_parse_operation_gates",
        Path("scripts/run_weekly_shadow_batch.py"),
    )
    argv = [
        "run_weekly_shadow_batch.py",
        "--run-config-path",
        "configs/backtest/primary.toml",
        "--shadow-config-path",
        "configs/backtest/shadow.toml",
        "--run-weekly-summary",
        "--warn-bet-size-scale",
        "0.4",
        "--count-for-cg1",
        "--assert-operation-not-stopped",
        "--require-operation-approval",
        "--approval-actions",
        "shrink,stop",
        "--approval-token",
        "dummy",
        "--run-operation-healthcheck",
        "--allow-healthcheck-failure",
    ]
    old = sys.argv
    try:
        sys.argv = argv
        args = module._parse_args()
    finally:
        sys.argv = old
    assert args.run_weekly_summary is True
    assert float(args.warn_bet_size_scale) == 0.4
    assert args.count_for_cg1 is True
    assert args.assert_operation_not_stopped is True
    assert args.require_operation_approval is True
    assert args.approval_actions == "shrink,stop"
    assert args.approval_token == "dummy"
    assert args.run_operation_healthcheck is True
    assert args.allow_healthcheck_failure is True


def test_run_weekly_pipeline_parse_args_continue_on_primary_stop() -> None:
    """--continue-on-primary-stop が真として解釈されること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_parse_continue",
        Path("scripts/run_weekly_pipeline.py"),
    )
    argv = [
        "run_weekly_pipeline.py",
        "--week-label",
        "2026w11",
        "--run-config-path",
        "configs/backtest/x.toml",
        "--continue-on-primary-stop",
        "--single-race-selector-mode",
        "milp",
        "--runtime-correction-profile-path",
        "configs/runtime_correction/balanced.toml",
        "--require-operation-approval",
        "--approval-actions",
        "shrink,stop",
        "--approval-token",
        "dummy",
    ]
    old = sys.argv
    try:
        sys.argv = argv
        args = module._parse_args()
    finally:
        sys.argv = old
    assert args.continue_on_primary_stop is True
    assert args.single_race_selector_mode == "milp"
    assert args.runtime_correction_profile_path == "configs/runtime_correction/balanced.toml"
    assert args.require_operation_approval is True
    assert args.approval_actions == "shrink,stop"
    assert args.approval_token == "dummy"
    assert args.week_label == "2026w11"


def test_run_weekly_pipeline_portfolio_audit_only_parse_args() -> None:
    """--portfolio-audit-only 時は --run-config-path なしで引数が解釈されること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_parse_portfolio_audit_only",
        Path("scripts/run_weekly_pipeline.py"),
    )
    argv = [
        "run_weekly_pipeline.py",
        "--portfolio-audit-only",
        "--week-label",
        "2026w16",
        "--run-meta-path",
        "artifacts/meta_model/x/run_meta.json",
        "--predictions-week-path",
        "artifacts/monitoring/mvp_weekly/2026w16_predictions_meta_week.csv",
        "--variant-label",
        "shadow_test",
        "--no-sync-run-meta",
    ]
    old = sys.argv
    try:
        sys.argv = argv
        args = module._parse_args()
    finally:
        sys.argv = old
    assert args.portfolio_audit_only is True
    assert args.run_config_path == ""
    assert args.run_meta_path == "artifacts/meta_model/x/run_meta.json"
    assert args.predictions_week_path == "artifacts/monitoring/mvp_weekly/2026w16_predictions_meta_week.csv"
    assert args.variant_label == "shadow_test"
    assert args.no_sync_run_meta is True


def test_run_weekly_pipeline_main_requires_run_config_path() -> None:
    """週次パイプライン全体では --run-config-path が無いと停止すること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_main_requires_config",
        Path("scripts/run_weekly_pipeline.py"),
    )
    old = sys.argv
    try:
        sys.argv = ["run_weekly_pipeline.py", "--week-label", "2026w11"]
        with pytest.raises(SystemExit):
            module.main()
    finally:
        sys.argv = old


def test_run_portfolio_audit_only_cli_syncs_run_meta(tmp_path: Path, monkeypatch) -> None:
    """券種別監査のみモードが run_meta へ metrics を同期すること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_portfolio_audit_only_cli",
        Path("scripts/run_weekly_pipeline.py"),
    )
    run_meta = tmp_path / "run" / "run_meta.json"
    run_meta.parent.mkdir(parents=True, exist_ok=True)
    run_meta.write_text(json.dumps({"run_name": "t"}), encoding="utf-8")
    preds = tmp_path / "week.csv"
    preds.write_text(
        "race_id,horse_number,race_date,pred_proba,odds,post_final_position\nR001,1,2026-04-01,0.5,3.0,1\n",
        encoding="utf-8",
    )
    metrics = tmp_path / "out_metrics.json"
    metrics.write_text(
        json.dumps(
            {
                "win": {
                    "n_bets": 1,
                    "n_hits": 0,
                    "hit_rate": 0.0,
                    "total_bet": 100,
                    "total_return": 0,
                    "total_profit": -100,
                    "roi": 0.0,
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    def fake_prepare(p: Path) -> pd.DataFrame:
        assert p.resolve() == preds.resolve()
        return pd.DataFrame(
            [
                {
                    "race_id": "R001",
                    "horse_number": 1,
                    "race_date": "2026-04-01",
                    "pred_proba": 0.5,
                    "odds": 3.0,
                    "post_final_position": 1,
                },
            ],
        )

    monkeypatch.setattr(module, "_prepare_predictions_for_bet_type_processing", fake_prepare)
    monkeypatch.setattr(module, "_run_portfolio_audit", lambda **kwargs: metrics)
    monkeypatch.setattr(module, "refresh_performance_dashboard_json", lambda **kwargs: None)

    ns = SimpleNamespace(
        week_label="2026w99",
        run_meta_path=str(run_meta),
        predictions_week_path=str(preds),
        portfolio_config_path=str(tmp_path / "pf.toml"),
        variant_label="primary",
        no_sync_run_meta=False,
    )
    module._run_portfolio_audit_only_cli(ns)
    updated = json.loads(run_meta.read_text(encoding="utf-8"))
    assert "metrics_by_bet_type" in updated
    assert updated["metrics_by_bet_type"]["win"]["n_bets"] == 1


def test_run_weekly_pipeline_evaluate_operation_approval_requires_token(tmp_path: Path) -> None:
    """承認対象 action かつトークン不一致なら承認失敗すること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_operation_approval_fail",
        Path("scripts/run_weekly_pipeline.py"),
    )
    weekly_summary_path = tmp_path / "2026w11.json"
    weekly_summary_path.write_text(
        json.dumps({"operation_recommendation": {"action": "shrink", "reason": "warn"}}),
        encoding="utf-8",
    )
    result = module._evaluate_operation_approval(
        weekly_summary_path=weekly_summary_path,
        approval_actions=("shrink", "stop"),
        approval_token="provided_token",
    )
    assert result["requires_approval"] is True
    assert result["approved"] is False
    assert result["decision_reason"] == "approval_required_but_token_mismatch"


def test_run_weekly_pipeline_evaluate_operation_approval_succeeds_with_env_token(tmp_path: Path, monkeypatch) -> None:
    """承認対象 action でも環境変数トークン一致なら承認できること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_operation_approval_pass",
        Path("scripts/run_weekly_pipeline.py"),
    )
    weekly_summary_path = tmp_path / "2026w11.json"
    weekly_summary_path.write_text(
        json.dumps({"operation_recommendation": {"action": "stop", "reason": "guardrail"}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("VANGUARD_OPERATION_APPROVAL_TOKEN", "secret_token")
    result = module._evaluate_operation_approval(
        weekly_summary_path=weekly_summary_path,
        approval_actions=("shrink", "stop"),
        approval_token="secret_token",
    )
    assert result["requires_approval"] is True
    assert result["approved"] is True
    assert result["decision_reason"] == "approved"


def test_run_weekly_pipeline_write_operation_approval_audit(tmp_path: Path, monkeypatch) -> None:
    """承認監査ログを週単位JSONとして出力できること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_operation_approval_audit",
        Path("scripts/run_weekly_pipeline.py"),
    )
    monkeypatch.chdir(tmp_path)
    out_path = module._write_operation_approval_audit(
        week_label="2026w11",
        approval_result={
            "action": "continue",
            "requires_approval": False,
            "approved": True,
            "decision_reason": "approval_not_required",
        },
    )
    assert out_path.exists()
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert payload["week_label"] == "2026w11"
    assert payload["action"] == "continue"
    assert payload["approved"] is True


def test_validate_single_race_shadow_guardrails_with_dynamic_blend_passes(tmp_path: Path, monkeypatch) -> None:
    """可変重み監査を必須化した場合でも条件を満たせば PASS すること."""
    module = _load_module(
        "validate_single_race_shadow_guardrails_for_test_dynamic_pass",
        Path("scripts/validate_single_race_shadow_guardrails.py"),
    )
    primary_progress = tmp_path / "primary_progress.json"
    shadow_progress = tmp_path / "shadow_progress.json"
    output_json = tmp_path / "guardrail_report.json"
    primary_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w12",
                        "n_bets": 100,
                        "no_bet_rate": 0.1,
                        "operation_recommendation": {"action": "continue"},
                        "rollback_reason": "rollback_status_ok",
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 120,
                        "no_bet_rate": 0.12,
                        "operation_recommendation": {"action": "continue"},
                        "rollback_reason": "rollback_status_ok",
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shadow_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w12",
                        "n_bets": 98,
                        "no_bet_rate": 0.1,
                        "operation_recommendation": {"action": "continue"},
                        "rollback_reason": "rollback_status_ok",
                        "single_race_opt_monitoring": {"selector_mode": "milp"},
                        "dynamic_blend_monitoring": {
                            "enabled": True,
                            "selection_available": True,
                            "selected_weight": 0.3,
                            "selected_roi_delta": 0.05,
                        },
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 118,
                        "no_bet_rate": 0.11,
                        "operation_recommendation": {"action": "continue"},
                        "rollback_reason": "rollback_status_ok",
                        "single_race_opt_monitoring": {"selector_mode": "milp"},
                        "dynamic_blend_monitoring": {
                            "enabled": True,
                            "selection_available": True,
                            "selected_weight": 0.4,
                            "selected_roi_delta": 0.03,
                        },
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_single_race_shadow_guardrails.py",
            "--primary-progress-path",
            str(primary_progress),
            "--shadow-progress-path",
            str(shadow_progress),
            "--require-dynamic-blend-monitoring",
            "--expected-selector-mode",
            "milp",
            "--output-json",
            str(output_json),
        ],
    )
    module.main()
    report = json.loads(output_json.read_text(encoding="utf-8"))
    assert report["overall_ok"] is True
    assert report["summary"]["dynamic_selection_coverage"] == 1.0
    assert report["summary"]["selector_mode_match_ratio"] == 1.0


def test_validate_single_race_shadow_guardrails_with_dynamic_blend_fails_on_missing_selection(
    tmp_path: Path, monkeypatch
) -> None:
    """可変重み監査を必須化した場合に selection 欠落で FAIL すること."""
    module = _load_module(
        "validate_single_race_shadow_guardrails_for_test_dynamic_fail",
        Path("scripts/validate_single_race_shadow_guardrails.py"),
    )
    primary_progress = tmp_path / "primary_progress.json"
    shadow_progress = tmp_path / "shadow_progress.json"
    output_json = tmp_path / "guardrail_report_fail.json"
    primary_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w12",
                        "n_bets": 100,
                        "no_bet_rate": 0.1,
                        "operation_recommendation": {"action": "continue"},
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shadow_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w12",
                        "n_bets": 95,
                        "no_bet_rate": 0.1,
                        "operation_recommendation": {"action": "continue"},
                        "single_race_opt_monitoring": {"selector_mode": "greedy"},
                        "dynamic_blend_monitoring": {
                            "enabled": True,
                            "selection_available": False,
                        },
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_single_race_shadow_guardrails.py",
            "--primary-progress-path",
            str(primary_progress),
            "--shadow-progress-path",
            str(shadow_progress),
            "--require-dynamic-blend-monitoring",
            "--expected-selector-mode",
            "milp",
            "--output-json",
            str(output_json),
        ],
    )
    with pytest.raises(RuntimeError, match="shadow guardrail 検証に失敗"):
        module.main()
    report = json.loads(output_json.read_text(encoding="utf-8"))
    assert report["overall_ok"] is False
    check_names = [str(item["name"]) for item in report["checks"]]
    assert "dynamic_selection_coverage_sufficient" in check_names
    assert "selector_mode_matches_expected" in check_names


def test_validate_single_race_shadow_guardrails_dynamic_monitoring_from_week(tmp_path: Path, monkeypatch) -> None:
    """dynamic 監査開始週以降のみを coverage 判定に使えること."""
    module = _load_module(
        "validate_single_race_shadow_guardrails_for_test_dynamic_from_week",
        Path("scripts/validate_single_race_shadow_guardrails.py"),
    )
    primary_progress = tmp_path / "primary_progress.json"
    shadow_progress = tmp_path / "shadow_progress.json"
    output_json = tmp_path / "guardrail_report_from_week.json"
    primary_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w12",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shadow_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w12",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                        "single_race_opt_monitoring": {"selector_mode": "milp"},
                        "dynamic_blend_monitoring": {"enabled": False, "selection_available": False},
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                        "single_race_opt_monitoring": {"selector_mode": "milp"},
                        "dynamic_blend_monitoring": {
                            "enabled": True,
                            "selection_available": True,
                            "selected_weight": 0.3,
                            "selected_roi_delta": 0.02,
                        },
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_single_race_shadow_guardrails.py",
            "--primary-progress-path",
            str(primary_progress),
            "--shadow-progress-path",
            str(shadow_progress),
            "--require-dynamic-blend-monitoring",
            "--dynamic-monitoring-from-week",
            "2026w13",
            "--expected-selector-mode",
            "milp",
            "--output-json",
            str(output_json),
        ],
    )
    module.main()
    report = json.loads(output_json.read_text(encoding="utf-8"))
    assert report["overall_ok"] is True
    assert report["summary"]["dynamic_target_weeks"] == ["2026w13"]
    assert report["summary"]["dynamic_selection_coverage"] == 1.0


def test_validate_single_race_shadow_guardrails_weekly_n_bets_ratio_with_limit_pass(
    tmp_path: Path, monkeypatch
) -> None:
    """週単位 n_bets 比率の低下週数が許容内なら PASS すること."""
    module = _load_module(
        "validate_single_race_shadow_guardrails_for_test_weekly_n_bets_pass",
        Path("scripts/validate_single_race_shadow_guardrails.py"),
    )
    primary_progress = tmp_path / "primary_progress_weekly_pass.json"
    shadow_progress = tmp_path / "shadow_progress_weekly_pass.json"
    output_json = tmp_path / "guardrail_report_weekly_pass.json"
    primary_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w11",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w12",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shadow_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w11",
                        "n_bets": 60,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w12",
                        "n_bets": 45,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 70,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_single_race_shadow_guardrails.py",
            "--primary-progress-path",
            str(primary_progress),
            "--shadow-progress-path",
            str(shadow_progress),
            "--min-n-bets-ratio",
            "0.5",
            "--min-weekly-n-bets-ratio",
            "0.5",
            "--max-low-n-bets-ratio-weeks",
            "1",
            "--output-json",
            str(output_json),
        ],
    )
    module.main()
    report = json.loads(output_json.read_text(encoding="utf-8"))
    assert report["overall_ok"] is True
    assert report["summary"]["low_n_bets_ratio_weeks"] == 1


def test_validate_single_race_shadow_guardrails_weekly_n_bets_ratio_with_limit_fail(
    tmp_path: Path, monkeypatch
) -> None:
    """週単位 n_bets 比率の低下週数が許容超過なら FAIL すること."""
    module = _load_module(
        "validate_single_race_shadow_guardrails_for_test_weekly_n_bets_fail",
        Path("scripts/validate_single_race_shadow_guardrails.py"),
    )
    primary_progress = tmp_path / "primary_progress_weekly_fail.json"
    shadow_progress = tmp_path / "shadow_progress_weekly_fail.json"
    output_json = tmp_path / "guardrail_report_weekly_fail.json"
    primary_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w11",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w12",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shadow_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w11",
                        "n_bets": 40,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w12",
                        "n_bets": 45,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                    {
                        "week_label": "2026w13",
                        "n_bets": 70,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_single_race_shadow_guardrails.py",
            "--primary-progress-path",
            str(primary_progress),
            "--shadow-progress-path",
            str(shadow_progress),
            "--min-n-bets-ratio",
            "0.5",
            "--min-weekly-n-bets-ratio",
            "0.5",
            "--max-low-n-bets-ratio-weeks",
            "1",
            "--output-json",
            str(output_json),
        ],
    )
    with pytest.raises(RuntimeError, match="shadow guardrail 検証に失敗"):
        module.main()
    report = json.loads(output_json.read_text(encoding="utf-8"))
    assert report["overall_ok"] is False
    check_names = [str(item["name"]) for item in report["checks"]]
    assert "low_n_bets_ratio_weeks_within_limit" in check_names


def test_validate_single_race_shadow_guardrails_no_fail_on_check_writes_json(tmp_path: Path, monkeypatch) -> None:
    """--no-fail-on-check 時は overall_ok=false でも例外にしないこと."""
    module = _load_module(
        "validate_single_race_shadow_guardrails_for_test_no_fail",
        Path("scripts/validate_single_race_shadow_guardrails.py"),
    )
    primary_progress = tmp_path / "primary_progress_nofail.json"
    shadow_progress = tmp_path / "shadow_progress_nofail.json"
    output_json = tmp_path / "guardrail_report_nofail.json"
    primary_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w11",
                        "n_bets": 100,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shadow_progress.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "week_label": "2026w11",
                        "n_bets": 10,
                        "no_bet_rate": 0.0,
                        "operation_recommendation": {"action": "continue"},
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_single_race_shadow_guardrails.py",
            "--primary-progress-path",
            str(primary_progress),
            "--shadow-progress-path",
            str(shadow_progress),
            "--min-n-bets-ratio",
            "0.8",
            "--output-json",
            str(output_json),
            "--no-fail-on-check",
        ],
    )
    module.main()
    report = json.loads(output_json.read_text(encoding="utf-8"))
    assert report["overall_ok"] is False
    assert any(c["name"] == "mean_n_bets_ratio_not_too_low" for c in report["checks"])


def test_run_weekly_pipeline_syncs_metrics_by_bet_type_into_run_meta(tmp_path: Path) -> None:
    """run_meta に券種別共通指標を同期できること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_sync_metrics",
        Path("scripts/run_weekly_pipeline.py"),
    )
    run_meta_path = tmp_path / "run_meta.json"
    metrics_path = tmp_path / "metrics_by_bet_type.json"
    run_meta_path.write_text(json.dumps({"run_name": "x"}, ensure_ascii=False), encoding="utf-8")
    metrics_path.write_text(
        json.dumps(
            {
                "win": {
                    "n_bets": 5,
                    "n_hits": 2,
                    "hit_rate": 0.4,
                    "total_bet": 500,
                    "total_return": 620,
                    "total_profit": 120,
                    "roi": 1.24,
                },
                "show": {
                    "n_bets": 3,
                    "n_hits": 1,
                    "hit_rate": 0.3333,
                    "total_bet": 300,
                    "total_return": 330,
                    "total_profit": 30,
                    "roi": 1.1,
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    module._sync_metrics_by_bet_type_into_run_meta(
        run_meta_path=run_meta_path,
        metrics_by_bet_type_path=metrics_path,
    )
    updated = json.loads(run_meta_path.read_text(encoding="utf-8"))
    assert "metrics_by_bet_type" in updated
    assert updated["metrics_by_bet_type"]["win"]["n_bets"] == 5
    assert updated["metrics_by_bet_type"]["show"]["roi"] == 1.1
    # 欠損券種も共通キーで補完されること
    assert updated["metrics_by_bet_type"]["wide"]["n_bets"] == 0


def test_run_weekly_pipeline_builds_stage2_feature_ab_decision(tmp_path: Path, monkeypatch) -> None:
    """shadow 比較結果から Stage2 特徴量A/B判定を生成できること."""
    module = _load_module(
        "run_weekly_pipeline_for_test_stage2_ab",
        Path("scripts/run_weekly_pipeline.py"),
    )
    monkeypatch.chdir(tmp_path)
    primary = module.WeeklyRunArtifacts(
        variant_label="primary",
        config_path=Path("configs/backtest/base.toml"),
        run_name="base_run",
        run_meta_path=Path("artifacts/meta_model/base/run_meta.json"),
        predictions_week_path=Path("artifacts/monitoring/mvp_weekly/2026w12_predictions_meta_week.csv"),
        confirmed_week_path=Path("artifacts/correction_factor/weekly/confirmed_source_2026w12_auto.csv"),
        correction_summary_path=Path("artifacts/correction_factor/base/summary.json"),
        n_bets=20,
        roi_proxy_corrected=1.10,
        max_drawdown=-0.05,
    )
    shadow_domain = module.WeeklyRunArtifacts(
        variant_label="shadow_drop_domain_guard",
        config_path=Path("configs/backtest/meta_model_shadow_domain_guard.toml"),
        run_name="shadow_domain",
        run_meta_path=Path("artifacts/meta_model/shadow_domain/run_meta.json"),
        predictions_week_path=Path("artifacts/monitoring/mvp_weekly/2026w12_predictions_meta_week_shadow_domain.csv"),
        confirmed_week_path=Path("artifacts/correction_factor/weekly/confirmed_source_2026w12_auto_shadow_domain.csv"),
        correction_summary_path=Path("artifacts/correction_factor/shadow_domain/summary.json"),
        n_bets=22,
        roi_proxy_corrected=1.12,
        max_drawdown=-0.04,
    )
    summary_path = tmp_path / "artifacts/monitoring/mvp_weekly/shadow_comparison/summary.csv"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "variant_label": "shadow_drop_domain_guard",
                "weeks_observed": 5,
                "decision": "候補(維持可)",
            }
        ]
    ).to_csv(summary_path, index=False)

    decision_path = module._build_stage2_feature_ab_decision(
        week_label="2026w12",
        runs=[primary, shadow_domain],
        summary_csv_path=summary_path,
    )
    assert decision_path is not None
    payload = json.loads(decision_path.read_text(encoding="utf-8"))
    assert payload["targets"]["domain_guard"]["final_status"] == "adopt_candidate"
    assert payload["targets"]["domain_guard"]["cumulative_weeks_observed"] == 5


def test_build_shadow_weekly_comparison_report_outputs_summary(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """複数週のshadow比較CSVから横断サマリを生成できること."""
    module = _load_module(
        "build_shadow_weekly_comparison_report_for_test",
        Path("scripts/build_shadow_weekly_comparison_report.py"),
    )
    input_dir = tmp_path / "shadow_comparison"
    input_dir.mkdir(parents=True, exist_ok=True)
    week1 = pd.DataFrame(
        [
            {
                "week_label": "2026w12",
                "variant_label": "primary",
                "is_primary": True,
                "run_name": "base",
                "config_path": "base.toml",
                "n_bets": 10,
                "roi_proxy_corrected": 1.10,
                "max_drawdown": -0.05,
                "delta_n_bets_vs_primary": 0,
                "delta_roi_proxy_corrected_vs_primary": 0.0,
                "delta_max_drawdown_vs_primary": 0.0,
                "run_meta_path": "base_run_meta.json",
                "correction_summary_path": "base_summary.json",
            },
            {
                "week_label": "2026w12",
                "variant_label": "shadow_drop_domain_guard",
                "is_primary": False,
                "run_name": "shadow",
                "config_path": "shadow.toml",
                "n_bets": 12,
                "roi_proxy_corrected": 1.11,
                "max_drawdown": -0.04,
                "delta_n_bets_vs_primary": 2,
                "delta_roi_proxy_corrected_vs_primary": 0.01,
                "delta_max_drawdown_vs_primary": 0.01,
                "run_meta_path": "shadow_run_meta.json",
                "correction_summary_path": "shadow_summary.json",
            },
        ]
    )
    week2 = pd.DataFrame(
        [
            {
                "week_label": "2026w13",
                "variant_label": "primary",
                "is_primary": True,
                "run_name": "base",
                "config_path": "base.toml",
                "n_bets": 9,
                "roi_proxy_corrected": 1.08,
                "max_drawdown": -0.05,
                "delta_n_bets_vs_primary": 0,
                "delta_roi_proxy_corrected_vs_primary": 0.0,
                "delta_max_drawdown_vs_primary": 0.0,
                "run_meta_path": "base_run_meta.json",
                "correction_summary_path": "base_summary.json",
            },
            {
                "week_label": "2026w13",
                "variant_label": "shadow_drop_domain_guard",
                "is_primary": False,
                "run_name": "shadow",
                "config_path": "shadow.toml",
                "n_bets": 10,
                "roi_proxy_corrected": 1.07,
                "max_drawdown": -0.06,
                "delta_n_bets_vs_primary": 1,
                "delta_roi_proxy_corrected_vs_primary": -0.01,
                "delta_max_drawdown_vs_primary": -0.01,
                "run_meta_path": "shadow_run_meta.json",
                "correction_summary_path": "shadow_summary.json",
            },
        ]
    )
    week1.to_csv(input_dir / "2026w12_shadow_comparison.csv", index=False)
    week2.to_csv(input_dir / "2026w13_shadow_comparison.csv", index=False)

    out_summary_csv = tmp_path / "summary.csv"
    out_summary_md = tmp_path / "summary.md"
    out_detail_csv = tmp_path / "detail.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_shadow_weekly_comparison_report.py",
            "--input-dir",
            str(input_dir),
            "--output-summary-csv-path",
            str(out_summary_csv),
            "--output-summary-md-path",
            str(out_summary_md),
            "--output-detail-csv-path",
            str(out_detail_csv),
            "--min-weeks-for-decision",
            "2",
        ],
    )
    module.main()

    summary_df = pd.read_csv(out_summary_csv)
    assert len(summary_df) == 1
    row = summary_df.iloc[0]
    assert row["variant_label"] == "shadow_drop_domain_guard"
    assert int(row["weeks_observed"]) == 2
    # 合議 D2 後の既定閾値: roi/dd 非劣化週が 2 週中 1 週のみのため「候補(不利)」
    assert row["decision"] == "候補(不利)"
    assert out_summary_md.exists()
    assert out_detail_csv.exists()


def test_build_shadow_weekly_comparison_report_d2_thresholds_adopt_candidate(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """合議 D2 の既定閾値で非劣化週が十分なら候補(維持可)になること."""
    module = _load_module(
        "build_shadow_weekly_comparison_report_for_test_d2",
        Path("scripts/build_shadow_weekly_comparison_report.py"),
    )
    input_dir = tmp_path / "shadow_comparison_ok"
    input_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for wl in ("2026w12", "2026w13", "2026w14", "2026w15"):
        rows.extend(
            [
                {
                    "week_label": wl,
                    "variant_label": "primary",
                    "is_primary": True,
                    "run_name": "base",
                    "config_path": "base.toml",
                    "n_bets": 10,
                    "roi_proxy_corrected": 1.10,
                    "max_drawdown": -0.05,
                    "delta_n_bets_vs_primary": 0,
                    "delta_roi_proxy_corrected_vs_primary": 0.0,
                    "delta_max_drawdown_vs_primary": 0.0,
                    "run_meta_path": "base.json",
                    "correction_summary_path": "base_summary.json",
                },
                {
                    "week_label": wl,
                    "variant_label": "shadow_ok",
                    "is_primary": False,
                    "run_name": "shadow",
                    "config_path": "shadow.toml",
                    "n_bets": 11,
                    "roi_proxy_corrected": 1.12,
                    "max_drawdown": -0.04,
                    "delta_n_bets_vs_primary": 1,
                    "delta_roi_proxy_corrected_vs_primary": 0.02,
                    "delta_max_drawdown_vs_primary": 0.01,
                    "run_meta_path": "shadow.json",
                    "correction_summary_path": "shadow_summary.json",
                },
            ]
        )
    pd.DataFrame(rows).to_csv(input_dir / "2026w12_shadow_comparison.csv", index=False)

    out_summary_csv = tmp_path / "summary_ok.csv"
    out_summary_md = tmp_path / "summary_ok.md"
    out_detail_csv = tmp_path / "detail_ok.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_shadow_weekly_comparison_report.py",
            "--input-dir",
            str(input_dir),
            "--output-summary-csv-path",
            str(out_summary_csv),
            "--output-summary-md-path",
            str(out_summary_md),
            "--output-detail-csv-path",
            str(out_detail_csv),
            "--min-weeks-for-decision",
            "4",
        ],
    )
    module.main()

    summary_df = pd.read_csv(out_summary_csv)
    assert len(summary_df) == 1
    assert summary_df.iloc[0]["variant_label"] == "shadow_ok"
    assert summary_df.iloc[0]["decision"] == "候補(維持可)"


def test_compute_metrics_by_bet_type_basic() -> None:
    """券種別メトリクスが正しく計算されること."""
    from vanguard.analysis.portfolio_simulator import compute_metrics_by_bet_type

    tickets = pd.DataFrame(
        [
            {"bet_type": "win", "is_hit": 1, "bet_amount": 200, "payout": 500},
            {"bet_type": "win", "is_hit": 0, "bet_amount": 200, "payout": 0},
            {"bet_type": "show", "is_hit": 1, "bet_amount": 100, "payout": 150},
            {"bet_type": "show", "is_hit": 1, "bet_amount": 100, "payout": 160},
            {"bet_type": "wide", "is_hit": 0, "bet_amount": 100, "payout": 0},
        ]
    )
    result = compute_metrics_by_bet_type(tickets)
    assert set(result.keys()) == {"win", "show", "wide"}
    assert result["win"]["n_bets"] == 2
    assert result["win"]["n_hits"] == 1
    assert abs(result["win"]["hit_rate"] - 0.5) < 1e-9
    assert result["win"]["total_bet"] == 400
    assert result["win"]["total_return"] == 500
    assert abs(result["win"]["roi"] - 500 / 400) < 1e-9
    assert result["show"]["n_bets"] == 2
    assert result["show"]["n_hits"] == 2
    assert abs(result["show"]["hit_rate"] - 1.0) < 1e-9
    assert result["wide"]["n_bets"] == 1
    assert result["wide"]["n_hits"] == 0


def test_compute_metrics_by_bet_type_empty() -> None:
    """空の tickets DataFrame で空 dict を返すこと."""
    from vanguard.analysis.portfolio_simulator import compute_metrics_by_bet_type

    result = compute_metrics_by_bet_type(pd.DataFrame())
    assert result == {}


def test_load_params_from_toml(tmp_path: Path) -> None:
    """TOML からポートフォリオパラメータをロードできること."""
    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    toml_path = tmp_path / "test_params.toml"
    toml_path.write_text(
        "w_win = 0.6\nw_show = 0.3\nw_wide = 0.1\nfixed_bet_amount = 300\n"
        "no_bet = {skip_if_odds_drop_gt = 0.1, skip_if_volatility_gt = 0.2, "
        "skip_if_feature_missing_rate_gt = 0.3, min_race_ev = 0.0, min_confidence_gap = 0.03}\n",
        encoding="utf-8",
    )
    params = load_params_from_toml(toml_path, use_default_budget_profile=False)
    assert abs(params.w_win - 0.6) < 1e-9
    assert params.fixed_bet_amount == 300
    assert abs(params.no_bet.skip_if_odds_drop_gt - 0.1) < 1e-9


def test_load_params_from_toml_milp_min_spend_jpy_by_bet_type(tmp_path: Path) -> None:
    """L2c: [milp_min_spend_jpy_by_bet_type] を TOML から読めること (予算正本とマージしない単体)。"""
    from vanguard.analysis.portfolio_simulator import load_params_from_toml

    toml_path = tmp_path / "min_spend.toml"
    toml_path.write_text(
        "w_win = 0.5\nw_show = 0.5\n\n[milp_min_spend_jpy_by_bet_type]\nshow = 200\ntrio = 100\n",
        encoding="utf-8",
    )
    p = load_params_from_toml(toml_path, use_default_budget_profile=False)
    assert p.milp_min_spend_jpy_by_bet_type == {"show": 200, "trio": 100}


def test_flatten_metrics_by_bet_type_produces_correct_columns() -> None:
    """券種別メトリクスが正しくフラット列に展開されること."""
    module = _load_module(
        "build_weekly_comparison_report_for_test_flatten",
        Path("scripts/build_weekly_comparison_report.py"),
    )
    mbt = {
        "win": {"n_bets": 10, "roi": 1.2, "hit_rate": 0.3},
        "show": {"n_bets": 5, "roi": 0.9, "hit_rate": 0.6},
    }
    result = module._flatten_metrics_by_bet_type(mbt)
    assert result["win_n_bets"] == 10
    assert result["win_roi"] == 1.2
    assert result["win_hit_rate"] == 0.3
    assert result["show_n_bets"] == 5
    assert result["wide_n_bets"] == ""
    assert result["wide_roi"] == ""


def test_flatten_metrics_by_bet_type_empty() -> None:
    """空の metrics_by_bet_type でもフラット列を生成すること."""
    module = _load_module(
        "build_weekly_comparison_report_for_test_flatten_empty",
        Path("scripts/build_weekly_comparison_report.py"),
    )
    result = module._flatten_metrics_by_bet_type({})
    assert result["win_n_bets"] == ""
    assert result["show_roi"] == ""
    assert result["wide_hit_rate"] == ""


def test_weekly_summary_includes_metrics_by_bet_type(tmp_path: Path, monkeypatch) -> None:
    """mvp_weekly_summary に metrics_by_bet_type が含まれること."""
    import json

    module = _load_module(
        "mvp_weekly_summary_for_test_mbt",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_dir = tmp_path / "meta_run"
    run_dir.mkdir(parents=True, exist_ok=True)
    run_meta_path = run_dir / "run_meta.json"
    run_meta_path.write_text(
        json.dumps(
            {
                "best_scenario": {"n_bets": 10, "max_drawdown": -0.05},
                "best_roi_proxy_corrected": 1.1,
            }
        ),
        encoding="utf-8",
    )
    correction_summary_path = tmp_path / "correction_summary.json"
    correction_summary_path.write_text(
        json.dumps(
            {
                "correction_factor_conservative": 1.0,
                "ratio_days_used": 7,
                "metrics_t30": {"n_bets": 10, "max_drawdown": -0.05, "roi": 1.1},
            }
        ),
        encoding="utf-8",
    )
    mbt_path = tmp_path / "metrics_by_bet_type.json"
    mbt_data = {
        "win": {
            "n_bets": 5,
            "n_hits": 2,
            "hit_rate": 0.4,
            "total_bet": 1000,
            "total_return": 1200,
            "total_profit": 200,
            "roi": 1.2,
        },
        "show": {
            "n_bets": 3,
            "n_hits": 2,
            "hit_rate": 0.67,
            "total_bet": 300,
            "total_return": 350,
            "total_profit": 50,
            "roi": 1.17,
        },
    }
    mbt_path.write_text(json.dumps(mbt_data), encoding="utf-8")
    output_dir = tmp_path / "output"
    progress_path = tmp_path / "progress.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "mvp_weekly_summary.py",
            "--week-label",
            "2026w12",
            "--run-meta-path",
            str(run_meta_path),
            "--correction-summary-path",
            str(correction_summary_path),
            "--output-dir",
            str(output_dir),
            "--progress-path",
            str(progress_path),
            "--metrics-by-bet-type-path",
            str(mbt_path),
            "--single-race-selector-mode",
            "milp",
            "--runtime-correction-profile-path",
            "configs/runtime_correction/balanced.toml",
        ],
    )
    module.main()

    weekly_out = json.loads((output_dir / "2026w12.json").read_text(encoding="utf-8"))
    assert "metrics_by_bet_type" in weekly_out
    assert weekly_out["metrics_by_bet_type"]["win"]["n_bets"] == 5
    assert weekly_out["metrics_by_bet_type"]["show"]["roi"] == 1.17
    assert weekly_out["single_race_opt_monitoring"]["selector_mode"] == "milp"
    assert weekly_out["runtime_correction_monitoring"]["enabled"] is True
    assert weekly_out["runtime_correction_monitoring"]["profile_name"] == "balanced"

    progress_out = json.loads(progress_path.read_text(encoding="utf-8"))
    assert "latest_metrics_by_bet_type" in progress_out
    assert progress_out["latest_metrics_by_bet_type"]["win"]["n_bets"] == 5
    assert progress_out["latest_runtime_correction_monitoring"]["profile_name"] == "balanced"


def test_weekly_summary_runtime_correction_monitoring_with_minutes_columns(tmp_path: Path, monkeypatch) -> None:
    """computed/applied 列がある場合に runtime 補正監査を集計すること."""
    module = _load_module(
        "mvp_weekly_summary_for_test_runtime_minutes",
        Path("scripts/mvp_weekly_summary.py"),
    )
    run_meta_path = tmp_path / "run_meta.json"
    run_meta_path.write_text(
        json.dumps(
            {
                "best_scenario": {"n_bets": 3, "max_drawdown": -0.01},
                "best_roi_proxy_corrected": 1.0,
            }
        ),
        encoding="utf-8",
    )
    correction_summary_path = tmp_path / "correction_summary.json"
    correction_summary_path.write_text(
        json.dumps(
            {
                "correction_factor_conservative": 1.0,
                "ratio_days_used": 1,
                "metrics_t30": {"n_bets": 3, "max_drawdown": -0.01, "roi": 1.0},
            }
        ),
        encoding="utf-8",
    )
    predictions_path = tmp_path / "predictions.csv"
    predictions_path.write_text(
        "\n".join(
            [
                "race_id,race_date,computed_minutes_before,applied_minutes_before",
                "r1,2026-03-28,35,30",
                "r2,2026-03-28,-2,55",
                "r3,2026-03-28,100,100",
            ]
        ),
        encoding="utf-8",
    )
    profile_path = tmp_path / "balanced.toml"
    profile_path.write_text("t30_max_minutes = 40\nt60_max_minutes = 80\n", encoding="utf-8")
    output_dir = tmp_path / "output"
    progress_path = tmp_path / "progress.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "mvp_weekly_summary.py",
            "--week-label",
            "2026w13",
            "--run-meta-path",
            str(run_meta_path),
            "--correction-summary-path",
            str(correction_summary_path),
            "--predictions-path",
            str(predictions_path),
            "--output-dir",
            str(output_dir),
            "--progress-path",
            str(progress_path),
            "--runtime-correction-profile-path",
            str(profile_path),
        ],
    )
    module.main()

    weekly_out = json.loads((output_dir / "2026w13.json").read_text(encoding="utf-8"))
    runtime = weekly_out["runtime_correction_monitoring"]
    assert runtime["runtime_data_available"] is True
    assert runtime["t30_max_minutes"] == 40
    assert runtime["t60_max_minutes"] == 80
    assert runtime["runtime_minute_bucket_counts"]["t30"] == 1
    assert runtime["runtime_minute_bucket_counts"]["t60"] == 1
    assert runtime["runtime_minute_bucket_counts"]["default"] == 1
    assert runtime["late_rows"] == 1
    assert runtime["late_ratio"] == pytest.approx(1.0 / 3.0)
    assert runtime["computed_applied_gap_mean_abs"] == pytest.approx((5.0 + 57.0 + 0.0) / 3.0)


def test_build_shadow_weekly_comparison_report_handles_empty_input(tmp_path: Path, monkeypatch) -> None:
    """入力が空でも空レポートを生成して終了すること."""
    module = _load_module(
        "build_shadow_weekly_comparison_report_for_test_empty",
        Path("scripts/build_shadow_weekly_comparison_report.py"),
    )
    input_dir = tmp_path / "shadow_comparison"
    input_dir.mkdir(parents=True, exist_ok=True)
    out_summary_csv = tmp_path / "summary.csv"
    out_summary_md = tmp_path / "summary.md"
    out_detail_csv = tmp_path / "detail.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_shadow_weekly_comparison_report.py",
            "--input-dir",
            str(input_dir),
            "--output-summary-csv-path",
            str(out_summary_csv),
            "--output-summary-md-path",
            str(out_summary_md),
            "--output-detail-csv-path",
            str(out_detail_csv),
        ],
    )
    module.main()

    assert out_summary_csv.exists()
    assert out_summary_md.exists()
    assert out_detail_csv.exists()
